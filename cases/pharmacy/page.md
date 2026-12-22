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

## What the data says {#findings}

Ten questions a pharmacy chain's managers would ask, each answered by one SQL query against the star schema. The data is simulated, so some findings say as much about the simulator as about pharmacies; those are called out rather than dressed up. Every number on this page is read from the query results at build time.

### Expiry risk is low, and it sits in slow sellers {#finding-01}

Of {{ (total('01', table=1, col='nilai_stok_juta') * 1000000) | idr(1) }} of stock at cost on 31 December, only {{ (total('01', table=1, col='exp_90_hari_juta') * 1000000) | idr(1) }} expires within 90 days. The central warehouse holds {{ (100 * value('01', table=1, where={'cabang': 'GDG-01'}, col='exp_90_hari_juta') / total('01', table=1, col='exp_90_hari_juta')) | pct(0) }} of that amount, though only a small share of its much larger stock. The store with the highest share is YOG-01, at {{ value('01', table=1, where={'cabang': 'YOG-01'}, col='porsi_90_hari_pct') | pct }}. The largest single item is a diabetes tablet that sells slowly: {{ value('01', table=2, where={'sku': 'PRD-0107'}, col='qty') | int }} tablets across {{ value('01', table=2, where={'sku': 'PRD-0107'}, col='cabang') }} branches, {{ value('01', table=2, where={'sku': 'PRD-0107'}, col='hari_tercepat') }} days from expiry.

First-expiry-first-out picking and a rule against shipping batches with under 30 days left keep the risk low. The next two findings look for where the remaining losses come from.

{{ finding('01') }}

### Short-dated deliveries cause most expiry losses {#finding-02}

A batch that arrives with under 210 days of shelf life ends up expired {{ value('02', table=2, where={'umur_pendek_saat_diterima': True}, col='peluang_kedaluwarsa_pct') | pct }} of the time. A batch with a normal shelf life expires {{ value('02', table=2, where={'umur_pendek_saat_diterima': False}, col='peluang_kedaluwarsa_pct') | pct }} of the time, so a short-dated batch is {{ ratio(value('02', table=2, where={'umur_pendek_saat_diterima': True}, col='peluang_kedaluwarsa_pct'), value('02', table=2, where={'umur_pendek_saat_diterima': False}, col='peluang_kedaluwarsa_pct')) }} times as likely to be thrown away.

PBF-04 sends the most short-dated batches ({{ value('02', table=1, where={'supplier': 'PBF-04'}, col='batch_umur_pendek_pct') | pct }} of what it delivers). It also has the highest expiry loss relative to purchases, {{ value('02', table=1, where={'supplier': 'PBF-04'}, col='kerugian_per_pembelian_pct') | pct(2) }}, against {{ value('02', table=1, where={'supplier': 'PBF-05'}, col='kerugian_per_pembelian_pct') | pct(2) }} for PBF-05. Expiry cost {{ (total('02', table=1, col='kerugian_juta') * 1000000) | idr(1) }} over the year.

**What to do:** refuse batches with under 210 days left, or accept them only with a right of return, starting with PBF-04.

{{ finding('02') }}

### Suppliers fail in different ways {#finding-03}

PBF-04 is the slowest: {{ value('03', table=1, where={'supplier': 'PBF-04'}, col='lead_rata2_hari') | num }} days on average against a promised {{ value('03', table=1, where={'supplier': 'PBF-04'}, col='lead_janji_hari') }}, and {{ value('03', table=1, where={'supplier': 'PBF-04'}, col='terlambat_pct') | pct }} of its order lines arrive late. PBF-03 is rarely late but short-ships most often ({{ value('03', table=1, where={'supplier': 'PBF-03'}, col='kurang_kirim_pct') | pct }} of lines), and the missing goods take about {{ value('03', table=1, where={'supplier': 'PBF-03'}, col='hari_menunggu_sisa') | num(0) }} more days to come.

Late deliveries vary from {{ lowest('03', table=2, col='terlambat_pct') | pct }} to {{ highest('03', table=2, col='terlambat_pct') | pct }} a month with no rainy-season pattern: January to March are among the lowest months. The simulator does not model seasons in delivery, and with a few dozen orders a month, swings this size are within chance.

One lesson from writing this query: the first version showed most December orders arriving late. The culprit was opening-stock orders from December of the year before, grouped into the same month because the query grouped by month without the year. The query now keeps to the simulated year.

{{ finding('03') }}

### Price rises lift margin; the history makes that measurable {#finding-04}

For the {{ total('04', table=1, col='produk_naik_harga') | int }} products that went up in price, gross margin rose in every category, for example pain and fever from {{ value('04', table=1, where={'kategori': 'Analgesik & Antipiretik'}, col='margin_sebelum_pct') | pct }} to {{ value('04', table=1, where={'kategori': 'Analgesik & Antipiretik'}, col='margin_sesudah_pct') | pct }}, and skin from {{ value('04', table=1, where={'kategori': 'Kulit'}, col='margin_sebelum_pct') | pct }} to {{ value('04', table=1, where={'kategori': 'Kulit'}, col='margin_sesudah_pct') | pct }}. Daily volume moved between {{ lowest('04', table=1, col='perubahan_volume_pct') | pct }} and +{{ highest('04', table=1, col='perubahan_volume_pct') | pct }} with no consistent direction. The simulator has no price elasticity, so that is noise; on real data the same query would show whether higher prices cost sales.

The before-and-after split is possible only because every sales line points at the product version in force that day. If `dim_product` kept only the latest price (SCD Type 1), the year's revenue would read {{ (value('04', table=2, col='pendapatan_harga_terbaru_miliar') * 1000000000) | idr(2) }} instead of {{ (value('04', table=2, col='pendapatan_aktual_miliar') * 1000000000) | idr(2) }}, overstated by {{ value('04', table=2, col='selisih_pct') | pct }}.

{{ finding('04') }}

### Member retention declines steadily, the same for every cohort {#finding-05}

Month 1 retention ({{ lowest('05', table=1, col='bulan_1') | pct(0) }}–{{ highest('05', table=1, col='bulan_1') | pct(0) }}) is higher than month 0 ({{ lowest('05', table=1, col='bulan_0') | pct(0) }}–{{ highest('05', table=1, col='bulan_0') | pct(0) }}) because month 0 is a partial month: members join part-way through it. From there retention falls steadily, to {{ lowest('05', table=1, col='bulan_6') | pct(0) }}–{{ highest('05', table=1, col='bulan_6') | pct(0) }} by month 6. The cohorts look alike, slightly lower for later ones, so a welcome programme for new members need not vary by sign-up month.

{{ finding('05') }}

### The members to win back, and why tiers miss them {#finding-06}

Champions are {{ value('06', table=1, where={'segmen': '1 Champions'}, col='member_pct') | pct(0) }} of members and bring {{ value('06', table=1, where={'segmen': '1 Champions'}, col='pendapatan_pct') | pct(0) }} of member revenue. The segment to act on is **at risk**: {{ value('06', table=1, where={'segmen': '4 Berisiko hilang'}, col='member_pct') | pct(0) }} of members who used to shop often ({{ value('06', table=1, where={'segmen': '4 Berisiko hilang'}, col='transaksi_rata2') | num(0) }} transactions on average) and brought {{ value('06', table=1, where={'segmen': '4 Berisiko hilang'}, col='pendapatan_pct') | pct(0) }} of revenue, but whose last visit was a median {{ value('06', table=1, where={'segmen': '4 Berisiko hilang'}, col='recency_median_hari') | int }} days ago. They are the target for a win-back campaign.

The loyalty tier does not show who is active now: {{ value('06', table=2, where={'tier': 'silver'}, col='tidak_aktif_pct') | pct(0) }} of silver and {{ value('06', table=2, where={'tier': 'gold'}, col='tidak_aktif_pct') | pct(0) }} of gold members are inactive, and gold members score slightly below silver on spend. Tiers come from lifetime spend and never go down, so campaigns should use RFM instead.

{{ finding('06') }}

### Moving stock between stores saves little {#finding-07}

Once the warehouse is credited with the combined sales rate of the stores it supplies, only small moves between stores remain. The {{ column('07', table=1, col='nilai_diselamatkan_ribu') | length }} best suggestions save {{ (total('07', table=1, col='nilai_diselamatkan_ribu') * 1000) | idr(0) }} in all, for example {{ value('07', table=1, where={'dari': 'YOG-01', 'sku': 'PRD-0011'}, col='qty_transfer') | int }} tubes of diclofenac gel from YOG-01 to SBY-01, {{ value('07', table=1, where={'dari': 'YOG-01', 'sku': 'PRD-0011'}, col='hari_ke_kedaluwarsa') }} days before they expire.

The first version of the query treated the warehouse as selling nothing, so it suggested "moving" vitamin D3 out of a warehouse that would have shipped it to stores anyway. Reacting to near-expiry stock pays little; the bigger lever is keeping short-dated batches out in the first place (finding 2).

{{ finding('07') }}

### Prescriptions bring bigger baskets {#finding-08}

Around {{ lowest('08', table=1, col='transaksi_resep_pct') | pct(0) }}–{{ highest('08', table=1, col='transaksi_resep_pct') | pct(0) }} of transactions in every store carry a prescription, which is the simulator's setting for all stores. They bring {{ lowest('08', table=1, col='penjualan_resep_pct') | pct(0) }}–{{ highest('08', table=1, col='penjualan_resep_pct') | pct(0) }} of sales because the basket is bigger: {{ (lowest('08', table=1, col='nilai_transaksi_resep_ribu') * 1000) | idr(0) }} to {{ (highest('08', table=1, col='nilai_transaksi_resep_ribu') * 1000) | idr(0) }} against {{ (lowest('08', table=1, col='nilai_transaksi_bebas_ribu') * 1000) | idr(0) }} to {{ (highest('08', table=1, col='nilai_transaksi_bebas_ribu') * 1000) | idr(0) }} without one.

The day has two peaks, mid-morning and early evening, with the same shape on weekdays and weekends. The simulator uses one hourly curve for every store and day and changes only the weekend volume, so the "busiest hour" that differs between stores is chance: the two peaks weigh the same.

{{ finding('08') }}

### Offline tills make the morning report wrong more often than it looks {#finding-09}

Between {{ lowest('09', table=1, col='telat_pct') | pct(1) }} and {{ highest('09', table=1, col='telat_pct') | pct(1) }} of each store's transactions reach the warehouse more than an hour late, a median of {{ lowest('09', table=1, col='median_jam_telat') | num(0) }}–{{ highest('09', table=1, col='median_jam_telat') | num(0) }} hours and at most {{ highest('09', table=1, col='maks_jam_telat') | num(0) }}. The effect on the daily report is larger than that suggests:

- Net sales in the morning report, built after the nightly extract, are revised by {{ value('09', table=2, col='revisi_rata2_pct') | pct }} on average.
- The revision exceeds 1% on {{ value('09', table=2, col='hari_revisi_di_atas_1pct') | int }} of {{ value('09', table=2, col='hari') | int }} days.
- The largest is +{{ value('09', table=2, col='revisi_maks_pct') | pct }}, on {{ value('09', table=3, where={'revisi_pct': highest('09', table=3, col='revisi_pct')}, col='tanggal') | date }}, when {{ value('09', table=3, where={'revisi_pct': highest('09', table=3, col='revisi_pct')}, col='transaksi_masuk_telat') | int }} transactions from an offline till arrived late.
- Downward revisions are more common ({{ value('09', table=2, col='hari_revisi_turun') | int }} days) because sales voided the next day still count in the morning report. Upward revisions are rarer but larger.

**What to do:** mark the morning report as provisional, and show which stores have tills that have not synced. This can be measured at all only because the raw layer keeps every version of every transaction with its extract time.

{{ finding('09') }}

### The same question against the source and the star schema {#finding-10}

The question: net sales by month, category, city and member status.

| | OLTP (Postgres) | Star schema (DuckDB) |
| --- | ---: | ---: |
| Joins | {{ value('10', table=1, where={'ukuran': 'join'}, col='oltp_postgres') }} | {{ value('10', table=1, where={'ukuran': 'join'}, col='star_duckdb') }} |
| Lines of SQL | {{ value('10', table=1, where={'ukuran': 'baris_sql'}, col='oltp_postgres') }} | {{ value('10', table=1, where={'ukuran': 'baris_sql'}, col='star_duckdb') }} |
| Median of 5 runs, laptop | {{ value('10', table=1, where={'ukuran': 'waktu_median_5x_ms'}, col='oltp_postgres') | ms }} | {{ value('10', table=1, where={'ukuran': 'waktu_median_5x_ms'}, col='star_duckdb') | ms }} |
| Total net sales | {{ value('10', table=2, col='oltp') | idr(2) }} | {{ value('10', table=2, col='star') | idr(2) }} |

The totals match. The breakdown does not: the operational database only knows each product's category *today*, so {{ value('10', table=3, where={'kategori': 'Vitamin & Suplemen'}, col='selisih') | idr(1) }} of sales from products later reclassified as immune support are counted there all year, although they sold as vitamins before the change. The star schema gets it right because `dim_product` keeps versions.

Most of the speed difference comes from the engines (columnar DuckDB against row-based Postgres), not only from the model. The Postgres plan hash-joins every table over the sales lines and spills to disk with the default `work_mem`. The fair comparison is the shape of the query and the correctness of its answer; the timings change on every run.

{{ finding('10') }}

## How it is tested {#tests}

- **{{ case.dbt.tests | int }} dbt tests** cover keys and relationships on every table, and a custom test checks that each versioned dimension has no gaps, no overlaps and exactly one current version.
- **Reconciliation between independent sources.** The running total of the stock movement ledger must equal the daily stock snapshot for every batch, branch and day. The two are built from different source tables.
- **Incremental equals full refresh.** The sales fact is built incrementally up to 80% of the extract batches, loaded with the rest, and compared row by row with a full rebuild.
- **Reproducible.** Two builds from scratch with the same seed produce identical marts.
- **CI** runs all of this, plus SQL linting and a 60-day simulation, and publishes the [dbt docs]({{ case.docs_url }}).

## An agent that queries it {#agent}

The same star schema is also queried by a language model. Given only table and column names, an agent answers {{ agent_result("F").accuracy_pct | pct(0) }} of a set of hard questions correctly; given this warehouse's dbt documentation and a short list of rules, {{ agent_result("D").accuracy_pct | pct(0) }}. [The evaluation](/pharmacy/agent/) shows every variant, the failures and the recorded runs, step by step.

## Its documents, searched {#retrieval}

The writing around this warehouse (the decision records, the spec, the dbt descriptions) is itself searchable. Asked questions it had not seen before, a model given the best excerpts answered {{ retrieval_result("R3").accuracy_pct | pct(0) }} correctly, and {{ retrieval_result("R4").accuracy_pct | pct(0) }} when given every document at once. Where an answer existed, every wrong one was a passage the search did not find. [The retrieval page](/pharmacy/retrieval/) has the three searches, the failures and recorded examples.

## Run it yourself {#run}

You need [uv](https://docs.astral.sh/uv/) and Postgres 16 or newer, for example through Docker.

```bash
git clone {{ case.repo_url }}.git
docker compose up -d
uv run python scripts/build_all.py
```

The last command simulates the year, extracts it night by night, builds and tests the warehouse, and writes the analyses. Details are in the [repository README]({{ case.repo_url }}#readme).
