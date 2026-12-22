# Roadmap

Technical details: [specs/warehouse-site.md](specs/warehouse-site.md) (§10 work steps, §11 done criteria).

| Phase | Scope | Repo | Status |
| --- | --- | --- | --- |
| 0 | Docs foundation: ADR 0001–0003, spec, roadmap | vvizh-warehouse | Done |
| 1 | Contract v1 export (`export/` with `case.json`, `results/*.json`, assets) | pharmacy-warehouse | Done |
| 2 | Generator skeleton: data validation, `value()`, number formatting, home page, case page without charts, sync | vvizh-warehouse | Done |
| 3 | SVG charts and the 10 Pharmacy findings (English text, reviewed by the owner) | vvizh-warehouse | Done |
| 4 | CI, `wrangler.jsonc`, public repo, deploy, custom domain `warehouse.vvizh.com` | vvizh-warehouse | Done: live at [warehouse.vvizh.com](https://warehouse.vvizh.com/) |
| 5 | Pharmacy card on vvizh.com becomes a live site linking to `/pharmacy/` | vvizh | Done ([imam-db/vvizh#30](https://github.com/imam-db/vvizh/pull/30)) |

## Agent page

Technical details: [specs/agent-page.md](specs/agent-page.md). Decision: [ADR 0005](adr/0005-companion-pages-under-a-case.md).

| Step | Scope | Repo | Status |
| --- | --- | --- | --- |
| 0 | Spec and ADR 0005 | vvizh-warehouse | Done |
| 1 | Align the version key of `export/agent.json` | pharmacy-sql-agent | Done |
| 2 | Schema, loader, references, sync, tests | vvizh-warehouse | Done |
| 3 | Templates, chart, page text; links from `/pharmacy/` and the home card | vvizh-warehouse | Done |
| 4 | Link preview image, sitemap, review at 360 px and desktop, text review | vvizh-warehouse | Done |
| 5 | Merge and deploy | vvizh-warehouse | Done, 2026-12-21 |
| 6 | Portfolio card on vvizh.com | vvizh | Done, 2026-12-21 |
| 7 | Form for the live demo ([ADR 0006](adr/0006-a-script-and-a-service-call-on-the-agent-page.md)) | vvizh-warehouse | Switched on 2026-12-21: the front matter names the deployed front door and its Turnstile site key |

## Retrieval page

Technical details: [specs/retrieval-page.md](specs/retrieval-page.md). Decision it rests on: [ADR 0005](adr/0005-companion-pages-under-a-case.md).

| Step | Scope | Repo | Status |
| --- | --- | --- | --- |
| 0 | Spec | vvizh-warehouse | Draft written 2026-12-22; the owner accepted its five proposals |
| 1 | Export script, examples, miss causes, `export/retrieval.json` | pharmacy-docs-retrieval | Done, 2026-12-22 (`078d0ae`) |
| 2 | Generalise sync and rendering for two companion pages | vvizh-warehouse | Done; the agent page's HTML changed only by the paragraph that links to the new page |
| 3 | Schema, loader, references, first sync, tests | vvizh-warehouse | Done |
| 4 | Template, charts, diagram, page text; links from the other Pharmacy pages and the home card | vvizh-warehouse | Done on the branch |
| 5 | Link preview image, sitemap, review at 360 px and desktop, text review | vvizh-warehouse | Image, sitemap and both widths done; **the owner's review of the text is open** |
| 6 | Merge and deploy | vvizh-warehouse | Not started |
| 7 | Portfolio card on vvizh.com | vvizh | Not started |

## Later work (not scheduled)

- Star schema queries in the browser (DuckDB-WASM over a small Parquet subset)
- dbt docs at `/<slug>/docs/`
- A second case
- An Indonesian version
