# Prediksi Arus Selat Madura di GitHub Pages (data otomatis)

Tanpa server. GitHub Actions mengambil data Copernicus Marine secara terjadwal memakai kredensial dari **GitHub Secrets**, menyimpannya sebagai `docs/data/latest.json`, lalu GitHub Pages menyajikan halaman di `docs/` yang membaca berkas itu. Semua perhitungan prediksi (harmonik adaptif dan GRU skripsi) berjalan di browser pengunjung.

## Cara deploy

1. **Buat repositori GitHub** (publik, agar GitHub Pages gratis). Unggah seluruh isi folder ini, termasuk folder tersembunyi `.github`. Dengan git:
   ```
   git init && git add . && git commit -m "awal"
   git branch -M main
   git remote add origin https://github.com/USERNAME/NAMA-REPO.git
   git push -u origin main
   ```
2. **Isi kredensial:** repositori → *Settings → Secrets and variables → Actions → New repository secret*. Buat dua secret: `COPERNICUSMARINE_SERVICE_USERNAME` dan `COPERNICUSMARINE_SERVICE_PASSWORD`.
3. **Aktifkan Pages:** *Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: main, folder /docs → Save*.
4. **Jalankan pengambilan data pertama:** tab *Actions → Update data → Run workflow*. Setelah hijau, berkas `docs/data/latest.json` terisi data Copernicus.
5. Buka `https://USERNAME.github.io/NAMA-REPO/` (muncul beberapa menit setelah langkah 3).

Selanjutnya data diperbarui otomatis tiap 6 jam (ubah di `.github/workflows/update-data.yml`).

Sebelum langkah 4, halaman menampilkan **data contoh** (titik tunggal dari CSV 2025) dengan peringatan di bagian atas. Itu hilang setelah workflow berjalan.

## Cara kerja

- `scripts/fetch_data.py`: mengunduh `uo`/`vo` 90 hari terakhir untuk area 112 sampai 114,5°BT dan 6,5 sampai 8,5°LS, lalu menyimpan deret per jam untuk titik grid tiap 0,25° yang berada di laut (sekitar 28 km). Berkas sekitar 1 MB setelah dikompres.
- `docs/index.html`: halaman yang sama dengan aplikasi lokal. Klik dekat titik abu-abu di peta untuk pindah lokasi, pilih tanggal, dan pilih metode (harmonik adaptif atau GRU skripsi).
- Dataset default: `cmems_mod_glo_phy_anfc_merged-uv_PT1H-i` (ubah lewat variabel `CMEMS_DATASET_ID` di workflow). Jumlah hari riwayat bisa diubah lewat `HISTORY_DAYS` (default 90; harmonik butuh minimal 60 hari sebelum tanggal yang dipilih).

## Uji di laptop

- Tes skrip: `pip install -r scripts/requirements.txt pytest && pytest -q`
- Lihat halaman: `python -m http.server -d docs 8000`, lalu buka http://localhost:8000 (halaman harus lewat server, tidak bisa dibuka langsung dari file).
- Ambil data manual: set kedua variabel kredensial di environment, lalu `python scripts/fetch_data.py`.

## Catatan

- **Keamanan:** kredensial hanya ada di GitHub Secrets dan dipakai di dalam workflow. Tidak ada di kode atau di halaman publik. Secrets tidak diteruskan ke fork.
- **Repositori publik:** data yang tampil juga publik. Atribusi Copernicus sudah ada di halaman. Cek ketentuan layanan Copernicus Marine jika kamu mempublikasikannya.
- **Jadwal bisa mati:** di repositori publik, GitHub dapat menonaktifkan workflow terjadwal setelah 60 hari tanpa aktivitas repositori. Jika data berhenti diperbarui, jalankan workflow manual sekali lagi.
- **Titik tetap:** lokasi dipilih dari grid titik, bukan titik bebas (itu butuh server). Model GRU skripsi hanya dilatih di titik asli (7,50°LS, 113,00°BT).
- Pemanggilan langsung ke Copernicus belum diuji dari lingkungan pengembangan. Parser data dan halaman diuji dengan data tiruan.
