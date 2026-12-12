# DSS Prioritas Penanganan Kecelakaan Lalu Lintas (Pocket Algorithm)

Paket proyek ini memisahkan kode menjadi 4 bagian sesuai bahasanya:
- `index.html` (**HTML**): Struktur antarmuka 5 panel dashboard, modal input, dan diagram flowchart.
- `style.css` (**CSS**): Pengaturan gaya kartu panel, scrollbar, dan animasi flowchart.
- `app.js` (**JavaScript**): Penghubung UI browser ke backend Python via `fetch()` API dan perender grafik Chart.js.
- `app.py` (**Python + Flask + NumPy**): Implementasi algoritma **Pocket Algorithm** (`fit`, `predict`, `W_pocket`, *class weights*, encoding Sin-Cos & One-Hot, dan aturan *fail-safe*).

## Cara Menjalankan & Menghubungkan Semua Bahasa

1. Pastikan **Python 3.10+** sudah terpasang di komputermu.
2. Buka terminal / Command Prompt di dalam folder `dss_pocket_web`.
3. Install library yang dibutuhkan:
   ```bash
   pip install -r requirements.txt
   ```
4. Jalankan server Python:
   ```bash
   python app.py
   ```
5. Buka browser dan akses:
   ```
   http://127.0.0.1:5000
   ```
   Flask (`app.py`) otomatis menyajikan `index.html`, `style.css`, dan `app.js`, sekaligus menerima request prediksi dari JavaScript ke Python.
