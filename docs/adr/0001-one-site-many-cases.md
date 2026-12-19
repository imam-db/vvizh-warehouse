# 0001. warehouse.vvizh.com as one site for many cases, one repo per case

- Status: Accepted
- Date: 2026-12-18

## Context

The first data modelling case, [Pharmacy Warehouse](https://github.com/imam-db/pharmacy-warehouse), only had a GitHub repo and the default dbt docs on GitHub Pages. On the vvizh.com portfolio, its card linked straight to GitHub ([vvizh ADR 0012](https://github.com/imam-db/vvizh/blob/main/docs/adr/0012-work-boleh-berisi-repo-publik.md)). Visitors who are not data engineers could not see what the modelling produced: the findings only existed as markdown tables inside the repo.

More cases like this will come, for example a warehouse for another domain. If every case builds its own site, the look, the deployment and the quality will differ from case to case, and every case needs a new subdomain.

## Decision

- **One site, many cases.** `warehouse.vvizh.com` is the home for all data modelling / data warehouse cases. The home page (`/`) lists the cases, and each case has a page at `/<slug>/`. The first case is `/pharmacy/`.
- **Case URLs are permanent.** A slug is not renamed once published, because the card on vvizh.com and outside links point to it.
- **One repo per case, the site in its own repo.** Each case keeps its own repo with its code, CI, tests, dbt docs and findings. The site lives in a separate repo, `imam-db/vvizh-warehouse`, and only presents what the cases produce. Data logic is not rewritten in the site repo.
- **One card on vvizh.com per case,** linking to the case page (`/pharmacy/`), not to the site home. Each case can be "Live" on its own.
- **Scope of the name "warehouse":** cases whose core is data modelling and data warehousing (OLTP to star schema, SCD, facts and dimensions, data quality). Other kinds of data projects, such as ingest pipelines or dashboards, stay as their own cards on vvizh.com with their own sites.

## Options considered

- **One site per case** (`pharmacy.vvizh.com`, etc.): simple for the first case, but every new case repeats the scaffolding, design and deployment, and subdomains keep multiplying.
- **A page inside vvizh.com** (`vvizh.com/work/pharmacy`): the portfolio is a single-page React site. Adding detail pages with charts and tables per case changes its architecture, and every case adds to the portfolio bundle.
- **The site inside the case repo** (a `site/` folder in `pharmacy-warehouse`, like `listening.vvizh.com` in the Spotify repo): fits one case, but a home for many cases cannot belong to one of them.
- **Subdomain `data.vvizh.com`:** more general, but it would hold project types that already have their own place on vvizh.com. "Warehouse" describes the content precisely.
- **Only dbt docs on their own subdomain:** cheap, but dbt docs are technical documentation (lineage, columns). They do not tell the story of the case and its findings.

## Consequences

- A new case only has to provide output that follows the data contract ([ADR 0002](0002-case-export-data-contract.md)) and its page text. The scaffolding, design and deployment already exist.
- Two repos have to stay in step: the case repo exports, the site repo presents. The versioned data contract is the boundary between them.
- The Pharmacy Warehouse card on vvizh.com will change from type `repo` to a "Live" site once the `/pharmacy/` page is published. That change is made in the vvizh repo under its own rules, including vvizh ADR 0003 (only claims backed by evidence).
- Changing the subdomain or a slug later means setting up a permanent redirect from the old address.
