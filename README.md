# SIGAP-LANTAS — DSS Prioritas Penanganan Kecelakaan Lalu Lintas (Pocket Algorithm)

Paket proyek ini memisahkan kode menjadi 4 bagian sesuai bahasanya:
- `index.html` (**HTML**): Struktur antarmuka dashboard SIGAP-LANTAS, KPI strip, tabel laporan masuk, form 10 fitur, dan grid 6 tombol dispatch.
- `style.css` (**CSS**): Pengaturan gaya kartu panel, tema Tactical Light (Navy, Merah, Putih), dan scrollbar.
- `app.js` (**JavaScript**): Penghubung UI browser ke backend Python via `fetch()` API dan perender grafik Chart.js.
- `app.py` (**Python + Flask + PyMongo**): Implementasi **Pocket Algorithm** murni Python (tanpa NumPy), encoding Sin-Cos & One-Hot, aturan *fail-safe*, dan penyimpanan ke **MongoDB**.

## Cara Menjalankan di Laptop (Localhost 3000)

1. Pastikan **Python 3.10+** dan **MongoDB** sudah terpasang di komputermu.
2. Buka terminal / PowerShell di dalam folder `dss_pocket_web`.
3. Install library yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan server Python:
   ```bash
   python app.py
   ```
5. Buka browser dan akses:
   ```text
   http://localhost:3000
   ```
   Flask (`app.py`) otomatis menyajikan `index.html`, `style.css`, dan `app.js`, serta menyimpan data ke database MongoDB `sigap_lantas` (collection `incidents`).
