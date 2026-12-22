# Changelog

| Date | PR | Change | Spec / ADR |
| --- | --- | --- | --- |
| 2026-12-22 | [#4](https://github.com/imam-db/vvizh-warehouse/pull/4) | Retrieval page text after review: three claims narrowed to what the data supports (search did not help the agent, not "made it worse"; wrong answers were search misses where an answer existed; who wrote the questions and read the answers), stat label, worded counts checked at build with `expect()`, MCP configuration with `--directory`; data synced from `pharmacy-docs-retrieval@b8717c6` | [spec](docs/specs/retrieval-page.md) |
| 2026-12-22 | [#4](https://github.com/imam-db/vvizh-warehouse/pull/4) | Retrieval page `/pharmacy/retrieval/` built from `pharmacy-docs-retrieval@078d0ae` (not merged yet): schema, loader and references, template, two charts and a diagram, seven recorded examples, link preview image; `sync_companion.py` for both companion pages (`sync_agent.py` still works); linking paragraphs on `/pharmacy/` and `/pharmacy/agent/`, a third link on the home card; 114 tests | [spec](docs/specs/retrieval-page.md), [ADR 0005](docs/adr/0005-companion-pages-under-a-case.md) |
| 2026-12-22 | [#4](https://github.com/imam-db/vvizh-warehouse/pull/4) | Retrieval page spec: the five open points are settled as proposed, and the data contract is aligned with the export as built in `pharmacy-docs-retrieval@078d0ae` | [spec](docs/specs/retrieval-page.md) |
| 2026-12-22 | [#4](https://github.com/imam-db/vvizh-warehouse/pull/4) | Spec (draft) for a second companion page, `/pharmacy/retrieval/`: search over the warehouse's documents, its held-out results, the experiment with the SQL agent, and the MCP server. Nothing is built yet | [spec](docs/specs/retrieval-page.md), [ADR 0005](docs/adr/0005-companion-pages-under-a-case.md) |
| 2026-12-21 | – | Agent page: the live demo form is switched on (front door address and Turnstile site key in the page's front matter) | [ADR 0006](docs/adr/0006-a-script-and-a-service-call-on-the-agent-page.md) |
| 2026-12-21 | [#2](https://github.com/imam-db/vvizh-warehouse/pull/2) | `wrangler.jsonc`: empty `previews` block, so branch builds (`wrangler preview`) stop failing; production deploys were not affected | [ADR 0003](docs/adr/0003-static-site-from-python-generator.md) |
| 2026-12-21 | [#2](https://github.com/imam-db/vvizh-warehouse/pull/2) | Agent page: a form for the live demo, shown only when the page's front matter has a `[demo]` table (it has none yet, so the published page is unchanged); ADR 0006; 91 tests | [ADR 0006](docs/adr/0006-a-script-and-a-service-call-on-the-agent-page.md), [agent repo spec](https://github.com/imam-db/pharmacy-sql-agent/blob/main/docs/specs/live-demo.md) |
| 2026-12-21 | – | Agent page published after the owner's text review; two wordings corrected | [spec](docs/specs/agent-page.md) |
| 2026-12-21 | – | Agent page `/pharmacy/agent/` built from `pharmacy-sql-agent@06048bf`; ADR 0005 accepted; 81 tests | [spec](docs/specs/agent-page.md), [ADR 0005](docs/adr/0005-companion-pages-under-a-case.md) |
| 2026-12-21 | – | Spec for the agent page `/pharmacy/agent/` and ADR 0005 (proposed): companion pages under a case | [spec](docs/specs/agent-page.md), [ADR 0005](docs/adr/0005-companion-pages-under-a-case.md) |
| 2026-12-19 | – | Pharmacy data re-synced from `pharmacy-warehouse@e323dbe` (English table titles, stable order in analysis 10) | [spec §4](docs/specs/warehouse-site.md) |
| 2026-12-19 | [#1](https://github.com/imam-db/vvizh-warehouse/pull/1) | Repo translated to English: code comments, messages, docs, ADRs, spec and changelog; ADR files renamed to English slugs | [ADR 0004](docs/adr/0004-english-only.md) |
| 2026-12-19 | – | Phase 5: the Pharmacy Warehouse card on vvizh.com links to `/pharmacy/`; all done criteria met | [spec §11](docs/specs/warehouse-site.md) |
| 2026-12-19 | – | Site live at warehouse.vvizh.com (Cloudflare Workers Builds) | [spec §4.1](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Public repo on GitHub, first CI run green | [roadmap](docs/roadmap.md) |
| 2026-12-18 | – | Phase 4 (local part): CI, `wrangler.jsonc`, og:image, sitemap, robots, headers | [spec §4.1](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Phase 3: SVG charts at build time and 10 Pharmacy findings in English (awaiting owner review), 59 tests | [spec §6–§7](docs/specs/warehouse-site.md) |
| 2026-12-18 | – | Phase 2: site generator (contract validation, `value()`, number formatting, home page, Pharmacy page without findings), data sync, 43 tests | [spec §4–§9](docs/specs/warehouse-site.md), [ADR 0003](docs/adr/0003-static-site-from-python-generator.md) |
| 2026-12-18 | – | Spec §5 aligned with the finished Pharmacy export: no `source_commit`, table meta from dbt, `analyses` list | [spec §5](docs/specs/warehouse-site.md#5-data-contract-version-1) |
| 2026-12-18 | – | Phase 0: docs foundation, site spec, ADR 0001–0003 | [spec](docs/specs/warehouse-site.md), [ADR 0001](docs/adr/0001-one-site-many-cases.md), [0002](docs/adr/0002-case-export-data-contract.md), [0003](docs/adr/0003-static-site-from-python-generator.md) |

## 2026-12-21 — Agent page published

### Changed

- Page text, after the owner's review: the domain notes are "a short list of rules" (they are about 340 words, not a page), and the agent "sometimes", not "often", handed in the right figure in the wrong shape. The same wording on `/pharmacy/`.
- `feat/agent-page` merged to `main`, which deploys `/pharmacy/agent/`. The agent repo's source commit is on GitHub.

## 2026-12-21 — Agent page

### Added

- `/pharmacy/agent/`: the evaluation of the text-to-SQL agent built on the Pharmacy warehouse. Five variants compared on held-out questions, four ways it fails, nine recorded runs step by step, the SQL guard's refusals, and the limits of the numbers. Nothing is run when the page is built or opened.
- `schemas/agent-v1.schema.json` and `src/warehouse_site/agent.py`: the contract for `agent.json`, its loader and the references `result()`, `questions()`, `corrected()`, `step_value()`, `variants()`, `variant_table()`, `accuracy_chart()`, `loop_diagram()`, `guards()`, `limits()` and `run()`.
- `scripts/sync_agent.py`: copies and validates `export/agent.json` from the agent repo into `cases/pharmacy/agent/data/`, with `SOURCE`.
- `cases/pharmacy/agent/page.md`: the page text. Every number is a reference; a test fails on a typed one, and the build fails on a recorded run that is not shown.
- Link preview image `static/og/pharmacy-agent.png`; the page is in the sitemap.
- `tests/test_agent.py`: contract, references, escaping of SQL and model text, broken references.

### Changed

- `/pharmacy/` has a short section "An agent that queries it" with the two headline numbers by reference, and the Pharmacy card on the home page links to the agent page.
- ADR 0005 is accepted.
- Code blocks in page text may be wider than the text column, so commands are not cut off.
- `data.read_source()` is shared by cases and agent pages.

### Not yet done

- The page text awaits the owner's review, and nothing is published: the branch `feat/agent-page` is not merged. The data comes from a commit of the agent repo that is not on GitHub yet.

## 2026-12-21 — Spec for the agent page

### Added

- `docs/specs/agent-page.md` (draft): a page at `/pharmacy/agent/` that presents the evaluation of [pharmacy-sql-agent](https://github.com/imam-db/pharmacy-sql-agent) from a vendored `export/agent.json`. Covers the data contract, the references that keep numbers out of the prose, the sections, design, tests, work steps and done criteria.
- `docs/adr/0005-companion-pages-under-a-case.md` (proposed): a case may have companion pages at `/<slug>/<name>/`, each with its own source repo and vendored data.
- Roadmap: the agent page steps. Docs map and ADR list updated.

No code and no page changed; `site/` is untouched.

## 2026-12-19 — Pharmacy data re-synced

### Changed

- `cases/pharmacy/data/` comes from `pharmacy-warehouse@e323dbe`, after that repo was translated to English ([imam-db/pharmacy-warehouse#3](https://github.com/imam-db/pharmacy-warehouse/pull/3)). Table titles in the results are English; every value is the same except the query timings in analysis 10, which change on every run.
- On the Pharmacy page, "SQL on GitHub" links point at the new commit, the timing row of finding 10 shows the new run, and the two categories in the finding 10 chart are now always in the same order.

## 2026-12-19 — Repo translated to English

### Changed

- All Indonesian prose is now English: README, CLAUDE.md, CHANGELOG, docs map, roadmap, spec, ADRs, code comments, error messages and CI step names. Decisions in the existing ADRs are unchanged.
- ADR files renamed to English slugs (`0001-one-site-many-cases.md`, `0002-case-export-data-contract.md`, `0003-static-site-from-python-generator.md`) and `templat.md` renamed to `template.md`; links updated.
- Names that come from the case data (for example `kerugian_juta`, `02_kerugian_kedaluwarsa.sql`, category names) are kept as exported.

### Added

- [ADR 0004](docs/adr/0004-english-only.md): code, docs and commit messages in English. It supersedes the part of ADR 0003 that said repo docs are in Indonesian.

## 2026-12-19 — Phase 5: card on vvizh.com

### Changed

- The Pharmacy Warehouse card on vvizh.com now has a "Live" badge and links to `https://warehouse.vvizh.com/pharmacy/`, with a screenshot of finding 2 from this site ([imam-db/vvizh#30](https://github.com/imam-db/vvizh/pull/30)). Before, the card linked to the GitHub repo.
- Spec §11: the last criterion is ticked. All phases in the roadmap are done.

## 2026-12-19 — Live at warehouse.vvizh.com

### Added

- The `vvizh-warehouse` Worker on Cloudflare Workers Builds, deployed from `main`, with the custom domain `warehouse.vvizh.com`. The dashboard steps were done by the owner.
- Verification results:
  - The home page, `/pharmacy/`, assets, preview images, `sitemap.xml` and `robots.txt` return 200.
  - `/pharmacy` redirects to `/pharmacy/`, and a missing page returns the custom 404.
  - Security headers and asset caching are in place.
  - All three fonts load, 12 charts render, and the page does not overflow.

### Not done yet

- `http://` is not redirected to `https://`, same as on vvizh.com. It can be enabled in Cloudflare: SSL/TLS → Edge Certificates → Always Use HTTPS. The setting applies to the whole `vvizh.com` zone.

## 2026-12-18 — Public repo

### Added

- Public repo [imam-db/vvizh-warehouse](https://github.com/imam-db/vvizh-warehouse). A push to `main` triggers CI, and the first run is green.
- The Pharmacy data source commit (`pharmacy-warehouse@30f88b2`) is on GitHub through [imam-db/pharmacy-warehouse#2](https://github.com/imam-db/pharmacy-warehouse/pull/2), so all the "SQL on GitHub" links on the Pharmacy page can be opened.

### Not done yet

- The Cloudflare steps (Workers Builds and the custom domain `warehouse.vvizh.com`) are done by the owner, see spec §4.1.
- GitHub warns that `actions/checkout@v4` and `astral-sh/setup-uv@v6` use Node.js 20, which is deprecated. CI still runs.

## 2026-12-18 — Phase 4 (local part): ready to deploy

### Added

- `.github/workflows/ci.yml`: ruff, pytest, build, and a check that the committed `site/` matches the build output.
- `wrangler.jsonc`: the `vvizh-warehouse` Worker serves `./site`, with a custom 404 page and trailing-slash redirects. Tried with `wrangler dev`: routes, 404, headers and assets work.
- The build writes `site/_headers` (nosniff, referrer policy, no framing, asset cache), `site/sitemap.xml` and `site/robots.txt`.
- `scripts/og_image.py` and `templates/og.html`: 1200×630 link preview images for the home page and each case, committed in `static/og/`. Pages use `og:image` and `twitter:card` when the image exists.
- Tests: deploy files and `og:image` (61 tests).
- Spec §4.1: how to deploy and the Cloudflare steps for the owner.

### Changed

- The home page title and text are shared by the page and the preview image.

## 2026-12-18 — Phase 3: charts and findings

### Added

- `src/warehouse_site/charts.py`: inline SVG charts drawn at build time. The kinds are bar, double bar (shared or per-series scale), dumbbell, heatmap and line. Every SVG has a `<title>` and `<desc>` containing its data, coordinates are rounded so the output is deterministic, and line chart axes use round numbers.
- `src/warehouse_site/findings.py` and `cases/<slug>/charts.toml`: the chart for each finding is defined in config (table, column, kind, format, label translations), which is checked at build time.
- `finding(id)` in `page.md`: the chart, the full result table in a `<details>`, and a "SQL on GitHub" link to the data source commit.
- `total()`, `lowest()`, `highest()`, `column()` for value references over one column.
- Pharmacy page: a *What the data says* section with 10 findings and 12 charts. The text is composed from the case repo's `analysis/README.md`, and all its numbers are referenced from the data.
- Tests: SVG validity, bar lengths, null values, wrong chart config, SQL links, charts not used on the page. 59 tests in total.

### Changed

- Spec §6, §7.2, §9, §11 and §12: new value references, the final chart per finding (with the reason it differs from the first design), how charts are tested, the criteria now met.

### Fixed

- Charts failed on null values. Now a bar without a value is drawn empty with the label "–", and line or dumbbell charts reject it with a clear message.

## 2026-12-18 — Phase 2: generator skeleton

### Added

- A uv project (`pyproject.toml`): Jinja2, jsonschema, markdown-it-py; pytest and ruff for development.
- `schemas/case-v1.schema.json` and `results-v1.schema.json`: data contract v1.
- `src/warehouse_site/data.py`: loads and validates case data (schema, major version, ids, row width, assets), `value()` that fails unless exactly one cell matches, `rows()` and `count()`.
- `src/warehouse_site/fmt.py`: English-style number formatting (`int`, `num`, `pct`, `idr`, `ms`, `date`, `ratio`).
- `src/warehouse_site/render.py` and `scripts/build.py`: `page.md` (TOML front matter + markdown + Jinja2) becomes HTML; the `architecture()`, `star_schema()` and `data_table()` blocks; `{#anchor}` headings; markdown tables wrapped in a scroll container.
- `scripts/sync_case.py`: copies the `export/` of a clean case repo into `cases/<slug>/data/`, validates it, and records the source commit in `SOURCE`.
- Home page, case page and 404 templates; CSS with the vvizh.com tokens; favicon.
- `cases/pharmacy/`: data from `pharmacy-warehouse@30f88b2` and English text for the case, architecture, star schema, testing and how-to-run sections. Findings follow in phase 3.
- The built `site/`.
- 43 tests: number formatting, broken value references, data that breaks the contract, internal links and anchors, deterministic build, a second sample case without changing the generator, `site/` matching its sources, and a heading regression.

### Decided

- Fonts are loaded from Google Fonts like vvizh.com (open question in spec §12).

## 2026-12-18 — Data contract v1 aligned with the Pharmacy export

### Changed

- `case.json` no longer contains the source commit, so its content does not change on every commit of the case repo; the source commit is still recorded in `cases/<slug>/data/SOURCE`.
- `kind`, `fact_type`, `grain`, `scd` and `summary` of each table come from the dbt model's `config.meta` in the case repo. `data` adds `stores`; an `analyses` list is added.
- New rules: `sql_path` may be a folder, decimals are rounded to 6 places, and query execution time is excluded from determinism.
- Roadmap: phase 1 is done in the pharmacy-warehouse repo.

## 2026-12-18 — Phase 0: docs foundation

### Added

- Spec `docs/specs/warehouse-site.md`: goal, version 1 scope, URL structure, data flow, data contract v1, value references, page content, design, testing, work steps, done criteria.
- ADR 0001: `warehouse.vvizh.com` as one site for many cases, one repo per case, permanent slugs.
- ADR 0002: data contract; the case repo exports versioned JSON with raw values, the site vendors a copy and references numbers through `value()`.
- ADR 0003: Python + Jinja2 generator, `site/` committed and checked by CI, SVG at build time, Cloudflare Workers, vvizh design, English content.
- `README.md`, `CLAUDE.md`, docs map, ADR list and template, roadmap.
