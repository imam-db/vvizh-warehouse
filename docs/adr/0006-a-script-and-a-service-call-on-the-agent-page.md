# 0006. The agent page may run a script that calls the agent's service

- Status: Accepted
- Date: 2026-12-21

## Context

Every page of this site is static HTML and CSS, built from committed data ([ADR 0003](0003-static-site-from-python-generator.md)). There is no JavaScript anywhere; the agent page folds its recorded runs with `<details>`.

The agent project now has a live demo: a visitor types a question and watches the agent answer it ([pharmacy-sql-agent, live demo spec](https://github.com/imam-db/pharmacy-sql-agent/blob/main/docs/specs/live-demo.md)). That cannot be done from committed data. It needs a form, a request to a service outside this site, and a script to show the answer as it arrives.

## Decision

- **One page, `/pharmacy/agent/`, may load one first-party script, `static/agent-demo.js`.** It is written by hand, has no dependencies and no build step, and is committed like the CSS.
- **The script talks to one outside service: the agent's front door**, whose address is in the page's front matter (`[demo]`). The site itself stays static; nothing here runs on a server.
- **The form exists only when the front matter has a `[demo]` table.** Without it the page is exactly what it was, script tag included. The page can therefore be published before the service is, and the demo can be removed by deleting four lines.
- **Everything the service returns is put on the page as text.** The script never builds HTML from a response; a test fails if it starts to.
- **The bot check (Cloudflare Turnstile) is loaded when the visitor focuses the field**, not with the page. It is the only third-party script, and a visitor who only reads never loads it.
- **The page works without JavaScript** as before: the recorded runs, the numbers and the text do not depend on the script. A `<noscript>` line says what is missing.
- **Example questions come from the recorded runs** already on the page, by id. They are development questions; held-out question text still never appears here.
- **Values on the page still come from data.** The form's limits and messages come from the front matter or from the service, not from typed numbers in the text.

## Options considered

- **A link to a demo hosted elsewhere.** No script here. Rejected: the evaluation and the demo belong next to each other; the page's point is "this is how often answers like the one you just got are right".
- **A framework or a bundler** for the script. Rejected: about two hundred lines do not need one, and the site has no Node toolchain.
- **Rendering the model's answer as markdown in the browser**, as the recorded runs are at build time. Rejected: it needs a markdown library or hand-written HTML building, and both widen what a hostile answer could do. The answer is shown as plain text with its line breaks.
- **An inline script.** Rejected: an external file can be allowed by a content security policy later without `unsafe-inline`.

## Consequences

- The site is no longer free of JavaScript, on one page. Other pages stay as they are; a second script needs its own reason.
- The page now depends on a service that can be down, closed or out of budget. Each of those is a sentence on the page, not a broken page.
- There is no content security policy yet. One that allows only this script, Turnstile and the front door would be a real improvement and is not done here.
- The script is tested in a browser by hand against `scripts/demo_stub.py`, a stand-in for the front door. The generator's part (settings, rendering, escaping) has unit tests; the script itself has none.
