# vvizh warehouse

Situs `warehouse.vvizh.com`: satu tempat untuk kasus-kasus pemodelan data dan data warehouse milik vvizh. Setiap kasus punya repo publik sendiri; situs ini menyajikan kasusnya, star schema-nya, temuan bisnisnya, dan cara kebenarannya diuji, dari data yang diekspor repo kasus.

Kasus pertama: [Pharmacy Warehouse](https://github.com/imam-db/pharmacy-warehouse), di `/pharmacy/`.

**Live di [warehouse.vvizh.com](https://warehouse.vvizh.com/).** Deploy otomatis dari `main` lewat Cloudflare Workers Builds ([spesifikasi §4.1](docs/specs/warehouse-site.md)). Lihat [spesifikasi](docs/specs/warehouse-site.md) dan [roadmap](docs/roadmap.md).

## Menjalankan

Butuh [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse   # salin export/ repo kasus
uv run python scripts/build.py                                             # cases/ -> site/
uv run python -m http.server 5177 --directory site                         # lihat di http://localhost:5177
uv run pytest && uv run ruff check .
```

`site/` di-commit dan harus sama dengan hasil build dari sumbernya; tes `test_committed_site_matches_its_sources` memeriksanya.

## Struktur

| Folder | Isi |
| --- | --- |
| `cases/<slug>/` | `page.md` (teks halaman berbahasa Inggris dengan rujukan nilai), `charts.toml` (grafik temuan) dan `data/` (salinan ekspor repo kasus, jangan diedit tangan) |
| `src/warehouse_site/` | Generator: `data.py` (muat, validasi, `value()`), `fmt.py` (format angka), `render.py` (Jinja2 + markdown), `charts.py` (SVG), `findings.py` (grafik dari `charts.toml`) |
| `templates/`, `static/` | Templat halaman dan CSS |
| `schemas/` | Skema JSON kontrak data v1 |
| `scripts/` | `build.py`, `sync_case.py` |
| `site/` | Hasil build yang di-deploy |
| `tests/` | pytest, termasuk kasus contoh `demo` di `tests/fixtures/` |
