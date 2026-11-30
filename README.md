# Glow Beauty Store — Proyek Akhir Enterprise Data System

Prototipe akademik dengan tiga sumber data:
1. `data/sales.csv` — transaksi (CSV/structured).
2. `data/products_inventory.xlsx` — master produk dan stok (Excel/structured).
3. `data/customer_reviews.txt` — ulasan pelanggan berbentuk teks (unstructured text).

Alur: CSV + Excel + TXT -> Python ETL/Pandas -> MySQL -> Streamlit + Plotly.

## Persiapan
- Windows 10/11
- Python 3.11 atau 3.12 direkomendasikan
- MySQL Server 8.x dan MySQL Workbench
- VS Code (opsional, untuk mengedit kode)

## Instalasi dan menjalankan
1. Ekstrak ZIP ke folder, misalnya `C:\Glow_Beauty_Store_EDS`.
2. Buka folder tersebut di VS Code.
3. Buat virtual environment di Terminal VS Code:
   `py -3.12 -m venv .venv`
   ` .venv\\Scripts\\activate` (PowerShell: ` .venv\\Scripts\\Activate.ps1`)
4. Instal library:
   `python -m pip install --upgrade pip`
   `pip install -r requirements.txt`
5. Salin `.env.example` menjadi `.env`, lalu isi password MySQL yang kamu buat.
6. Buka MySQL Workbench, hubungkan ke Local instance, buka `database.sql`, lalu klik ikon petir (Execute).
7. Di terminal VS Code, pastikan berada di folder proyek dan virtual environment aktif, jalankan:
   `python etl.py`
   Jika berhasil, terminal menampilkan `ETL BERHASIL`.
8. Jalankan dashboard:
   `python -m streamlit run dashboard.py`
9. Browser akan terbuka. Jika tidak, buka `http://localhost:8501`.

## Cara demonstrasi ETL ulang
- Ubah/tambah data hanya pada file di folder `data`.
- Jalankan `python etl.py` lagi. Script akan mengosongkan tabel prototipe lalu memuat ulang seluruh data dari file sumber. Ini dibuat agar demo dapat direplikasi, jadi jangan gunakan pada database produksi.
- Refresh dashboard browser.

## Data quality yang diterapkan
- Completeness: memeriksa kolom wajib yang kosong.
- Validity/accuracy: tanggal harus valid, harga dan stok tidak negatif, kuantitas harus lebih dari nol.
- Consistency: format ID, tanggal, dan tipe angka diseragamkan; product_id harus terdaftar.
- Uniqueness: mendeteksi ID produk, detail transaksi, dan ID ulasan yang duplikat.
- Baris yang ditolak dicatat di `outputs/rejected_rows.csv`; ringkasan ada di `outputs/data_quality_report.json`.

## Tata kelola (untuk dokumentasi/demo)
- Data Owner: pemilik toko simulasi.
- Data Steward: petugas pengelola data.
- Administrator: pengelola teknis.
- Hak akses: pemilik melihat laporan; administrator mengelola database dan ETL.
- Retensi: data simulasi disimpan selama proyek/evaluasi akademik.
- Metadata: nama sumber, nama tabel/kolom, tipe, deskripsi, dan tanggal pembaruan.

## Backup database (opsional untuk demo)
Dari terminal Command Prompt (jika `mysqldump` ada di PATH):
`mysqldump -u root -p glow_beauty_store > backup_glow_beauty_store.sql`

## Catatan penting
Semua angka dan ulasan adalah data simulasi akademik. Jangan menyebutnya sebagai transaksi pelanggan sungguhan.
