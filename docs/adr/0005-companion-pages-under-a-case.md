# 0005. A case may have companion pages under its URL

- Status: Accepted
- Date: 2026-12-21

## Context

The site holds data modelling cases, one page per case at `/<slug>/` ([ADR 0001](0001-one-site-many-cases.md)). A second project now builds on the Pharmacy case without being a modelling case itself: [pharmacy-sql-agent](https://github.com/imam-db/pharmacy-sql-agent), an LLM agent that answers questions over the Pharmacy star schema, with an evaluation of what the warehouse's documentation is worth to it. It has its own repo, its own export and its own results, and it needs a page.

ADR 0001 says the site is not a home for other kinds of data projects. The agent page is not a new kind of case, but it is also not part of the Pharmacy page: it comes from another repo, changes on its own schedule, and would double the length of a page that is already long.

## Decision

- **A case may have companion pages at `/<slug>/<name>/`.** A companion page presents work that is built on that case's warehouse and cannot be understood without it. The first is `/pharmacy/agent/`.
- **A companion page has its own source repo, its own export and its own vendored copy** at `cases/<slug>/<name>/data/`, with its own `SOURCE`. The rules of [ADR 0002](0002-case-export-data-contract.md) apply: the other repo exports, the site vendors and validates a copy, numbers in prose are referenced.
- **It is not listed as a case.** The home page lists cases; a companion page is linked from its case's card and from the case page.
- **The name is permanent**, like a slug, and is reserved under that case: no section anchor, finding id or asset folder of the case may use it.
- **The test for whether something is a companion page or belongs elsewhere:** would the page still make sense if the case page did not exist? If yes, it is not a companion and does not go on this site.

## Options considered

- **A section on `/pharmacy/`:** one page, no new URL. Rejected: two source repos would feed one page, a sync of either would rebuild the same file, and the page would be too long to scan.
- **A second "case" at `/pharmacy-agent/`:** no generator change to the URL scheme. Rejected: it is not a modelling case, it would sit on the home page as if it were one, and its URL would hide that it depends on Pharmacy.
- **A page in the agent repo, on GitHub Pages:** no change here at all. Rejected: the result is about the warehouse as much as the agent, visitors would leave the site to read it, and the design would have to be rebuilt there.
- **A separate site for AI projects:** leaves this site purely about modelling. Rejected for now: one page does not justify a site. If more agent projects appear that do not build on a case here, this is the option to revisit.

## Consequences

- The generator learns one more level of URL and one more kind of data file. The first implementation is specific to the agent page; it is generalised when a second companion page exists, not before.
- The site's scope widens slightly: "data modelling cases and work built directly on them". ADR 0001 stands; this ADR adds to it.
- Two repos can now change what is under `/pharmacy/`. Each has its own `SOURCE`, so every page still traces to one commit of one repo.
- A companion page can go stale when its case changes (a re-synced warehouse with different numbers). The page shows the warehouse commit its results were measured on, so a mismatch is visible.
