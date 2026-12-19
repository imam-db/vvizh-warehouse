# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-19 | – | Fase 5: kartu Pharmacy Warehouse di vvizh.com menautkan ke `/pharmacy/`; semua kriteria selesai terpenuhi | [spesifikasi §11](docs/specs/warehouse-site.md) |
| 2026-12-19 | – | Situs live di warehouse.vvizh.com (Cloudflare Workers Builds) | [spesifikasi §4.1](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Repo publik di GitHub, CI pertama hijau | [roadmap](docs/roadmap.md) |
| 2026-12-18 | – | Fase 4 (bagian lokal): CI, `wrangler.jsonc`, og:image, sitemap, robots, header | [spesifikasi §4.1](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Fase 3: grafik SVG saat build dan 10 temuan Pharmacy berbahasa Inggris (menunggu tinjauan pemilik), 59 tes | [spesifikasi §6–§7](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Fase 2: generator situs (validasi kontrak, `value()`, format angka, beranda, halaman Pharmacy tanpa temuan), sinkronisasi data, 43 tes | [spesifikasi §4–§9](docs/specs/warehouse-site.md), [ADR 0003](docs/adr/0003-situs-statis-dari-generator-python.md) |
| 2026-12-18 | – | Spesifikasi §5 disesuaikan dengan ekspor Pharmacy yang sudah jadi: tanpa `source_commit`, meta tabel dari dbt, daftar `analyses` | [spesifikasi §5](docs/specs/warehouse-site.md#5-kontrak-data-versi-1) |
| 2026-12-18 | – | Fase 0: fondasi dokumen, spesifikasi situs, ADR 0001–0003 | [spesifikasi](docs/specs/warehouse-site.md), [ADR 0001](docs/adr/0001-satu-situs-wadah-banyak-kasus.md), [0002](docs/adr/0002-kontrak-data-ekspor-kasus.md), [0003](docs/adr/0003-situs-statis-dari-generator-python.md) |



## 2026-12-19 — Fase 5: kartu di vvizh.com

### Diubah

- Kartu Pharmacy Warehouse di vvizh.com sekarang berbadge "Live" dan menautkan ke `https://warehouse.vvizh.com/pharmacy/`, dengan screenshot temuan 2 dari situs ini ([imam-db/vvizh#30](https://github.com/imam-db/vvizh/pull/30)). Sebelumnya kartu itu menautkan ke repo GitHub.
- Spesifikasi §11: kriteria terakhir dicentang. Semua fase di roadmap selesai.

## 2026-12-19 — Live di warehouse.vvizh.com

### Ditambah

- Worker `vvizh-warehouse` di Cloudflare Workers Builds, di-deploy dari `main`, dengan custom domain `warehouse.vvizh.com`. Langkah di dashboard dikerjakan pemilik.
- Hasil pengecekan:
  - Beranda, `/pharmacy/`, aset, gambar pratinjau, `sitemap.xml` dan `robots.txt` mendapat 200.
  - `/pharmacy` dialihkan ke `/pharmacy/`, dan halaman yang tidak ada mendapat 404 kustom.
  - Header keamanan dan cache aset terpasang.
  - Ketiga font termuat, 12 grafik tampil, dan halaman tidak meluber.

### Belum beres

- `http://` tidak dialihkan ke `https://`, sama seperti di vvizh.com. Bisa diaktifkan di Cloudflare: SSL/TLS → Edge Certificates → Always Use HTTPS. Pengaturan ini berlaku untuk seluruh zona `vvizh.com`.

## 2026-12-18 — Repo publik

### Ditambah

- Repo publik [imam-db/vvizh-warehouse](https://github.com/imam-db/vvizh-warehouse). Push ke `main` memicu CI, dan run pertama hijau.
- Commit sumber data Pharmacy (`pharmacy-warehouse@30f88b2`) sudah ada di GitHub lewat [imam-db/pharmacy-warehouse#2](https://github.com/imam-db/pharmacy-warehouse/pull/2), jadi semua tautan "SQL on GitHub" di halaman Pharmacy bisa dibuka.

### Belum beres

- Langkah Cloudflare (Workers Builds dan custom domain `warehouse.vvizh.com`) dikerjakan pemilik, lihat spesifikasi §4.1.
- GitHub memperingatkan bahwa `actions/checkout@v4` dan `astral-sh/setup-uv@v6` memakai Node.js 20, yang sudah usang. CI tetap jalan.

## 2026-12-18 — Fase 4 (bagian lokal): siap deploy

### Ditambah

- `.github/workflows/ci.yml`: ruff, pytest, build, dan cek bahwa `site/` yang di-commit sama dengan hasil build.
- `wrangler.jsonc`: Worker `vvizh-warehouse` menyajikan `./site`, dengan halaman 404 kustom dan pengalihan ke garis miring akhir. Sudah dicoba dengan `wrangler dev`: rute, 404, header, dan aset berjalan.
- Build menulis `site/_headers` (nosniff, referrer policy, larangan iframe, cache aset), `site/sitemap.xml`, dan `site/robots.txt`.
- `scripts/og_image.py` dan `templates/og.html`: gambar pratinjau tautan 1200×630 untuk beranda dan setiap kasus, di-commit di `static/og/`. Halaman memakai `og:image` dan `twitter:card` bila gambarnya ada.
- Tes: berkas deploy dan `og:image` (61 tes).
- Spesifikasi §4.1: cara deploy dan langkah Cloudflare untuk pemilik.

### Diubah

- Judul dan teks beranda dipakai bersama oleh halaman dan gambar pratinjau.

## 2026-12-18 — Fase 3: grafik dan temuan

### Ditambah

- `src/warehouse_site/charts.py`: grafik SVG inline yang digambar saat build. Jenisnya batang, batang ganda (skala bersama atau per seri), dumbbell, heatmap, dan garis. Setiap SVG punya `<title>` dan `<desc>` berisi datanya, koordinatnya dibulatkan supaya keluarannya deterministik, dan sumbu garis memakai angka bulat.
- `src/warehouse_site/findings.py` dan `cases/<slug>/charts.toml`: grafik per temuan ditentukan di konfigurasi (tabel, kolom, jenis, format, terjemahan label), yang diperiksa saat build.
- `finding(id)` di `page.md`: grafik, tabel hasil lengkap di `<details>`, dan tautan "SQL on GitHub" ke commit sumber data.
- `total()`, `lowest()`, `highest()`, `column()` untuk rujukan nilai atas satu kolom.
- Halaman Pharmacy: bagian *What the data says* dengan 10 temuan dan 12 grafik. Teks disusun dari `analysis/README.md` repo kasus, dan semua angkanya dirujuk dari data.
- Tes: validitas SVG, panjang batang, nilai null, konfigurasi grafik yang salah, tautan SQL, grafik yang tidak dipakai di halaman. Total 59 tes.

### Diubah

- Spesifikasi §6, §7.2, §9, §11 dan §12: rujukan nilai baru, grafik final per temuan (dengan alasan perbedaannya dari rancangan awal), cara pengujian grafik, kriteria yang sudah terpenuhi.

### Diperbaiki

- Grafik gagal bila ada nilai null. Sekarang batang tanpa nilai digambar kosong dengan label "–", dan grafik garis atau dumbbell menolaknya dengan pesan yang jelas.

## 2026-12-18 — Fase 2: kerangka generator

### Ditambah

- Proyek uv (`pyproject.toml`): Jinja2, jsonschema, markdown-it-py; pytest dan ruff untuk pengembangan.
- `schemas/case-v1.schema.json` dan `results-v1.schema.json`: kontrak data v1.
- `src/warehouse_site/data.py`: memuat dan memvalidasi data kasus (skema, versi mayor, id, lebar baris, aset), `value()` yang gagal bila tidak tepat satu sel cocok, `rows()` dan `count()`.
- `src/warehouse_site/fmt.py`: format angka gaya Inggris (`int`, `num`, `pct`, `idr`, `ms`, `date`, `ratio`).
- `src/warehouse_site/render.py` dan `scripts/build.py`: `page.md` (front matter TOML + markdown + Jinja2) menjadi HTML; potongan `architecture()`, `star_schema()`, `data_table()`; heading `{#anchor}`; tabel markdown dibungkus wadah gulir.
- `scripts/sync_case.py`: menyalin `export/` repo kasus yang bersih ke `cases/<slug>/data/`, memvalidasinya, dan mencatat commit sumber di `SOURCE`.
- Templat beranda, halaman kasus, 404; CSS dengan token vvizh.com; favicon.
- `cases/pharmacy/`: data dari `pharmacy-warehouse@30f88b2` dan teks Inggris untuk bagian kasus, arsitektur, star schema, pengujian, dan cara menjalankan. Temuan menyusul di fase 3.
- `site/` hasil build.
- 43 tes: format angka, rujukan nilai yang rusak, data yang melanggar kontrak, tautan internal dan anchor, build deterministik, kasus contoh kedua tanpa mengubah generator, `site/` sama dengan sumbernya, dan regresi heading.

### Diputuskan

- Font dimuat dari Google Fonts seperti vvizh.com (pertanyaan terbuka spesifikasi §12).

## 2026-12-18 — Kontrak data v1 disesuaikan dengan ekspor Pharmacy

### Diubah

- `case.json` tidak memuat commit sumber lagi, supaya isinya tidak berubah di setiap commit repo kasus; commit sumber tetap dicatat di `cases/<slug>/data/SOURCE`.
- `kind`, `fact_type`, `grain`, `scd`, dan `summary` setiap tabel berasal dari `config.meta` model dbt di repo kasus. `data` menambahkan `stores`; daftar `analyses` ditambahkan.
- Aturan baru: `sql_path` boleh berupa folder, desimal dibulatkan 6 angka, waktu eksekusi query dikecualikan dari determinisme.
- Roadmap: fase 1 selesai di repo pharmacy-warehouse.

## 2026-12-18 — Fase 0: fondasi dokumen

### Ditambah

- Spesifikasi `docs/specs/warehouse-site.md`: tujuan, cakupan versi 1, struktur URL, alur data, kontrak data v1, rujukan nilai, isi halaman, desain, pengujian, langkah kerja, kriteria selesai.
- ADR 0001: `warehouse.vvizh.com` sebagai satu situs wadah banyak kasus, satu repo per kasus, slug permanen.
- ADR 0002: kontrak data; repo kasus mengekspor JSON berversi berisi nilai mentah, situs menyalinnya dan merujuk angka lewat `value()`.
- ADR 0003: generator Python + Jinja2, `site/` di-commit dan dicek CI, SVG saat build, Cloudflare Workers, desain vvizh, isi berbahasa Inggris.
- `README.md`, `CLAUDE.md`, peta dokumen, daftar ADR dan templatnya, roadmap.
