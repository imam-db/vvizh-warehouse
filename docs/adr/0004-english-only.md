# 0004. Code, docs and commit messages in English

- Status: Accepted
- Date: 2026-12-19

## Context

The repo is part of a public portfolio read by recruiters and engineers who may not read Indonesian. The site content was already in English ([ADR 0003](0003-static-site-from-python-generator.md)), but code comments, error messages, docs, ADRs, the spec and the changelog were in Indonesian.

## Decision

All code comments, error messages, docs, ADRs, specs, the changelog and commit messages are in English. This supersedes the part of ADR 0003 that said repo docs are in Indonesian.

The existing docs and ADRs were translated without changing their decisions, and the ADR files were renamed to English slugs. Data names that come from the case repos (for example `kerugian_juta` or `02_kerugian_kedaluwarsa.sql`) are kept as they are, because they must match the exported data.

## Options considered

- Indonesian for repo docs, English for the site: narrows the audience of a portfolio repo, and the code a reader opens first would be in a language they may not read.
- Both languages: doubles the upkeep and the two versions drift apart.

## Consequences

- New docs follow this decision, including ADRs and the changelog.
- Mixed-language cases remain only where names come from the data (column names, SQL file names, category names).
