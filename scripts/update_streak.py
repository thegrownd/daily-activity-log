#!/usr/bin/env python3
"""
GitHub Streak Keeper
--------------------
Membuat 1-3 commit acak harian secara rapi dan idempoten untuk menjaga streak
kontribusi GitHub melalui GitHub Actions (atau dijalankan manual di lokal).
"""

from __future__ import annotations

import argparse
import json
import random
import re
import subprocess
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = REPO_ROOT / "data" / "streak.json"
LOGS_DIR = REPO_ROOT / "logs"
README_FILE = REPO_ROOT / "README.md"

STATS_START = "<!-- STREAK-STATS:START -->"
STATS_END = "<!-- STREAK-STATS:END -->"

MAX_HISTORY_DAYS = 365

ACTIVITY_NOTES = [
    "Daily streak checkpoint",
    "Routine activity log sync",
    "Keep contribution momentum alive",
    "Scheduled repository heartbeat",
    "Automated daily progress pulse",
    "Refresh streak counter and log",
    "Daily consistency check-in",
]

COMMIT_PREFIXES = [
    "chore(streak): daily log",
    "docs(log): update activity checkpoint",
    "chore(stats): refresh streak counter",
    "chore(pulse): record daily heartbeat",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Perbarui log streak dan buat 1-N commit acak harian."
    )
    parser.add_argument(
        "--min-commits",
        type=int,
        default=1,
        help="Jumlah commit minimum per hari (default: 1)",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=3,
        help="Jumlah commit maksimum per hari (default: 3)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=None,
        help="Override jumlah commit pasti (1-10), mengabaikan acak min/max",
    )
    parser.add_argument(
        "--tz-offset",
        type=int,
        default=7,
        help="Offset zona waktu dari UTC dalam jam (default: 7 untuk WIB)",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Tetap buat commit walaupun hari ini sudah tercatat",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulasi saja tanpa mengubah file atau menjalankan git commit",
    )
    parser.add_argument(
        "--no-commit",
        action="store_true",
        help="Ubah file log & state saja tanpa menjalankan git commit",
    )
    return parser.parse_args()


def validate_args(args: argparse.Namespace) -> int:
    if args.count is not None:
        if not 1 <= args.count <= 10:
            raise ValueError("--count harus di antara 1 sampai 10.")
        return args.count

    if args.min_commits < 1 or args.max_commits < 1:
        raise ValueError("--min-commits dan --max-commits minimal 1.")
    if args.min_commits > args.max_commits:
        raise ValueError("--min-commits tidak boleh lebih besar dari --max-commits.")
    if args.max_commits > 10:
        raise ValueError("--max-commits maksimal 10 agar tetap rapi dan wajar.")

    return random.randint(args.min_commits, args.max_commits)


def load_state() -> dict:
    if not DATA_FILE.exists():
        return {
            "current_streak": 0,
            "longest_streak": 0,
            "total_days": 0,
            "total_commits": 0,
            "last_run_date": None,
            "last_updated": None,
            "history": [],
        }

    with DATA_FILE.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    data.setdefault("current_streak", 0)
    data.setdefault("longest_streak", 0)
    data.setdefault("total_days", 0)
    data.setdefault("total_commits", 0)
    data.setdefault("last_run_date", None)
    data.setdefault("last_updated", None)
    data.setdefault("history", [])
    return data


def save_state(state: dict) -> None:
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    with DATA_FILE.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(state, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def format_tz_label(offset_hours: int) -> str:
    if offset_hours == 7:
        return "WIB"
    if offset_hours == 8:
        return "WITA"
    if offset_hours == 9:
        return "WIT"
    sign = "+" if offset_hours >= 0 else "-"
    return f"UTC{sign}{abs(offset_hours)}"


def append_monthly_log(
    now_local: datetime,
    tz_label: str,
    step_index: int,
    total_steps: int,
    note: str,
) -> Path:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    month_file = LOGS_DIR / f"{now_local.strftime('%Y-%m')}.md"

    if not month_file.exists():
        header = (
            f"# Activity Log - {now_local.strftime('%Y-%m')}\n\n"
            "| Tanggal | Waktu | Sesi | Catatan |\n"
            "| --- | --- | --- | --- |\n"
        )
        month_file.write_text(header, encoding="utf-8", newline="\n")

    date_str = now_local.strftime("%Y-%m-%d")
    time_str = f"{now_local.strftime('%H:%M:%S')} {tz_label}"
    row = f"| {date_str} | {time_str} | #{step_index}/{total_steps} | {note} |\n"

    with month_file.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(row)

    return month_file


def update_readme_stats(state: dict) -> bool:
    if not README_FILE.exists():
        return False

    content = README_FILE.read_text(encoding="utf-8")
    if STATS_START not in content or STATS_END not in content:
        return False

    last_updated = state.get("last_updated") or "Belum pernah dijalankan"
    stats_block = (
        f"{STATS_START}\n"
        "| Metrik | Nilai |\n"
        "| --- | --- |\n"
        f"| Streak Saat Ini | **{state['current_streak']} hari** |\n"
        f"| Rekor Terpanjang | **{state['longest_streak']} hari** |\n"
        f"| Total Hari Aktif | **{state['total_days']} hari** |\n"
        f"| Total Commit | **{state['total_commits']} commit** |\n"
        f"| Terakhir Diperbarui | `{last_updated}` |\n"
        f"{STATS_END}"
    )

    pattern = re.compile(
        re.escape(STATS_START) + r".*?" + re.escape(STATS_END),
        flags=re.DOTALL,
    )
    updated = pattern.sub(lambda _: stats_block, content, count=1)
    README_FILE.write_text(updated, encoding="utf-8", newline="\n")
    return True


def run_git(args: list[str]) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    return result.stdout.strip()


def compute_next_day_stats(state: dict, today_date: date) -> None:
    today_str = today_date.isoformat()
    last_run_str = state.get("last_run_date")

    if last_run_str == today_str:
        # Forced run pada hari yang sama: streak & total_days tidak bertambah dua kali.
        if state["current_streak"] == 0:
            state["current_streak"] = 1
        if state["total_days"] == 0:
            state["total_days"] = 1
    else:
        if last_run_str:
            last_date = date.fromisoformat(last_run_str)
            if today_date - last_date == timedelta(days=1):
                state["current_streak"] += 1
            else:
                state["current_streak"] = 1
        else:
            state["current_streak"] = 1

        state["total_days"] += 1
        state["last_run_date"] = today_str

    state["longest_streak"] = max(state["longest_streak"], state["current_streak"])


def update_history(state: dict, today_str: str, timestamp_str: str) -> None:
    history: list[dict] = state["history"]
    if history and history[-1].get("date") == today_str:
        history[-1]["commits"] += 1
        history[-1]["last_timestamp"] = timestamp_str
    else:
        history.append(
            {
                "date": today_str,
                "commits": 1,
                "last_timestamp": timestamp_str,
            }
        )

    if len(history) > MAX_HISTORY_DAYS:
        state["history"] = history[-MAX_HISTORY_DAYS:]


def main() -> int:
    args = parse_args()
    try:
        commit_count = validate_args(args)
    except ValueError as exc:
        print(f"Error konfigurasi: {exc}", file=sys.stderr)
        return 1

    tz = timezone(timedelta(hours=args.tz_offset))
    tz_label = format_tz_label(args.tz_offset)
    now_local = datetime.now(tz)
    today_date = now_local.date()
    today_str = today_date.isoformat()

    state = load_state()

    if state.get("last_run_date") == today_str and not args.force:
        print(
            f"[SKIP] Streak untuk {today_str} ({tz_label}) sudah tercatat "
            f"(streak saat ini: {state['current_streak']} hari). "
            "Gunakan --force jika ingin menambah commit lagi hari ini."
        )
        return 0

    print(
        f"[START] Tanggal {today_str} ({tz_label}) | "
        f"Target commit: {commit_count} | Dry-run: {args.dry_run}"
    )

    if args.dry_run:
        simulated = json.loads(json.dumps(state))
        compute_next_day_stats(simulated, today_date)
        simulated["total_commits"] += commit_count
        print(
            f"[DRY-RUN] Akan membuat {commit_count} commit. "
            f"Perkiraan streak: {simulated['current_streak']} hari, "
            f"total commit: {simulated['total_commits']}."
        )
        return 0

    for i in range(1, commit_count + 1):
        if i > 1:
            # Jeda singkat 1 detik agar timestamp tiap commit berbeda dan selalu valid.
            time.sleep(1)

        step_now = datetime.now(tz)
        timestamp_str = f"{step_now.strftime('%Y-%m-%d %H:%M:%S')} {tz_label}"
        note = random.choice(ACTIVITY_NOTES)

        if i == 1:
            compute_next_day_stats(state, today_date)

        state["total_commits"] += 1
        state["last_updated"] = timestamp_str
        update_history(state, today_str, timestamp_str)

        log_path = append_monthly_log(step_now, tz_label, i, commit_count, note)
        save_state(state)
        readme_updated = update_readme_stats(state)

        prefix = COMMIT_PREFIXES[(i - 1) % len(COMMIT_PREFIXES)]
        commit_msg = f"{prefix} {today_str} (#{i}/{commit_count})"

        if not args.no_commit:
            files_to_stage = [
                DATA_FILE.relative_to(REPO_ROOT).as_posix(),
                log_path.relative_to(REPO_ROOT).as_posix(),
            ]
            if readme_updated:
                files_to_stage.append(README_FILE.relative_to(REPO_ROOT).as_posix())

            run_git(["add", *files_to_stage])
            run_git(["commit", "-m", commit_msg])
            print(f"  [{i}/{commit_count}] Committed: {commit_msg}")
        else:
            print(f"  [{i}/{commit_count}] Updated files (no-commit): {commit_msg}")

    print(
        f"[DONE] Selesai! Streak saat ini: {state['current_streak']} hari | "
        f"Total commit: {state['total_commits']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
