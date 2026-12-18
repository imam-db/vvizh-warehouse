# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-18 | – | Fase 2: generator situs (validasi kontrak, `value()`, format angka, beranda, halaman Pharmacy tanpa temuan), sinkronisasi data, 43 tes | [spesifikasi §4–§9](docs/specs/warehouse-site.md), [ADR 0003](docs/adr/0003-situs-statis-dari-generator-python.md) |
| 2026-12-18 | – | Spesifikasi §5 disesuaikan dengan ekspor Pharmacy yang sudah jadi: tanpa `source_commit`, meta tabel dari dbt, daftar `analyses` | [spesifikasi §5](docs/specs/warehouse-site.md#5-kontrak-data-versi-1) |
| 2026-12-18 | – | Fase 0: fondasi dokumen, spesifikasi situs, ADR 0001–0003 | [spesifikasi](docs/specs/warehouse-site.md), [ADR 0001](docs/adr/0001-satu-situs-wadah-banyak-kasus.md), [0002](docs/adr/0002-kontrak-data-ekspor-kasus.md), [0003](docs/adr/0003-situs-statis-dari-generator-python.md) |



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
