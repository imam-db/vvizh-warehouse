# 0002. Kontrak data: repo kasus mengekspor JSON berversi, situs menyalinnya ke repo

- Status: Diterima
- Tanggal: 2026-12-18

## Konteks

Situs wadah ([ADR 0001](0001-satu-situs-wadah-banyak-kasus.md)) menampilkan angka, tabel, dan grafik dari setiap kasus. Angka itu harus sama persis dengan yang dihasilkan repo kasus. Di Pharmacy Warehouse, sumbernya adalah query analisis (`analysis/NN_*.sql`) atas star schema. Hasilnya sekarang hanya ditulis sebagai markdown dengan format angka Indonesia (`analysis/results/*.md`), yang tidak cocok dibaca mesin.

Warehouse lengkapnya berukuran sekitar 100 MB (DuckDB) dan dibangun oleh simulator. Situs tidak boleh bergantung pada build warehouse, pada database yang berjalan, atau pada token lintas repo.

## Keputusan

- **Repo kasus mengekspor, bukan situs yang meng-query.** Setiap repo kasus punya perintah ekspor yang menulis folder `export/` berisi:
  - `case.json`: identitas kasus (slug, judul, URL repo, URL dbt docs, seed, periode data), statistik utama (jumlah baris per fakta, jumlah model dan tes dbt yang dibaca dari manifest), dan versi kontrak (`schema_version`).
  - `results/<id>.json`: satu file per analisis, berisi judul, path SQL, dan setiap tabel hasilnya sebagai `columns` (nama dan tipe) serta `rows` dengan **nilai mentah**. Format angka dan bahasa tampilan menjadi urusan situs.
- **Sumber angka tetap satu.** Ekspor menjalankan SQL analisis yang sama dengan yang menghasilkan markdown di repo kasus. Tidak ada query kedua yang bisa memberi hasil berbeda.
- **Hanya agregat.** Ekspor tidak memuat baris transaksi mentah. Ukurannya kecil (kilobyte) dan aman dipublikasikan.
- **Deterministik.** Tanpa waktu jam dinding. Kunci dan baris berurutan tetap, sehingga ekspor yang sama menghasilkan byte yang sama dan diff di git hanya muncul bila datanya berubah.
- **Situs menyalin (vendoring).** Repo situs menyimpan salinan di `cases/<slug>/data/`, diambil dengan skrip sinkronisasi dari repo kasus pada commit tertentu. Commit sumbernya dicatat di `cases/<slug>/data/SOURCE`. Situs dibangun hanya dari salinan itu.
- **Kontrak divalidasi.** Repo situs memvalidasi setiap salinan terhadap skema JSON untuk `schema_version` yang didukung. Perubahan yang tidak kompatibel menaikkan versi mayor.
- **Angka di teks tidak diketik tangan.** Teks halaman merujuk nilai lewat fungsi templat, misalnya `value("02", tabel=2, baris={"umur_pendek": "ya"}, kolom="peluang_pct")`. Generator gagal bila rujukan tidak menemukan tepat satu nilai.

## Pilihan lain yang ditimbang

- **Situs membaca markdown hasil analisis:** tidak perlu ekspor baru, tapi mem-parse tabel markdown berformat angka Indonesia itu rapuh, dan tipe datanya hilang.
- **Situs mengambil data saat runtime dari GitHub (raw URL atau release):** tidak perlu menyalin, tapi halaman bergantung pada layanan lain saat dibuka, dan versi yang tampil bisa berubah tanpa commit di repo situs.
- **Submodule git atau build lintas repo di CI:** selalu terbaru, tapi butuh token lintas repo dan menyulitkan build lokal. Kasus seperti Pharmacy jarang berubah setelah selesai.
- **Mengekspor warehouse penuh (Parquet/DuckDB) untuk di-query di browser:** menarik untuk demo, tapi berukuran puluhan MB, dan memuat data tingkat baris. Dicatat sebagai pengembangan lanjutan dengan subset kecil (lihat spesifikasi).
- **Menulis angka langsung di teks halaman:** paling cepat, tapi angka akan menyimpang diam-diam ketika data kasus berubah.

## Akibat

- Setiap repo kasus perlu perintah ekspor dan tesnya. Untuk Pharmacy, ini perubahan kecil di `analysis/run.py` ditambah satu skrip, dicatat di repo itu sendiri.
- Memperbarui data di situs adalah langkah sadar: jalankan sinkronisasi, tinjau diff, lalu commit. Situs tidak pernah berubah karena repo kasus berubah diam-diam.
- Teks yang menyebut angka tetap benar setelah data diperbarui, atau build gagal dengan pesan yang menunjuk rujukan yang rusak.
- Repo situs memuat salinan data (kilobyte) dan harus menjaga skema kontrak untuk setiap versi yang masih dipakai.
