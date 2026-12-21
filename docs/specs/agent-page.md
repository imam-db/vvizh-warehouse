# Spec: the agent page, `/pharmacy/agent/`

Status: **Published** · Created: 2026-12-21 · Related ADRs: [0002](../adr/0002-case-export-data-contract.md), [0003](../adr/0003-static-site-from-python-generator.md), [0005](../adr/0005-companion-pages-under-a-case.md) · Site spec: [warehouse-site.md](warehouse-site.md)

## 1. Goal

A page that shows what happens when an LLM agent is pointed at the Pharmacy star schema and asked business questions: what it gets right, where it fails, and what the warehouse's documentation is worth to it. The agent lives in its own repo, [pharmacy-sql-agent](https://github.com/imam-db/pharmacy-sql-agent); this page presents its evaluation the way `/pharmacy/` presents the warehouse.

The page runs nothing. No model is called and no SQL is executed when it is built or opened: it replays recorded runs and shows measured results. A live demo is out of scope (§12).

Visitors and what they get:

| Visitor | Time | What they should take away |
| --- | --- | --- |
| A recruiter or prospective client, coming from vvizh.com or from `/pharmacy/` | ~2 minutes | An agent was built without a framework, it was measured honestly, and the headline result: documentation and a page of rules take it from 79% to 100% on hard held-out questions |
| A data or AI engineer | 10 minutes or more | How the evaluation was designed, the traps in the model that the agent must handle, every failure with its trace, the guardrails, and the limits of the numbers |

Why it belongs on this site: the result is about the warehouse as much as about the agent. The slowly changing dimensions, the semi-additive snapshot and the voided sales that `/pharmacy/` explains are exactly the things the agent must get right, and the dbt descriptions of that repo are one of the two things measured.

## 2. Scope

**In:**

- One page, `/pharmacy/agent/`, built by the existing generator from a vendored copy of `export/agent.json`.
- A JSON schema for that file and a sync command.
- A link to the page from `/pharmacy/` and from the Pharmacy card on the home page.
- A link preview image, the sitemap entry, tests.

**Out:**

- Any call to a model or a database, at build time or in the browser.
- Showing held-out questions. The export contains none (the agent repo tests this); the page must not add any.
- A general "companion page" feature for other cases. The generator change is kept small and specific; it is generalised when a second such page exists.

## 3. URL

| URL | Contents |
| --- | --- |
| `/pharmacy/agent/` | The agent page |
| `/pharmacy/agent/#<section>` | An anchor per section (§7) |
| `/pharmacy/agent/#run-<id>` | An anchor per recorded run, e.g. `#run-voided-sales` |

The page sits under the case it belongs to ([ADR 0005](../adr/0005-companion-pages-under-a-case.md)). `agent` is therefore not available as a finding anchor or asset folder name under `/pharmacy/`; nothing uses it today.

## 4. Data flow

```mermaid
flowchart LR
  subgraph agent["pharmacy-sql-agent repo"]
    R["evals/results/*.json\nexport/recorded_runs.yml\nexport/traces/*.jsonl"] --> E["scripts/export_site.py"]
    E --> X["export/agent.json"]
  end
  subgraph site["vvizh-warehouse repo"]
    S["scripts/sync_agent.py"] --> C["cases/pharmacy/agent/data/agent.json + SOURCE"]
    T["cases/pharmacy/agent/page.md"] --> B
    C --> B["scripts/build.py"]
    B --> O["site/pharmacy/agent/index.html"]
  end
  X --> S
```

1. The agent repo builds and commits `export/agent.json`. A test there fails when the committed file is stale.
2. `uv run python scripts/sync_agent.py pharmacy --from ../pharmacy-sql-agent` copies the file into `cases/pharmacy/agent/data/`, validates it first, refuses when `export/` in the agent repo has uncommitted changes, and writes `SOURCE` (repo URL, commit, sync date), like `sync_case.py`.
3. `uv run python scripts/build.py` renders the page. The build fails when the copy breaks the schema or a reference in `page.md` finds nothing.
4. Commit and push; Workers Builds deploys `site/`.

`sync_agent.py` is a second script and not a flag on `sync_case.py`, because the two validate different contracts. They share the git helpers.

Layout added to the site repo:

```
cases/pharmacy/agent/
  page.md            # page text with references, §6
  data/agent.json    # copy of export/agent.json (do not edit by hand)
  data/SOURCE
schemas/agent-v1.schema.json
scripts/sync_agent.py
src/warehouse_site/agent.py     # load, validate, references, run rendering
templates/agent.html, templates/partials/recorded_run.html, guard_example.html, variant_table.html
```

## 5. Data contract: `agent.json` version 1

Written by `scripts/export_site.py` in the agent repo. It is built from committed files only and is deterministic.

```json
{
  "schema_version": "1.0",
  "evaluated_on": "2026-12-21",
  "models": ["deepseek-v4.1-flash-1017"],
  "temperature": 0,
  "warehouse_commit": "e323dbe…",
  "max_tool_calls": 8,
  "question_sets": { "main": { "questions": 50, "dev": 31, "test": 19 }, "hard": { "questions": 28, "dev": 14, "test": 14 } },
  "variants": [
    { "name": "F", "description": "…", "documentation": false, "domain_notes": false, "describe_table": true }
  ],
  "results": [
    { "set": "hard", "split": "test", "variant": "F", "questions": 14, "runs": 3,
      "correct_per_run_as_scored": [9, 10, 11], "correct_per_run": [10, 11, 12],
      "answers": 42, "correct": 33, "accuracy": 0.7857,
      "by_category": { "join": { "total": 12, "correct": 10 }, "scd2": { "total": 9, "correct": 5 } },
      "business_term": { "total": 6, "correct": 3 },
      "failures": { "hard-scd2-05": 3 },
      "stop_reasons": { "answered": 37, "cannot_answer": 4, "step_cap": 1 },
      "mean_tool_calls": 6.93, "mean_tokens_per_question": 19776, "latency_p50_seconds": 18.1,
      "reports": ["20261221T104206Z-F-hard-test.json"] }
  ],
  "corrections": [ { "question_id": "hard-accumulating-03", "report": "…", "reason": "…" } ],
  "recorded_runs": [
    { "id": "voided-sales", "title": "…", "why": "…", "variant": "B", "outcome": "correct",
      "question": "…", "category": "single", "stop_reason": "answered",
      "steps": [
        { "tool": "describe_table", "table": "fct_sales_line", "summary": "26 columns", "description": "…" },
        { "tool": "run_sql", "sql": "…", "columns": ["year", "net_sales"], "rows": [[2025, 7919080365]], "row_count": 1 },
        { "tool": "run_sql", "sql": "…", "error": "Binder Error: …" }
      ],
      "answer": { "text": "…", "sql": "…", "assumptions": ["…"], "cannot_answer": false },
      "usage": { "input_tokens": 10757, "output_tokens": 526, "cached_tokens": 9600 }, "seconds": 6.5 }
  ],
  "guard_examples": [ { "label": "A write", "sql": "delete from …", "message": "Only SELECT is allowed; …" } ],
  "limits": ["One model, one provider, three runs per cell.", "…"]
}
```

Rules the site relies on:

- One `results` entry per (`set`, `split`, `variant`). `correct_per_run` counts answers after `corrections`; `correct_per_run_as_scored` is what the reports say. The page shows the corrected figures and says so (§7, section 5).
- `outcome` is `correct`, `wrong` or `no_answer`. `steps` never contains the final `answer` call; that is `answer`.
- `rows` holds at most five rows per step; `row_count` is the true count.
- `failures` may name held-out questions by id. Ids are shown; no held-out question text exists in the file.
- Result rows are synthetic warehouse data and may be published.

Compared with the case contract ([spec §5](warehouse-site.md#5-data-contract-version-1)):

- The version key is the same, `schema_version: "1.0"`. The export first carried `version: 1`; the agent repo renamed it before the first sync, so one rule covers every file the site reads.
- Keys are in insertion order, not sorted. Accepted as is: the order is fixed by the script, and the file is read by key.
- The file has no repo URL. The sync script takes it from the agent repo's `origin` remote and writes it to `SOURCE`; the page's buttons use `repo_url` from the front matter of `page.md`.

`schemas/agent-v1.schema.json` describes the file with `additionalProperties: false` at the top level and on result cells, so a renamed or missing key fails the sync, not the reader.

## 6. Page text and references

`cases/pharmacy/agent/page.md`, in English, with the same rule as the case page: **no number from the data is typed by hand**.

References available in the page (all fail the build when they find nothing or more than one thing):

| Reference | Returns | Example |
| --- | --- | --- |
| `result(variant, set="hard", split="test")` | one result cell | `{{ result("F").accuracy \| pct(0) }}` → `79%` |
| `result(...).accuracy_pct` | the accuracy as a percentage, computed from `correct` and `answers` | for the `pct` filter |
| `result(...).correct`, `.answers`, `.mean_tool_calls`, `.mean_tokens_per_question`, `.latency_p50_seconds`, `.failures` | fields of the cell | `{{ result("D").correct }} of {{ result("D").answers }}` |
| `questions(set=None, split=None)` | a count from `question_sets` | `{{ questions() }}` → `78` |
| `agent.*` | top-level fields | `{{ agent.max_tool_calls }}`, `{{ agent.models[0] }}` |
| `corrected()` | number of corrected answers | `{{ corrected() }}` → `13` |
| `variants()` | the table of what each variant gives the model | |
| `variant_table(set, split, caption)` | the comparison table (§7, section 5) | |
| `accuracy_chart(set, split, title)` | a bar chart, one bar per variant, the best highlighted | reuses `charts.bars` |
| `loop_diagram()` | the agent loop as an SVG | |
| `run(id, open=False)` | one recorded run, rendered (§7, section 7) | `{{ run("voided-sales", open=True) }}` |
| `guards()` | the refused statements with their messages | |
| `limits()` | the `limits` list | |

Existing filters (`int`, `pct`, `idr`, `date`) apply. A recorded run that is in the data but not called through `run()` fails the build, like an unused chart on the case page: the choice of what is shown stays in the agent repo.

Figures quoted from a recorded run in prose are not in the result cells. They are either read from the run's steps with a `step_value(run_id, step, col, row=1)` reference, or left out. Typing them is not allowed.

On the case page, `agent_result(variant, set, split)` is available when the case has an agent page, so `/pharmacy/` can quote the headline numbers by reference.

Variants are shown by a label derived from their flags ("Names and types only", "Documentation and notes"), with the letter from the data next to it. Text that comes from the data and may contain markdown (the model's answer, a table description) is rendered with raw HTML switched off.

## 7. The page

Order of sections (anchor in parentheses). Text is drafted from the agent repo's README and spec §7, which already say what was found and what was not.

1. **Opening** (`#top`): eyebrow "Companion to Pharmacy Warehouse", title, one paragraph, four stats, buttons to the agent repo and back to `/pharmacy/`. Stats: questions with gold SQL (`questions()`), held-out accuracy of the best and of the worst variant on the hard set, tool calls allowed per question.
2. **The question** (`#question`): what the agent is asked to do, and the three traps from the warehouse page it has to handle (voided sales, versioned dimensions, a stock snapshot that must not be summed across days), each linking to the matching part of `/pharmacy/`.
3. **How it works** (`#how`): the loop in five lines (question → tool call → guarded SQL → result or error back to the model → answer with SQL and assumptions), the three tools, and that there is no framework and no vendor SDK. A small static diagram drawn at build time, like the charts.
4. **Guardrails** (`#guardrails`): what the SQL guard enforces, then `guards()`: each refused statement with the message the model gets back.
5. **What was measured** (`#results`):
   - the five variants as a table: documentation yes/no, notes yes/no, where the schema is;
   - `accuracy_chart("hard", "test")` with the title as a finding sentence;
   - `variant_table("hard", "test")`: correct answers of 42, accuracy, tool calls, tokens, latency;
   - one paragraph on the first question set: every variant answered all of its held-out questions, which is why the hard set exists;
   - one sentence on the correction: how many answers a mis-scored question changed, and that the reports in the repo are left as scored.
6. **Where it fails** (`#failures`): four short blocks, each ending in a link to the recorded run that shows it: "last month", answering what cannot be answered, running out of steps without documentation, the shape of the answer.
7. **Recorded runs** (`#runs`, then `#run-<id>`): one block per run with its title, outcome badge (correct / wrong / no answer), the variant, the question, and `why`. Inside a `<details>`: each step in order (tool, SQL in a code block, then the first rows as a table with "showing 5 of N rows", or the error), the answer text, the final SQL, the assumptions as a list, and a line of usage (tool calls, tokens, seconds).
8. **Limits** (`#limits`): `limits()`, as a list, unedited.
9. **Run it yourself** (`#run-it`): the commands from the agent repo's README.
10. **Footer**: source commit and sync date of `agent.json`, the warehouse commit the evaluation ran on, link to vvizh.com.

On `/pharmacy/`, a short paragraph and link are added after "How it is tested": the warehouse is also used by an agent, with the two headline numbers by reference. On the home page, the Pharmacy card gets a second link, "Agent evaluation".

## 8. Design

The tokens and rules of [the site spec §8](warehouse-site.md#8-design) apply. Specific to this page:

- **Outcome badges** use text and shape, not colour alone: "Correct", "Wrong", "No answer". The accent colour marks only "Correct"; "Wrong" and "No answer" are outlined.
- **SQL and results** are in DM Mono. Long SQL wraps; result tables scroll horizontally inside their block.
- **Recorded runs are closed by default.** Nine open runs would bury the rest of the page. The first run is open.
- **No JavaScript** for anything on the page as specified here; `<details>` does the folding. The live demo form, added later, is the one exception ([ADR 0006](../adr/0006-a-script-and-a-service-call-on-the-agent-page.md)).
- **The accuracy chart** starts its axis at zero. The variants are ordered as in the data (F, A, G, B, D), which is also the order of the result.
- Width, contrast and 360 px behaviour as on the case page.

## 9. Testing

- **Contract:** the vendored `agent.json` passes `agent-v1.schema.json`. A file with a missing key, an unknown top-level key, or an `outcome` outside the three values is rejected with a message that names the key.
- **References:** `result()` with an unknown variant, set or split fails; `run()` with an unknown id fails; a recorded run never called fails; a result cell whose `correct` is not the sum of `correct_per_run` fails the load.
- **Rendering:** a run with an error step, a run with no answer, a step with more rows than shown, and SQL containing `<`, `&` and quotes are rendered and escaped. Tested with a small sample file in `tests/`, not with the real export.
- **No typed numbers:** a test scans `cases/pharmacy/agent/page.md` for digits outside Jinja blocks, code spans and links, and fails on any that are not in a short explicit allow-list. Small counts are written as words ("five variants").
- **Build:** two builds give an identical `site/`; all internal links and anchors resolve, including `#run-<id>` and the links to `/pharmacy/#…`.
- **CI:** unchanged (`ruff`, `pytest`, build, `git diff --exit-code site/`).

## 10. Work steps

| Step | Scope | Repo |
| --- | --- | --- |
| 1 | Rename `version` to `schema_version: "1.0"` in the export, if the proposal in §5 is accepted; rebuild and commit `export/agent.json` | pharmacy-sql-agent |
| 2 | Schema, loader with references, `sync_agent.py`, first sync, tests with a sample file | vvizh-warehouse |
| 3 | Templates and partials, the accuracy chart, the loop diagram, `page.md` with all text by reference; link from `/pharmacy/` and the home card | vvizh-warehouse |
| 4 | Link preview image, sitemap, a look at 360 px and desktop, owner's review of the text | vvizh-warehouse |
| 5 | Merge to `main` (this deploys), check the live page | vvizh-warehouse |
| 6 | Portfolio card on vvizh.com linking to `/pharmacy/agent/` | vvizh |

Work happens on a branch: a push to `main` deploys.

## 11. Done criteria

- [ ] `warehouse.vvizh.com/pharmacy/agent/` is live.
- [x] Every number on the page comes from `cases/pharmacy/agent/data/agent.json`, and the build fails when a reference is broken.
- [x] All recorded runs in the export are shown, each with its steps, answer, SQL and assumptions.
- [x] No held-out question text appears on the page.
- [x] The page is readable without JavaScript and looks right at 360 px and on desktop (checked locally).
- [ ] `/pharmacy/` and the home page link to it; the sitemap lists it.
- [ ] CI is green and `site/` matches its sources.

## 12. Out of scope and open questions

Out of scope: a live demo (it needs a key on a server, costs money per visitor and can be abused); letting visitors type questions; showing every answer of the evaluation (1,056 in the counted runs), which stay in the agent repo.

Open:

- ~~The version key~~ (§5): renamed to `schema_version` in the agent repo.
- ~~The page text~~: reviewed by the owner on 2026-12-21, with two wordings corrected before publishing.
- **A second model.** If variant C (a smaller model) is run later, the page needs a second chart or a model switch in the table. Not designed here; the contract already carries `models` as a list.
- ~~The loop diagram~~: drawn by the generator at build time (`agent.loop_diagram()`).
- **The fourth failure** (§7, section 6), the shape of the answer, has no recorded run to link to: the export has none that shows it.
