# vvizh warehouse

The `warehouse.vvizh.com` site: one place for vvizh's data modelling and data warehouse cases. Each case has its own public repo; this site presents the case, its star schema, its business findings and how its correctness is tested, from the data the case repo exports.

First case: [Pharmacy Warehouse](https://github.com/imam-db/pharmacy-warehouse), at `/pharmacy/`.

**Live at [warehouse.vvizh.com](https://warehouse.vvizh.com/).** Deployed automatically from `main` by Cloudflare Workers Builds ([spec §4.1](docs/specs/warehouse-site.md)). See the [spec](docs/specs/warehouse-site.md) and the [roadmap](docs/roadmap.md).

## Running it

Requires [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse   # copy the case repo's export/
uv run python scripts/build.py                                             # cases/ -> site/
uv run python -m http.server 5177 --directory site                         # view at http://localhost:5177
uv run pytest && uv run ruff check .
```

`site/` is committed and must match the build output from its sources; the test `test_committed_site_matches_its_sources` checks this.

## Layout

| Folder | Contents |
| --- | --- |
| `cases/<slug>/` | `page.md` (English page text with value references), `charts.toml` (finding charts) and `data/` (a copy of the case repo's export, do not edit by hand) |
| `src/warehouse_site/` | The generator: `data.py` (load, validate, `value()`), `fmt.py` (number formatting), `render.py` (Jinja2 + markdown), `charts.py` (SVG), `findings.py` (charts from `charts.toml`) |
| `templates/`, `static/` | Page templates and CSS |
| `schemas/` | JSON schemas for data contract v1 |
| `scripts/` | `build.py`, `sync_case.py` |
| `site/` | The built output that gets deployed |
| `tests/` | pytest, including the sample case `demo` in `tests/fixtures/` |
