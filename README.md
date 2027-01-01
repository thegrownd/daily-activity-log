# GitHub Streak Keeper

Repository otomatis berbasis **GitHub Actions** untuk menjaga runtutan (streak) kontribusi GitHub setiap hari tanpa perlu menyalakan laptop.

Setiap hari, workflow akan otomatis membuat **1–3 commit acak** yang memperbarui log bulanan (`logs/YYYY-MM.md`), statistik (`data/streak.json`), dan ringkasan di bawah ini.

## Statistik Streak

<!-- STREAK-STATS:START -->
| Metrik | Nilai |
| --- | --- |
| Streak Saat Ini | **2 hari** |
| Rekor Terpanjang | **2 hari** |
| Total Hari Aktif | **2 hari** |
| Total Commit | **5 commit** |
| Terakhir Diperbarui | `2027-01-02 01:30:32 WIB` |
<!-- STREAK-STATS:END -->

---

## Cara Kerja

1. **Jadwal Ganda Anti-Miss (WIB / UTC+7)**
   - **Jadwal Utama:** `09:17 WIB` (`17 2 * * *` UTC)
   - **Jadwal Cadangan:** `17:43 WIB` (`43 10 * * *` UTC)
   - Skrip bersifat **idempoten**: jika jadwal pagi sudah berhasil membuat commit hari itu, jadwal sore otomatis *skip* sehingga tidak dobel. Kalau jadwal pagi sempat terlewat oleh antrean GitHub Actions, jadwal sore otomatis menambalnya.
2. **Variasi Acak 1–3 Commit/Hari**
   - Setiap hari skrip memilih angka acak antara `1` sampai `3` commit agar gradasi hijau pada grafik kontribusi terlihat natural.
3. **Log Bulanan Rapi**
   - Log dipecah per bulan di folder `logs/YYYY-MM.md` supaya tidak ada satu file yang membengkak terlalu besar.
4. **Identitas Commit Otomatis Sesuai Pemilik Repo**
   - Secara default workflow menggunakan email noreply resmi akun GitHub pemilik repo (`<id>+<username>@users.noreply.github.com`) agar commit dihitung masuk ke grafik kontribusi profil kamu.

---

## Panduan Upload & Aktivasi di GitHub

### 1. Buat Repository Dummy di GitHub
1. Buka [github.com/new](https://github.com/new).
2. Isi nama repository (misalnya `daily-activity-log` atau `github-streak-keeper`).
3. Pilih **Public** atau **Private**.
   - **Penting jika pilih Private:** Buka halaman profil GitHub kamu → klik **Contribution settings** (di pojok kanan atas grafik hijau) → centang **Include private contributions on my profile**.
4. **Jangan** centang *Add a README*, *.gitignore*, atau *license* (biarkan kosong agar bisa langsung di-push).
5. Klik **Create repository**.

### 2. Upload Proyek dari Komputer ke GitHub
Buka PowerShell / Terminal di dalam folder proyek ini, lalu jalankan (ganti `<USERNAME>` dan `<NAMA-REPO>` dengan milik kamu):

```powershell
git remote add origin https://github.com/<USERNAME>/<NAMA-REPO>.git
git push -u origin main
```

### 3. Cek Izin Workflow & Tes Jalankan Manual
1. Buka repository kamu di GitHub → tab **Settings** → **Actions** → **General**.
2. Pada bagian **Workflow permissions**, pastikan **Read and write permissions** aktif (sebenarnya workflow sudah mendeklarasikan `contents: write`, tetapi pengaturan ini memastikan tidak diblokir).
3. Buka tab **Actions** → klik **Daily Streak Keeper** di sisi kiri.
4. Klik **Run workflow** → biarkan opsi default → klik **Run workflow** (tombol hijau).
5. Tunggu ~15–30 detik hingga status berubah menjadi centang hijau. Cek halaman utama repo: tabel **Statistik Streak** dan folder `logs/` akan otomatis terisi!

---

## Kustomisasi (Opsional)

### Ubah Jumlah Commit Acak Tanpa Edit Kode
Di repo GitHub, buka **Settings → Secrets and variables → Actions → tab Variables**, lalu tambahkan:
- `MIN_COMMITS` (default: `1`)
- `MAX_COMMITS` (default: `3`, maksimal `10`)

### Gunakan Email GitHub Pribadi (Jika Kotak Hijau Belum Muncul)
Secara default workflow memakai email noreply resmi akun kamu (`<id>+<username>@users.noreply.github.com`). Jika setelah 1–2 jam commit dari tes manual belum muncul hijau di profil:
1. Buka **Settings → Secrets and variables → Actions → tab Secrets**.
2. Tambahkan dua secret baru:
   - `GIT_USER_NAME`: nama atau username GitHub kamu
   - `GIT_USER_EMAIL`: email utama yang terverifikasi di GitHub (**GitHub Settings → Emails**)

### Jalankan atau Tes di Lokal
```powershell
# Simulasi tanpa mengubah file/git
python scripts/update_streak.py --dry-run

# Jalankan langsung dengan 2 commit (paksa jalan meski hari ini sudah tercatat)
python scripts/update_streak.py --count 2 --force
```

---

## Catatan Penting

- **Aturan 60 Hari GitHub Actions:** GitHub secara otomatis menonaktifkan workflow terjadwal (`schedule`) jika tidak ada aktivitas manual pada repository selama 60 hari berturut-turut. Kamu akan mendapat notifikasi email dari GitHub jika ini terjadi — cukup buka tab **Actions** dan klik **Enable workflow** (atau jalankan **Run workflow** manual sekali setiap ~1–2 bulan).
- **Delay Grafik Kontribusi:** Setelah commit masuk ke branch `main`, grafik kontribusi di profil GitHub terkadang membutuhkan beberapa menit hingga ~1 jam untuk diperbarui.
