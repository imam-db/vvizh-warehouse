# Docs map

| Document | Contents |
| --- | --- |
| [../CHANGELOG.md](../CHANGELOG.md) | **What** changed, per change or PR; newest first |
| [adr/](adr/README.md) | **Why** big decisions were made |
| [specs/warehouse-site.md](specs/warehouse-site.md) | Technical details of the site, written before implementation |
| [specs/agent-page.md](specs/agent-page.md) | The agent page `/pharmacy/agent/`: contract, references, sections, tests |
| [specs/retrieval-page.md](specs/retrieval-page.md) | The retrieval page `/pharmacy/retrieval/` (draft): contract, references, sections, tests |
| [roadmap.md](roadmap.md) | Plan per phase and its status |

## Workflow

1. Medium or larger features: write or update the spec in `docs/specs/` first.
2. Decisions that are hard to undo later: write a new ADR (do not edit an accepted ADR).
3. Work on a branch, update `CHANGELOG.md` in the same commit, update the status in `roadmap.md`.
