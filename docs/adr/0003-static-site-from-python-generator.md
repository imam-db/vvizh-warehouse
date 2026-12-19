# 0003. Static site from a Python generator, output committed, hosted on Cloudflare Workers

- Status: Accepted; language of repo docs superseded by [0004](0004-english-only.md)
- Date: 2026-12-18

## Context

The site presents several case pages with the same template ([ADR 0001](0001-one-site-many-cases.md)), from JSON data copied from the case repos ([ADR 0002](0002-case-export-data-contract.md)). The content is almost entirely static: text, tables and charts that only change when a case's data is updated.

The other vvizh sites are hosted as Cloudflare Workers static assets, deployed by Workers Builds from GitHub ([vvizh ADR 0006](https://github.com/imam-db/vvizh/blob/main/docs/adr/0006-konfigurasi-deploy-workers-di-repo.md)). The `listening.vvizh.com` site uses plain HTML, CSS and JavaScript with no build ([spotify-elt ADR 0006](https://github.com/imam-db/spotify-elt/blob/main/docs/adr/0006-static-dashboard-on-cloudflare.md)). The owner mainly works in Python and SQL.

## Decision

- **A Python generator.** `scripts/build.py` (Python 3.12 with uv, Jinja2) reads `cases/<slug>/` and writes static HTML to `site/`. Charts are drawn as **inline SVG at build time**, so pages need no JavaScript to show their content. JavaScript may only be used for extra interaction, such as tooltips.
- **The build output is committed.** `site/` goes into git, like the dashboard JSON in the Spotify repo. Cloudflare deploys `site/` as it is, with no build step. CI runs the generator and fails if the result differs from the committed `site/`, so `site/` never falls behind its sources.
- **Hosting.** Cloudflare Workers static assets (`wrangler.jsonc`, `assets.directory: ./site`), deployed by Workers Builds from `imam-db/vvizh-warehouse`, with the custom domain `warehouse.vvizh.com`. The watch paths are `site/**` and `wrangler.jsonc`, so doc-only changes do not trigger a deploy.
- **Design follows vvizh.com.** The site uses the vvizh design tokens: background `#060D0A`, accent `#39FF8F`, text `#E8E8E8` and `#8A8A8A`, and the fonts DM Serif Display, DM Sans and DM Mono. A visitor coming from the portfolio card feels at home.
- **Language.** Site content is in English, like vvizh.com and its readers, with English number formatting. Repo docs (ADRs, spec, CHANGELOG) are in Indonesian, following the owner's documentation rules.

## Options considered

- **Hand-written HTML with no build (like listening.vvizh.com):** simplest for one page, but the same template for many cases would be copy-pasted, and charts would have to be drawn by JavaScript in the browser.
- **The generator run by Workers Builds (output not committed):** `site/` would not need to be in git, but the Cloudflare build would have to install uv and the Python dependencies. Failures would only show up at deploy time, and the output could not be reviewed in the PR diff.
- **A static site framework (Astro, Evidence.dev, Observable Framework):** strong for data pages, but adds a Node toolchain to an otherwise Python repo, for a need that Jinja2 and SVG can meet.
- **React like vvizh.com:** matches the portfolio's technology, but needs a JavaScript bundle for static content.
- **Deploy from GitHub Actions with `wrangler deploy`:** needs a Cloudflare token as a GitHub secret. Workers Builds pulls straight from the repo, like the other vvizh sites.

## Consequences

- Pages are fast and still readable without JavaScript, and charts are indexed by search engines as SVG text.
- Every template or data change produces a `site/` diff that is reviewed in the PR. The diff can be large, but it always shows what will be displayed.
- Contributors must run `scripts/build.py` before committing. CI rejects a commit that forgot to.
- Connecting the repo in the Cloudflare dashboard and attaching the custom domain are one-time manual steps for the owner.
- Charts are limited to the kinds the generator draws itself (bar, line, heatmap, table). A new chart type means new generator code and its tests.
