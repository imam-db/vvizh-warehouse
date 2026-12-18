+++
summary = "A data warehouse built from a fictional pharmacy chain's operational database. A simulator writes a year of sales, stock and purchasing into Postgres, a nightly extract keeps every version of every row, and dbt turns it into a star schema that is tested against its source."
description = "Pharmacy Warehouse: from a pharmacy chain's Postgres database to a tested star schema in DuckDB and dbt, with history-tracked dimensions, four kinds of fact table and ten business analyses."
architecture_alt = "Architecture: a simulator writes to a Postgres OLTP database; a nightly extract appends every changed row to a raw layer in DuckDB; dbt builds staging models and a star schema of four fact tables surrounded by eight dimensions, three of them SCD Type 2. A footer lists the checks CI runs."

[[stats]]
label = "Sales lines"
value = "{{ rows('fct_sales_line') | int }}"

[[stats]]
label = "Star schema"
value = "{{ count('fact') }} facts · {{ count('dimension') }} dims"

[[stats]]
label = "dbt tests"
value = "{{ case.dbt.tests | int }}"

[[stats]]
label = "Net sales, {{ case.data.period_start[:4] }}"
value = "{{ value('10', table=2, col='star') | idr(2) }}"
+++

## The case {#case}

*Apotek Sehat Bersama* is a fictional pharmacy chain: {{ case.data.stores }} pharmacies in four cities and a central warehouse. A simulator plays the part of its till and purchasing software for a year, from {{ case.data.period_start | date }} to {{ case.data.period_end | date }}. The data is made messy on purpose, the way real operational data is:

| What happens at the pharmacy | What it asks of the data model |
| --- | --- |
| Prices rise, products change category, members move city, cashiers move branch | **SCD Type 2**: a sale in March must keep March's price and category |
| A branch till goes offline and its sales arrive up to two days later | **Late-arriving data**: an incremental model must not miss them |
| A sale is voided the next day | A fact that changes after it was loaded |
| Medicines come in batches with expiry dates and are sold first-expiry-first-out | Stock per batch, a daily stock snapshot, expiry losses per supplier |
| Purchase orders are received in parts, late, then paid | An accumulating snapshot whose milestones may not have happened yet |

Everything is generated from one seed, so the whole warehouse can be rebuilt byte for byte.

## Architecture {#architecture}

{{ architecture() }}

1. **OLTP.** A normalised Postgres schema where constraints enforce the business rules: prescription-only medicines need a prescription, stock cannot go negative, a product has one active price.
2. **Extract.** Every night, rows changed since the last watermark are read from one consistent snapshot and appended to a raw layer in DuckDB. Raw is never updated, so it holds every version of every row.
3. **Warehouse.** dbt builds staging models, versioned dimensions from the raw history, and the star schema below.

## The star schema {#model}

Four fact tables, one of each kind Kimball describes, share the same dimensions. Dimensions marked SCD Type 2 keep a row per version; each fact row points at the version that was in force when the event happened.

{{ star_schema() }}

## How it is tested {#tests}

- **{{ case.dbt.tests | int }} dbt tests** cover keys and relationships on every table, and a custom test checks that each versioned dimension has no gaps, no overlaps and exactly one current version.
- **Reconciliation between independent sources.** The running total of the stock movement ledger must equal the daily stock snapshot for every batch, branch and day. The two are built from different source tables.
- **Incremental equals full refresh.** The sales fact is built incrementally up to 80% of the extract batches, loaded with the rest, and compared row by row with a full rebuild.
- **Reproducible.** Two builds from scratch with the same seed produce identical marts.
- **CI** runs all of this, plus SQL linting and a 60-day simulation, and publishes the [dbt docs]({{ case.docs_url }}).

## Run it yourself {#run}

You need [uv](https://docs.astral.sh/uv/) and Postgres 16 or newer, for example through Docker.

```bash
git clone {{ case.repo_url }}.git
docker compose up -d
uv run python scripts/build_all.py
```

The last command simulates the year, extracts it night by night, builds and tests the warehouse, and writes the analyses. Details are in the [repository README]({{ case.repo_url }}#readme).
