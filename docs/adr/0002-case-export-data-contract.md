# 0002. Data contract: case repos export versioned JSON, the site vendors a copy

- Status: Accepted
- Date: 2026-12-18

## Context

The site ([ADR 0001](0001-one-site-many-cases.md)) shows numbers, tables and charts from each case. Those numbers must match exactly what the case repo produces. In Pharmacy Warehouse the source is the analysis queries (`analysis/NN_*.sql`) over the star schema. Right now their results are only written as markdown with Indonesian number formatting (`analysis/results/*.md`), which machines cannot read reliably.

The full warehouse is about 100 MB (DuckDB) and is built by a simulator. The site must not depend on building the warehouse, on a running database, or on cross-repo tokens.

## Decision

- **The case repo exports; the site does not query.** Each case repo has an export command that writes an `export/` folder containing:
  - `case.json`: the case identity (slug, title, repo URL, dbt docs URL, seed, data period), headline statistics (row count per fact, number of dbt models and tests read from the manifest), and the contract version (`schema_version`).
  - `results/<id>.json`: one file per analysis, with its title, SQL path, and each result table as `columns` (name and type) plus `rows` with **raw values**. Number formatting and display language are the site's job.
- **One source of numbers.** The export runs the same analysis SQL that produces the markdown in the case repo. There is no second query that could give a different result.
- **Aggregates only.** The export contains no raw transaction rows. It is small (kilobytes) and safe to publish.
- **Deterministic.** No wall-clock time. Keys and rows have a fixed order, so the same export produces the same bytes and a git diff only appears when the data changes.
- **The site vendors a copy.** The site repo keeps a copy in `cases/<slug>/data/`, fetched by a sync script from the case repo at a specific commit. The source commit is recorded in `cases/<slug>/data/SOURCE`. The site is built only from that copy.
- **The contract is validated.** The site repo validates each copy against the JSON schema for the supported `schema_version`. An incompatible change bumps the major version.
- **Numbers in prose are not typed by hand.** Page text refers to values through template functions, for example `value("02", tabel=2, baris={"umur_pendek": "ya"}, kolom="peluang_pct")`. The generator fails when a reference does not find exactly one value.

## Options considered

- **The site reads the analysis markdown:** no new export needed, but parsing markdown tables with Indonesian number formatting is fragile, and the data types are lost.
- **The site fetches data from GitHub at runtime (raw URL or release):** no copying, but pages depend on another service when opened, and the version shown can change without a commit in the site repo.
- **Git submodule or cross-repo build in CI:** always up to date, but needs a cross-repo token and makes local builds harder. Cases like Pharmacy rarely change once finished.
- **Exporting the full warehouse (Parquet/DuckDB) to query in the browser:** attractive for a demo, but tens of MB and contains row-level data. Recorded as later work with a small subset (see the spec).
- **Writing numbers directly in the page text:** fastest, but the numbers silently drift when the case data changes.

## Consequences

- Each case repo needs an export command and its tests. For Pharmacy this is a small change to `analysis/run.py` plus one script, recorded in that repo itself.
- Updating the data on the site is a deliberate step: run the sync, review the diff, then commit. The site never changes because a case repo changed silently.
- Text that mentions numbers stays correct after a data update, or the build fails with a message pointing at the broken reference.
- The site repo holds a copy of the data (kilobytes) and must keep the contract schema for every version still in use.
