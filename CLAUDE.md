# vvizh warehouse

The static site `warehouse.vvizh.com`, a home for data modelling cases (ADR 0001). A Python + Jinja2 generator writes the committed `site/`; charts are SVG drawn at build time; deployed by Cloudflare Workers Builds (ADR 0003). Each case's data is copied from the `export/` of its case repo into `cases/<slug>/data/` (ADR 0002). Details: `docs/specs/warehouse-site.md`.

## Commands

- `uv run python scripts/sync_case.py <slug> --from ../<case-repo>` — copy the case repo's `export/` into `cases/<slug>/data/` (the case repo must be clean)
- `uv run python scripts/sync_companion.py <slug> retrieval --from ../<retrieval-repo>` — copy that repo's `export/retrieval.json` into `cases/<slug>/retrieval/data/` for the companion page `/<slug>/retrieval/` (`docs/specs/retrieval-page.md`); `sync_companion.py <slug> agent` is the same command as the next line
- `uv run python scripts/sync_agent.py <slug> --from ../<agent-repo>` — copy the agent repo's `export/agent.json` into `cases/<slug>/agent/data/` for the companion page `/<slug>/agent/` (ADR 0005, `docs/specs/agent-page.md`)
- `uv run python scripts/demo_stub.py [--closed]` — a stand-in for the agent's front door on 127.0.0.1:8792, for working on the live demo form (`static/agent-demo.js`, ADR 0006) without a model; the form appears only when `cases/<slug>/agent/page.md` has a `[demo]` table
- `uv run python scripts/build.py` — build `site/`; run it before every commit that changes `cases/`, `templates/`, `static/` or `src/`
- `uv run pytest` and `uv run ruff check .` / `uv run ruff format .`
- Preview: `uv run python -m http.server 5177 --directory site`; production-like: `npx wrangler dev`
- `uv run python scripts/og_image.py` — regenerate the link preview images (`static/og/`) when the title, description or headline stats change; needs Chrome or Edge
- Deploy: Cloudflare Workers Builds from `main` (spec §4.1). CI checks that `site/` matches its sources

## Rules

- Numbers on the page are never typed by hand: reference them with `value()`, `rows()`, `count()` or `case.*` (spec §6). Boolean columns in the data are `true`/`false`, not "ya"/"tidak".
- In `page.md`, `{#anchor}` at the end of a heading sets its id; Jinja comments use `{## ... ##}`.
- Finding charts live in `cases/<slug>/charts.toml` and appear through `{{ finding('NN') }}` in `page.md`. A chart title is a finding sentence that must be true for all of its rows, not only the highlighted one. Do not edit `cases/*/data/` by hand; run the sync.
- Everything is in English (ADR 0004): site content, code comments, messages, docs and commit messages. Names that come from the case data (column names, SQL file names, category names) stay as exported.
- The design follows the vvizh.com tokens (spec §8).

## Documentation rules

- Every commit updates `CHANGELOG.md` in the same commit.
- Decisions that are hard to undo get a new ADR in `docs/adr/` (accepted ADRs are not edited; write a new one and mark the old one "Superseded by NNNN").
- Medium or larger features get a spec in `docs/specs/` first; status in `docs/roadmap.md`.
- Map of the docs: `docs/README.md`.
