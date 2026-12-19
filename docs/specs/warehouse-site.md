# Spec: warehouse.vvizh.com

Status: **Draft** · Created: 2026-12-18 · Related ADRs: [0001](../adr/0001-one-site-many-cases.md), [0002](../adr/0002-case-export-data-contract.md), [0003](../adr/0003-static-site-from-python-generator.md)

## 1. Goal

One site that presents vvizh's data modelling and data warehouse cases, starting with Pharmacy Warehouse. Each case gets a page that explains the problem, how the data was modelled, what was found, and how its correctness is tested. Everything is taken from the case repo, not rewritten.

Visitors and what they get:

| Visitor | Time | What they should take away |
| --- | --- | --- |
| A recruiter or prospective client, coming from vvizh.com | ~2 minutes | What the case is, what was built, concrete business findings, and that everything can be checked |
| A data engineer or analyst | 10 minutes or more | The grain of each fact, how SCD2 and late-arriving data are handled, the SQL behind each finding, the reconciliation tests, then on to the repo and dbt docs |

Not goals: interactive BI dashboards, real-time data, or a place for other kinds of data projects ([ADR 0001](../adr/0001-one-site-many-cases.md)).

## 2. Scope

**Version 1:**

- Home page (`/`) with the list of cases.
- A complete Pharmacy case page (`/pharmacy/`): the case, architecture, star schema, 10 findings with charts, testing, and links.
- A 404 page.
- Data contract version 1 and its export command in the `pharmacy-warehouse` repo.
- Deploy to `warehouse.vvizh.com`.
- The Pharmacy Warehouse card on vvizh.com becomes a "Live" site linking to `/pharmacy/`.

**Out of scope for version 1** (candidates for later work):

- Star schema queries directly in the browser (DuckDB-WASM over a small Parquet subset).
- dbt docs under the same domain (`/pharmacy/docs/`). For now they stay on GitHub Pages and are linked.
- A second case.
- An Indonesian version.

## 3. URL structure

| URL | Contents |
| --- | --- |
| `/` | Home: a short introduction and a card per case |
| `/<slug>/` | Case page. The slug is permanent ([ADR 0001](../adr/0001-one-site-many-cases.md)) |
| `/<slug>/#<section>` | An anchor per section and per finding (e.g. `#finding-02`), so they can be linked directly |
| `/assets/` | CSS, local fonts if any, shared images |
| `/404.html` | Not found page |

## 4. Architecture and data flow

```mermaid
flowchart LR
  subgraph kasus["case repo (e.g. pharmacy-warehouse)"]
    A["analysis/*.sql + marts"] --> E["export command"]
    E --> X["export/case.json\nexport/results/*.json\nexport/assets/*.svg"]
  end
  subgraph situs["vvizh-warehouse repo"]
    S["scripts/sync_case.py"] --> C["cases/&lt;slug&gt;/data/ + SOURCE"]
    T["cases/&lt;slug&gt;/page.md\n(English text)"] --> B
    C --> B["scripts/build.py\n(Jinja2 + SVG)"]
    B --> O["site/ (committed)"]
  end
  X --> S
  O --> W["Cloudflare Workers Builds\nwarehouse.vvizh.com"]
```

1. The case repo runs its export command and commits `export/` ([ADR 0002](../adr/0002-case-export-data-contract.md)).
2. In the site repo, `uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse` copies `export/` into `cases/pharmacy/data/`. The script refuses if the case repo has uncommitted changes, then records the source commit in `SOURCE`.
3. `uv run python scripts/build.py` validates the data, renders the pages, and writes `site/`.
4. Commit and push. Workers Builds deploys `site/` ([ADR 0003](../adr/0003-static-site-from-python-generator.md)).

### 4.1 Deploy (phase 4)

- `wrangler.jsonc` serves `./site` as static assets, with `not_found_handling: "404-page"` and `html_handling: "auto-trailing-slash"` (`/pharmacy` redirects to `/pharmacy/`). There is no build command on Cloudflare: `site/` is already committed and checked by CI.
- `scripts/build.py` also writes `site/_headers` (security headers and caching for assets), `site/sitemap.xml` without `lastmod` so it stays deterministic, and `site/robots.txt`.
- The link preview image (`og:image`, 1200×630 PNG) is made by `scripts/og_image.py` from `templates/og.html` with headless Chrome or Edge, then committed in `static/og/`. It does not run in CI because it needs a browser. The `og:image` tag only appears when the image exists.
- CI (`.github/workflows/ci.yml`): `ruff`, `pytest`, build, then fail if `site/` differs from the committed one.

Cloudflare steps, done by the owner once the repo is on GitHub:

1. Cloudflare dashboard → Workers & Pages → Create → Import a repository → `imam-db/vvizh-warehouse`, production branch `main`.
2. Leave the build command empty. The default deploy command (`npx wrangler deploy`) reads `wrangler.jsonc`.
3. Worker `vvizh-warehouse` → Settings → Domains & Routes → Add → Custom domain `warehouse.vvizh.com`. The `vvizh.com` zone is already on Cloudflare, so DNS and the certificate are created automatically.
4. Check: `https://warehouse.vvizh.com/`, `/pharmacy/`, `/pharmacy` (redirects), a page that does not exist (404), and the link preview.

Before publishing, the Pharmacy data source commit (`cases/pharmacy/data/SOURCE`) must be on GitHub. If it is not, the "SQL on GitHub" links lead to a 404.

Site repo layout:

```
cases/<slug>/
  page.md          # page text (English) with value references, see §6
  charts.toml      # chart per finding: source table, columns, chart kind
  data/            # copy of export/ from the case repo (do not edit by hand)
    SOURCE         # repo, commit, sync date
schemas/case-v1.schema.json, results-v1.schema.json
templates/         # Jinja2: base, home, case, partials per section
scripts/build.py, sync_case.py, og_image.py
static/            # CSS, favicon, og/<name>.png
.github/workflows/ci.yml
src/warehouse_site/  # generator modules: load data, number formatting, SVG charts
site/              # build output, committed
tests/
wrangler.jsonc
```

## 5. Data contract version 1

Written by the case repo into `export/`. All files are UTF-8 with sorted keys and no wall-clock time.

**`case.json`**

```json
{
  "schema_version": "1.0",
  "slug": "pharmacy",
  "title": "Pharmacy Warehouse",
  "repo_url": "https://github.com/imam-db/pharmacy-warehouse",
  "docs_url": "https://imam-db.github.io/pharmacy-warehouse/",
  "data": { "seed": 42, "period_start": "2025-01-01", "period_end": "2025-12-31", "stores": 8, "branches": 9 },
  "stack": ["Postgres", "Python", "dbt", "DuckDB", "GitHub Actions"],
  "dbt": { "models": 37, "tests": 189, "seeds": 1 },
  "tables": [
    { "name": "fct_sales_line", "kind": "fact", "fact_type": "transaction",
      "grain": "One line item on one till transaction", "rows": 335466 },
    { "name": "dim_product", "kind": "dimension", "scd": 2,
      "summary": "Products, versioned when name, category, drug class, prescription rule or price changes", "rows": 221 }
  ],
  "analyses": ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10"],
  "assets": ["architecture.svg"]
}
```

**`results/<id>.json`**, one per analysis (`id` = two-digit number, e.g. `02`):

```json
{
  "schema_version": "1.0",
  "id": "02",
  "slug": "kerugian_kedaluwarsa",
  "sql_path": "analysis/02_kerugian_kedaluwarsa.sql",
  "tables": [
    {
      "title": "<query title from the first comment of the SQL>",
      "columns": [{ "name": "supplier", "type": "VARCHAR" }, { "name": "kerugian_juta", "type": "DOUBLE" }],
      "rows": [["PBF-04", 2.39]]
    }
  ]
}
```

- `fact_type`: `transaction`, `periodic_snapshot` or `accumulating_snapshot`. `scd` only exists on versioned dimensions (1 or 2).
- `kind`, `fact_type`, `grain`, `scd` and `summary` come from the dbt model's `config.meta` in the case repo, so there is one source and they also show in dbt docs. The text is already in English.
- `case.json` does not contain the source commit, so its content does not change on every commit of the case repo. The site records the source commit in `cases/<slug>/data/SOURCE`.

Rules:

- Values are stored raw: numbers as numbers, dates as ISO strings, null as `null`. No thousands separators or units inside values.
- Column names follow the case repo's SQL as they are, even when in Indonesian. Display labels are set in `charts.toml`.
- The order of the tables in one file matches the order of the queries in its SQL file.
- `sql_path` may point to a folder when the analysis has several files (e.g. `analysis/10_oltp_vs_star/`).
- Decimals are rounded to 6 places, enough for display and it removes parallel-summation noise.
- Exception to determinism: query execution time (analysis 10) is a measurement and changes on every run.
- `assets/` only contains images made by the case repo itself (e.g. the architecture diagram).
- An incompatible change (renaming or removing a key) bumps the version to `2.0`, and the site adds a new schema instead of changing the old one.

## 6. Page text and value references

`cases/<slug>/page.md` is markdown with Jinja2 blocks. The text is written in English. Every number that comes from the data is referenced, not typed:

```
Batches that arrive with little shelf life left expire
{{ value("02", table=2, where={"umur_pendek_saat_diterima": True}, col="peluang_kedaluwarsa_pct") | pct }}
of the time, against
{{ value("02", table=2, where={"umur_pendek_saat_diterima": False}, col="peluang_kedaluwarsa_pct") | pct }}
for normal ones.
```

- `value()` fails when the filter does not find exactly one row, when the column does not exist, or when the value is null.
- Other references (phases 2–3): `total()`, `lowest()`, `highest()` and `column()` over one numeric column (with an optional `where`), `rows(table_name)` and `count(kind)` from `case.json`, and `case.*`.
- `finding(id)` inserts that finding's chart, the full result table in a `<details>`, and the SQL link.
- Format filters: `int` (`335,466`), `pct` (`25.8%`), `idr` (`Rp 7.92 billion`, `Rp 2.4 million`), `ms`, `date`. English formatting everywhere.
- Derived comparisons such as "32 times" are computed in the template from two values (`ratio()`), not typed.
- Sentences that interpret the data must stay honest about the limits of synthetic data, like `analysis/README.md` in the case repo.

## 7. Pages

### 7.1 Home `/`

- The site title and one paragraph: what this site is (data modelling cases, each with a public repo and data that can be rebuilt).
- A card per case: title, one sentence, three stats from `case.json`, the stack, and a link to the case page.
- A link back to vvizh.com.
- When there is only one case, the home page still exists and does not redirect to it, so the home URL stays stable as cases are added.

### 7.2 Case page `/<slug>/`

Order of sections (anchor in parentheses):

1. **Opening** (`#top`): title, a paragraph about the case, 4 stats (e.g. sales lines, number of facts and dimensions, number of dbt tests, data period), buttons to the repo and dbt docs.
2. **The case** (`#case`): a table "what happens in the pharmacy → its data engineering challenge", as in the case repo's README.
3. **Architecture** (`#architecture`): the diagram from `assets/architecture.svg`, shown as an image that can be enlarged (link to the original file).
4. **Star schema** (`#model`): the fact and dimension tables from `case.json`, with fact type, grain, SCD and row count.
5. **Findings** (`#findings`, then `#finding-01` to `#finding-10`): one block per analysis with the question, an answer of one or two sentences with numbers from value references, one chart, the full data table inside `<details>`, and a "SQL on GitHub" link to `sql_path` at the source commit.
6. **How it is tested** (`#tests`): ledger vs snapshot reconciliation, incremental = full refresh, reproducible build, CI. The test count comes from `case.json`.
7. **Run it yourself** (`#run`): three commands from the case repo's README and a link to the repo.
8. **Footer:** the data source commit (`SOURCE`), sync date, link to vvizh.com.

Charts are defined in `cases/<slug>/charts.toml`: source table, label and value columns, kind (`bars`, `paired_bars`, `dumbbell`, `heatmap`, `lines`), format, and translations of data labels to English (`[labels]`). A chart that is not called through `finding()` in `page.md` fails the build.

First design of the Pharmacy charts (phase 0):

| # | Finding | Chart |
| --- | --- | --- |
| 01 | Near-expiry stock per branch | Horizontal bars |
| 02 | Expiry loss per supplier; short shelf life vs normal | Two side-by-side bars + bars per supplier |
| 03 | Supplier performance | Bars (on-time %) |
| 04 | Margin before/after a price increase | Dumbbell (two points per product) |
| 05 | Member cohort retention | Cohort × month heatmap |
| 06 | RFM segmentation | Double bars: member share vs revenue share |
| 07 | Stock transfer recommendations | Table only |
| 08 | Prescription vs non-prescription, peak hours | Hour × day heatmap |
| 09 | Impact of offline tills | Line of daily revisions |
| 10 | OLTP vs star schema | Difference bars per category + two query times |

What was settled in phase 3, after seeing the shape of each table:

| # | Chart | How it differs from the first design, and why |
| --- | --- | --- |
| 01 | Bars: share of stock that expires within 90 days per branch | – |
| 02 | Bars of short shelf life vs normal, then double bars per supplier (each measure on its own scale) | Separate scales, because the share of short-shelf-life batches (~10%) and the loss ratio (~0.2%) differ a lot in size |
| 03 | Double bars of late vs short deliveries per supplier, then a line of lateness per month | Shows that suppliers fail in different ways, and that there is no seasonal pattern |
| 04 | Dumbbell per category | Per category, not per product: the query result is per category |
| 05 | Cohort × month heatmap | – |
| 06 | Double bars of member share vs revenue share | – |
| 07 | Bars of value saved per transfer | A chart, not only a table: the smallness of the value is the message |
| 08 | Line of share of transactions per hour, weekday vs weekend | A line, not a heatmap: the export only has two day groups |
| 09 | Bars of share of late transactions per branch | Not a line of daily revisions: the export only contains a summary and the five worst days |
| 10 | Double bars per category: star schema vs OLTP | Query times are in the markdown table, not a chart |

## 8. Design

- Tokens from vvizh.com ([ADR 0003](../adr/0003-static-site-from-python-generator.md)): background `#060D0A`, accent `#39FF8F` (used sparingly: links, one highlighted series), text `#E8E8E8`, muted text `#8A8A8A`. Fonts DM Serif Display (headings), DM Sans (body), DM Mono (numbers, chart labels, code).
- Maximum reading width of about 70 characters for text. Charts and tables may be wider.
- Charts: one message per chart, the title is a finding sentence (not a table name), direct labels on the data instead of a legend where possible, series colours from a limited palette that passes contrast on the dark background. Every SVG has a `<title>` and `<desc>`, and its data is also available as a table.
- Responsive from 360 px. Wide charts adapt through `viewBox`, and wide tables scroll horizontally inside their container.
- Without JavaScript, all content stays readable. Chart tooltips (optional) are the only JavaScript.
- Meta: `title`, `description`, Open Graph (the architecture image as `og:image`), `canonical`.

## 9. Testing

- **Contract:** every file in `cases/*/data/` passes the JSON schema for its version. A test makes sure a broken file is rejected with a clear message.
- **Value references:** `value()` with zero rows, more than one row, a wrong column, or a null value fails the build. Tested with a small sample dataset.
- **Number formatting:** unit tests for `int`, `pct`, `idr`, `ms`, `date`, including zero, negative and very large values.
- **Charts:** each chart kind produces deterministic SVG that is valid XML, with `<title>` and `<desc>`; bar lengths are proportional; null values are handled; a wrong `charts.toml` config is rejected. No snapshot tests: the test on the committed `site/` already catches output changes.
- **Build:** running `scripts/build.py` twice produces an identical `site/`. All internal links and anchors in `site/` point to existing targets.
- **CI (GitHub Actions):** `ruff`, `pytest`, build, then `git diff --exit-code site/`.

Note: in the `pharmacy-warehouse` repo, pushes and pull requests did not trigger GitHub Actions; only `workflow_dispatch` ran (see that repo's CHANGELOG). The site repo needs checking from the first push. If the same happens, CI is run manually until GitHub Support replies.

## 10. Work steps

| Phase | Scope | Repo |
| --- | --- | --- |
| 0 | Docs foundation: ADR 0001–0003, this spec, roadmap | vvizh-warehouse |
| 1 | Contract v1 export: `analysis/run.py` writes raw JSON next to the markdown, `scripts/export_site.py` writes `case.json` and copies assets, tests, `export/` committed | pharmacy-warehouse |
| 2 | Generator skeleton: load and validate data, `value()`, number formatting, base templates, home page, case page without charts, sync | vvizh-warehouse |
| 3 | SVG charts and the 10 Pharmacy findings with English text | vvizh-warehouse |
| 4 | CI, `wrangler.jsonc`, public repo, deploy, custom domain (manual Cloudflare steps by the owner) | vvizh-warehouse |
| 5 | Card on vvizh.com: site type, link to `/pharmacy/`, screenshot from the live site | vvizh |

## 11. Done criteria

- [x] `warehouse.vvizh.com/` and `warehouse.vvizh.com/pharmacy/` are live over HTTPS.
- [x] Every number on the Pharmacy page comes from `cases/pharmacy/data/`, and the build fails if any reference is broken.
- [x] All 10 findings are shown with a chart, a data table, and a link to their SQL at the source commit.
- [x] The page is fully readable without JavaScript and looks right at 360 px width and on desktop.
- [x] Two builds from the same sources produce an identical `site/`, and CI makes sure the committed `site/` matches its sources.
- [x] Adding a second case only needs a new `cases/<slug>/`, without changing the generator (shown with a small sample case in the tests).
- [x] The Pharmacy Warehouse card on vvizh.com links to `/pharmacy/` as a live site.

## 12. Open questions

- The English text of each finding is composed from `analysis/README.md` (in Indonesian) in the case repo. The draft was written in phase 3 and **awaits the owner's review** before publishing in phase 4.
- Should dbt docs move to `/pharmacy/docs/` so visitors stay on one domain? Postponed until version 1 is published.
- ~~Fonts: Google Fonts or self-hosted?~~ Decided in phase 2: loaded from Google Fonts like vvizh.com, so they match the portfolio exactly and no font files are in the repo. Can be revisited if privacy or speed becomes a problem.
- ~~`og:image` does not exist yet.~~ Decided in phase 4: a PNG per page from `scripts/og_image.py`, see §4.1.
