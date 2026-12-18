# vvizh warehouse

Situs statis `warehouse.vvizh.com`, wadah kasus pemodelan data (ADR 0001). Generator Python + Jinja2 menulis `site/` yang di-commit; grafik berupa SVG saat build; deploy oleh Cloudflare Workers Builds (ADR 0003). Data setiap kasus disalin dari `export/` repo kasusnya ke `cases/<slug>/data/` (ADR 0002). Rincian: `docs/specs/warehouse-site.md`.

## Perintah

- `uv run python scripts/sync_case.py <slug> --from ../<repo-kasus>` — salin `export/` repo kasus ke `cases/<slug>/data/` (repo kasus harus bersih)
- `uv run python scripts/build.py` — bangun `site/`; jalankan sebelum setiap commit yang mengubah `cases/`, `templates/`, `static/` atau `src/`
- `uv run pytest` dan `uv run ruff check .` / `uv run ruff format .`
- Pratinjau: `uv run python -m http.server 5177 --directory site`; seperti produksi: `npx wrangler dev`
- `uv run python scripts/og_image.py` — buat ulang gambar pratinjau tautan (`static/og/`) bila judul, deskripsi, atau statistik pembuka berubah; butuh Chrome atau Edge
- Deploy: Cloudflare Workers Builds dari `main` (spesifikasi §4.1). CI memastikan `site/` sesuai sumbernya

## Aturan

- Angka di halaman tidak pernah diketik tangan: rujuk dengan `value()`, `rows()`, `count()` atau `case.*` (spesifikasi §6). Kolom boolean di data bernilai `true`/`false`, bukan "ya"/"tidak".
- Di `page.md`, `{#anchor}` di akhir heading memberi id; komentar Jinja memakai `{## ... ##}`.
- Grafik temuan ada di `cases/<slug>/charts.toml` dan muncul lewat `{{ finding('NN') }}` di `page.md`. Judul grafik adalah kalimat temuan yang harus benar untuk semua barisnya, bukan hanya baris yang disorot. Jangan mengedit `cases/*/data/` dengan tangan; jalankan sinkronisasi.
- Isi situs berbahasa Inggris; dokumen repo berbahasa Indonesia.
- Desain mengikuti token vvizh.com (spesifikasi §8).

## Aturan dokumentasi

- Setiap perubahan yang di-commit memperbarui `CHANGELOG.md` di commit yang sama.
- Keputusan yang sulit diubah dicatat sebagai ADR baru di `docs/adr/` (ADR yang diterima tidak diubah; buat yang baru dan tandai yang lama "Digantikan oleh NNNN").
- Fitur menengah ke atas punya spesifikasi di `docs/specs/` sebelum dikerjakan; status di `docs/roadmap.md`.
- Bahasa dokumen: Indonesia. Peta dokumen: `docs/README.md`.
