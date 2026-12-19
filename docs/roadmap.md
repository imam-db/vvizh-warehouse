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

## Later work (not scheduled)

- Star schema queries in the browser (DuckDB-WASM over a small Parquet subset)
- dbt docs at `/<slug>/docs/`
- A second case
- An Indonesian version
