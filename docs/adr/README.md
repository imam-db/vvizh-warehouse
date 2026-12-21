# Architecture Decision Records

Records of **why** big decisions were made. An accepted ADR is not edited; when a decision changes, write a new ADR and mark the old one "Superseded by NNNN". Template: [template.md](template.md).

| No. | Title | Status | Date |
| --- | --- | --- | --- |
| [0001](0001-one-site-many-cases.md) | warehouse.vvizh.com as one site for many cases, one repo per case | Accepted | 2026-12-18 |
| [0002](0002-case-export-data-contract.md) | Data contract: case repos export versioned JSON, the site vendors a copy | Accepted | 2026-12-18 |
| [0003](0003-static-site-from-python-generator.md) | Static site from a Python generator, output committed, hosted on Cloudflare Workers | Accepted; language of repo docs superseded by 0004 | 2026-12-18 |
| [0004](0004-english-only.md) | Code, docs and commit messages in English | Accepted | 2026-12-19 |
| [0005](0005-companion-pages-under-a-case.md) | A case may have companion pages under its URL | Accepted | 2026-12-21 |
| [0006](0006-a-script-and-a-service-call-on-the-agent-page.md) | The agent page may run a script that calls the agent's service | Accepted | 2026-12-21 |
