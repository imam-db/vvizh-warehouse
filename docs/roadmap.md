# Roadmap

Rincian teknis: [specs/warehouse-site.md](specs/warehouse-site.md) (§10 langkah kerja, §11 kriteria selesai).

| Fase | Isi | Repo | Status |
| --- | --- | --- | --- |
| 0 | Fondasi dokumen: ADR 0001–0003, spesifikasi, roadmap | vvizh-warehouse | Selesai |
| 1 | Ekspor kontrak v1 (`export/` berisi `case.json`, `results/*.json`, aset) | pharmacy-warehouse | Selesai |
| 2 | Kerangka generator: validasi data, `value()`, format angka, beranda, halaman kasus tanpa grafik, sinkronisasi | vvizh-warehouse | Selesai |
| 3 | Grafik SVG dan 10 temuan Pharmacy (teks Inggris, ditinjau pemilik) | vvizh-warehouse | Selesai |
| 4 | CI, `wrangler.jsonc`, repo publik, deploy, custom domain `warehouse.vvizh.com` | vvizh-warehouse | Sebagian: repo publik [imam-db/vvizh-warehouse](https://github.com/imam-db/vvizh-warehouse), CI hijau. Menunggu langkah Cloudflare oleh pemilik (spesifikasi §4.1) |
| 5 | Kartu Pharmacy di vvizh.com menjadi situs live ke `/pharmacy/` | vvizh | Belum |

## Pengembangan lanjutan (belum dijadwalkan)

- Query star schema di browser (DuckDB-WASM atas subset Parquet kecil)
- dbt docs di `/<slug>/docs/`
- Kasus kedua
- Versi bahasa Indonesia
