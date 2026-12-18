# Changelog

| Tanggal | PR | Perubahan | Spesifikasi / ADR |
| --- | --- | --- | --- |
| 2026-12-18 | – | Spesifikasi §5 disesuaikan dengan ekspor Pharmacy yang sudah jadi: tanpa `source_commit`, meta tabel dari dbt, daftar `analyses` | [spesifikasi §5](docs/specs/warehouse-site.md#5-kontrak-data-versi-1) |
| 2026-12-18 | – | Fase 0: fondasi dokumen, spesifikasi situs, ADR 0001–0003 | [spesifikasi](docs/specs/warehouse-site.md), [ADR 0001](docs/adr/0001-satu-situs-wadah-banyak-kasus.md), [0002](docs/adr/0002-kontrak-data-ekspor-kasus.md), [0003](docs/adr/0003-situs-statis-dari-generator-python.md) |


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
