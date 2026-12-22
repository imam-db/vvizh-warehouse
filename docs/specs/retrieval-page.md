# Spec: the retrieval page, `/pharmacy/retrieval/`

Status: **Draft; the owner accepted the proposals of §12 on 2026-12-22. Steps 1 to 5 are done, the text review included. Built on a branch, not merged** · Created: 2026-12-22 · Related ADRs: [0002](../adr/0002-case-export-data-contract.md), [0003](../adr/0003-static-site-from-python-generator.md), [0005](../adr/0005-companion-pages-under-a-case.md) · Site spec: [warehouse-site.md](warehouse-site.md) · Sibling page: [agent-page.md](agent-page.md)

## 1. Goal

A page that shows what happens when the Pharmacy warehouse's own documents (its ADRs, spec, dbt descriptions and SQL) are made searchable and a model has to answer from them: how often the right passage is found, how often the answer is right, what goes wrong, and whether search helps the SQL agent of `/pharmacy/agent/`. The work lives in its own repo, [pharmacy-docs-retrieval](https://github.com/imam-db/pharmacy-docs-retrieval); this page presents its evaluation.

The page runs nothing. No model is called, nothing is searched and no SQL is executed when it is built or opened. A live search box is out of scope (§12).

Visitors and what they get:

| Visitor | Time | What they should take away |
| --- | --- | --- |
| A recruiter or prospective client, coming from vvizh.com, `/pharmacy/` or `/pharmacy/agent/` | ~2 minutes | Search and answering were built without a framework and measured on questions held back until the end. The honest headline: every wrong answer was a search miss, and on a corpus this small sending everything beat searching |
| A data or AI engineer | 10 minutes or more | How the corpus is cut and indexed, the three search methods, how retrieval and answers are scored separately, the held-out discipline, every kind of failure, the experiment with the SQL agent, the MCP server, and the limits of the numbers |

Why it belongs on this site: the documents searched are the warehouse's, the questions are about the decisions `/pharmacy/` explains, and one experiment feeds the agent of `/pharmacy/agent/`. By the test of ADR 0005 the page makes no sense without the case page.

The page reports two results that went against expectation: hybrid search did not answer better than either method alone on held-out questions, and giving the agent a search tool made it worse. Both are shown as plainly as the results that went well.

## 2. Scope

**In:**

- One page, `/pharmacy/retrieval/`, built by the existing generator from a vendored copy of `export/retrieval.json`.
- The export script in pharmacy-docs-retrieval, a JSON schema for the file here, and a sync command.
- Links to the page from `/pharmacy/`, from `/pharmacy/agent/` and from the Pharmacy card on the home page.
- A link preview image, the sitemap entry, tests.
- The smallest generalisation of the generator that lets two companion pages exist (§4.1). ADR 0005 postponed this until a second page; this is the second page.

**Out:**

- Any call to a model, a search index or a database, at build time or in the browser.
- Showing held-out questions. The export contains none (the retrieval repo tests this); the page must not add any. Held-out questions appear by id and category only.
- A general plug-in system for companion pages. Two pages share what they evidently share; nothing is built for a third.

## 3. URL

| URL | Contents |
| --- | --- |
| `/pharmacy/retrieval/` | The retrieval page |
| `/pharmacy/retrieval/#<section>` | An anchor per section (§7) |
| `/pharmacy/retrieval/#example-<id>` | An anchor per recorded example, e.g. `#example-dev-03` |

The name is `retrieval`, not `docs`: the roadmap reserves `/<slug>/docs/` for dbt docs. Under ADR 0005 the name is permanent and reserved under the case.

## 4. Data flow

```mermaid
flowchart LR
  subgraph repo["pharmacy-docs-retrieval repo"]
    R["runs/*.json (local, git-ignored)\nexport/sources.yml, notes.yml\nretrieval_results.yml, mcp_session.json"] --> E["python -m doceval.export_site"]
    E --> X["export/retrieval.json"]
  end
  subgraph site["vvizh-warehouse repo"]
    S["scripts/sync_companion.py"] --> C["cases/pharmacy/retrieval/data/retrieval.json + SOURCE"]
    T["cases/pharmacy/retrieval/page.md"] --> B
    C --> B["scripts/build.py"]
    B --> O["site/pharmacy/retrieval/index.html"]
  end
  X --> S
```

1. The retrieval repo builds and commits `export/retrieval.json`.
2. The sync command copies it into `cases/pharmacy/retrieval/data/`, validates it first, refuses when `export/` there has uncommitted changes, and writes `SOURCE`.
3. `uv run python scripts/build.py` renders the page; it fails on a schema break or a reference that finds nothing.
4. Commit and push; Workers Builds deploys `site/`.

**One difference from the agent page, and its consequence.** In the agent repo the evaluation reports are committed, so the export can be rebuilt anywhere and a test fails when it is stale. In the retrieval repo `runs/` is git-ignored, and it must stay so: the record of a held-out run holds the questions it asked. The export is therefore built once, on the machine that holds the runs, from the files named in `export/sources.yml` (file name and SHA-256 of each counted run). The committed `export/retrieval.json` is then the published record. A test in that repo checks its schema, its internal sums and that it quotes no held-out question; it cannot check that it is fresh. The page's footer names the export's commit, and the limits section says the raw runs are not public.

### 4.1 Generator changes

Kept small:

- `scripts/sync_agent.py` becomes `scripts/sync_companion.py <slug> <name> --from ../<repo>`, with the file name and schema looked up by `name` (`agent` → `agent.json`, `retrieval` → `retrieval.json`). `sync_agent.py` stays as a two-line wrapper so the documented command keeps working.
- `render.py` renders a list of companion pages per case, not the one agent page. Each has its own loader module, template and references; they share the page shell, the footer with `SOURCE`, the "no typed numbers" test and the link checks.
- New: `schemas/retrieval-v1.schema.json`, `src/warehouse_site/retrieval.py`, `templates/retrieval.html`, partials for a recorded example and the tool list.

## 5. Data contract: `retrieval.json` version 1

Written by `python -m doceval.export_site` in the retrieval repo ([its ADR 0006](https://github.com/imam-db/pharmacy-docs-retrieval/blob/main/docs/adr/0006-the-site-export-is-built-from-local-runs-and-committed.md)). Deterministic for the same runs: no timestamps of its own, lists in a fixed order. **Step 1 is done**: the file exists at `pharmacy-docs-retrieval@078d0ae`, and where the sketch below differs from it, the file is right. Known differences: `corpus` carries `repo`, `characters` and `by_kind` by file kind (`dbt`, `markdown`, `sql`, `yaml`) and no token count (the page takes the corpus size in tokens from the R4 cell); a miss cause has `wrong_calls`; an example has `declined` and `truncated` per excerpt; the agent experiment has `search`, `warehouse_commit` and `stop_reasons`; an MCP session step has `refused`.

```json
{
  "schema_version": "1.0",
  "evaluated_on": "2026-12-22",
  "model": "deepseek-v4.1-flash-1017",
  "embedding_model": "BAAI/bge-small-en-v1.5",
  "warehouse_commit": "c2ac17dc…",
  "evaluated_at_commit": "1640ee6…",
  "corpus": { "files": 86, "chunks": 266, "tokens": 64000,
    "by_kind": [ { "kind": "adr", "files": 9, "chunks": 41 } ] },
  "k": 5,
  "question_set": { "questions": 42,
    "dev": { "answerable": 17, "unanswerable": 4 }, "test": { "answerable": 18, "unanswerable": 3 },
    "categories": ["lookup", "why", "how", "paraphrase", "two_sources", "not_in_documents"] },
  "methods": [ { "name": "R3", "label": "Hybrid", "description": "…" } ],
  "variants": [ { "name": "R3", "label": "Five excerpts by both, merged", "retrieval": "hybrid", "description": "…" } ],
  "retrieval": [
    { "split": "test", "method": "R3", "query_prefix": true, "used_for_answers": true, "questions": 18,
      "recall_at_1": 0.6667, "recall_at_3": 0.8889, "recall_at_5": 0.8889, "mrr_at_10": 0.78,
      "all_sources_at_5": { "questions": 4, "found": 3 },
      "ranks": { "test-01": 8, "test-14": null } }
  ],
  "answers": [
    { "split": "test", "variant": "R3", "runs": 3, "answerable": 18, "unanswerable": 3,
      "correct_per_run": [15, 15, 15], "correct": 45, "answers": 54, "accuracy": 0.8333,
      "cites_gold": 48, "wrongly_declined": 5, "declined_no_answer": 9, "no_answer_calls": 9,
      "invented_ids": 0, "failed_calls": 0,
      "by_category": { "paraphrase": { "total": 9, "correct": 6 } },
      "misses": { "test-01": 3, "test-14": 3, "test-18": 3 },
      "mean_input_tokens": 1511, "mean_output_tokens": 73, "mean_seconds": 1.8, "tokens": 99819 }
  ],
  "miss_causes": [
    { "split": "test", "variant": "R3", "question_id": "test-14", "category": "paraphrase",
      "cause": "not_retrieved", "note": "No method returns the passage in its first ten." }
  ],
  "agent_experiment": {
    "set": "hard", "split": "dev", "questions": 14, "runs": 3, "max_tool_calls": 8,
    "variants": [
      { "name": "H", "label": "Names and types, plus search", "measured_here": true, "evaluated_on": "2026-12-22",
        "correct_per_run": [9, 12, 11], "correct": 32, "answers": 42,
        "mean_tool_calls": 6.8, "mean_searches": 2.9, "mean_tokens_per_question": 31244 },
      { "name": "F", "label": "Names and types only", "measured_here": false, "evaluated_on": "2026-12-21",
        "correct": 36, "answers": 42, "mean_tool_calls": 6.1, "mean_tokens_per_question": 17300 }
    ],
    "failure_causes": [ { "cause": "searches_used_the_tool_calls", "answers": 3, "note": "…" } ]
  },
  "examples": [
    { "id": "dev-03", "title": "…", "why": "…", "variant": "R3", "outcome": "correct",
      "question": "…", "category": "why",
      "excerpts": [ { "rank": 1, "id": "docs/adr/0002-…md#decision", "gold": true, "lines": "12-31", "text": "…" } ],
      "answer": "…", "cited": ["docs/adr/0002-…md#decision"] }
  ],
  "mcp": { "server": "pharmacy-docs", "version": "0.1.0", "transport": "stdio",
    "tools": [ { "name": "search_docs", "read_only": true, "description": "…", "limits": "k 1 to 10, query up to 500 characters" } ],
    "session": [ { "tool": "search_docs", "arguments": { "query": "…", "k": 3 }, "result_summary": "…" } ] },
  "limits": ["18 held-out questions with an answer; one question is 5.6 points.", "…"]
}
```

Rules the site relies on:

- One `retrieval` entry per (`split`, `method`, `query_prefix`); one `answers` entry per (`split`, `variant`). Exactly one retrieval entry per split has `used_for_answers: true` for each of R1 to R3.
- `correct` is the sum of `correct_per_run`; `accuracy` is `correct / answers`. The loader checks both.
- **`examples` are development questions only.** `question`, `answer` and excerpt `text` exist only there. Every other place names a question by id. The schema enforces the first half: an example whose `id` does not start with `dev-` is rejected. The export's own test enforces the second.
- `outcome` is `correct`, `declined` or `wrong`. An excerpt's `text` is cut to 600 characters by the export, with `truncated: true` when cut.
- `miss_causes` is written by hand in `export/notes.yml` after reading the answers; `cause` is one of `not_retrieved`, `ranked_below_k`, `one_of_two_sources`, `scoring_rule`, `answered_instead_of_declining`. It covers every miss of R1 to R3 on the held-out split; the export fails when a miss has no cause.
- `agent_experiment.variants` with `measured_here: false` are copied from the agent repo's saved results and carry their own date. The page must show that they were measured a day earlier (§7, section 7).
- Excerpts are text from the public warehouse repo and may be published.

`schemas/retrieval-v1.schema.json` uses `additionalProperties: false` at the top level and on the `retrieval`, `answers` and `examples` entries.

## 6. Page text and references

`cases/pharmacy/retrieval/page.md`, in English, with the site's rule: **no number from the data is typed by hand**.

| Reference | Returns | Example |
| --- | --- | --- |
| `answers(variant, split="test")` | one answer cell | `{{ answers("R3").correct }} of {{ answers("R3").answers }}` |
| `answers(...).accuracy_pct`, `.mean_input_tokens`, `.misses`, `.wrongly_declined` | fields of the cell | |
| `retrieval(method, split="test")` | the retrieval cell used for answers | `{{ retrieval("R3").recall_at_5 \| dec(2) }}` |
| `input_ratio(a, b, split="test")` | input tokens of `a` over `b`, rounded | "{{ input_ratio("R4", "R3") }} times the input" |
| `corpus.*`, `questions(split=None, answerable=None)`, `ret.*` | counts and top-level fields | `{{ corpus.chunks }}` |
| `h(variant)` | one cell of the agent experiment | `{{ h("H").correct }} of {{ h("H").answers }}` |
| `answers_chart(split, title)` | bars, one per variant, correct answers | reuses `charts.bars` |
| `split_chart(title)` | dev against held-out for R1 to R4, paired bars | new, small |
| `retrieval_table(split)`, `answers_table(split)`, `h_table()` | the tables of §7 | |
| `miss_table(variant)` | held-out misses by id, category and cause | |
| `example(id, open=False)` | one recorded example, rendered | |
| `tools()`, `session()` | the MCP tools and the recorded session | |
| `limits()` | the `limits` list | |

All fail the build when they find nothing or more than one thing. An example in the data that is never called fails the build. A new `dec(n)` filter formats ratios; existing filters apply. Text from the data that may contain markdown (answers, excerpts) is rendered with raw HTML switched off.

On `/pharmacy/` and `/pharmacy/agent/`, `retrieval_result(variant, split)` and `h_result(variant)` are available when the case has a retrieval page, so the linking paragraphs quote numbers by reference.

## 7. The page

Order of sections (anchor in parentheses). Text is drafted from the retrieval repo's README and spec §7 and §8.

1. **Opening** (`#top`): eyebrow "Companion to Pharmacy Warehouse", title, one paragraph, four stats, buttons to the repo, to `/pharmacy/` and to `/pharmacy/agent/`. Stats: chunks in the corpus, hand-written questions, held-out accuracy with hybrid search, held-out accuracy with the whole corpus.
2. **The question** (`#question`): three questions the page answers. Can the right passage be found? Does the model answer from it and admit when it cannot? Does search help the SQL agent?
3. **The corpus and the three searches** (`#how`): what is indexed and what is deliberately not (evaluation files, anything outside the pinned commit); chunks by kind as a small table; BM25, embeddings from a small local model, and the two merged by rank; that there is no framework and no vector database service. One static diagram drawn at build time: documents → chunks → two indexes → merged ranking → five excerpts → answer with citations.
4. **How it was measured** (`#method`): 42 questions with gold passages and required facts; six categories; half held out and run once, recorded in a ledger; retrieval scored apart from answers; no model as judge; three runs per variant. Short, with a link to the repo's ADR on the held-out split.
5. **Results** (`#results`):
   - `answers_chart("test")` with the title as a finding sentence;
   - `answers_table("test")`: correct of all answers, cites a gold passage, wrongly declined, declined when there is no answer, input tokens;
   - `retrieval_table("test")`: recall at 1, 3 and 5, MRR, all sources found;
   - `split_chart()`: development against held-out, with one sentence on why the development numbers were too good;
   - three short findings, each one sentence and one number by reference: every miss is a retrieval miss; merging ranks better and does not answer better; everything in the prompt beats retrieval at many times the input.
6. **Where it fails** (`#failures`): `miss_table("R3")`, then one short block per cause present in the data: the passage ranked below the five that are sent, the paraphrase no method finds, two sources needed and one found, and the two calls on questions without an answer (one real miss, one the scoring rule). Held-out questions by id and category only. Where a development example shows the same kind of failure, the block links to it.
7. **Does search help the SQL agent?** (`#agent`): what variant H is, `h_table()` with D, F and H, the sentence that D and F were measured a day earlier in the agent's own evaluation, and the causes of H's wrong answers from `failure_causes`. Links to `/pharmacy/agent/#results`. States that these are development questions.
8. **Recorded examples** (`#examples`, then `#example-<id>`): one block per example with title, outcome badge, the variant, the question and `why`. Inside a `<details>`: the five excerpts in rank order (id, lines, a mark on gold passages, the text), then the answer and the ids it cited. Four to six examples chosen in the retrieval repo: a plain hit, a "why" answered from an ADR, a paraphrase BM25 misses and embeddings find, a two-source answer, a correct refusal, and a miss.
9. **The MCP server** (`#mcp`): what it offers and to whom, `tools()`, `session()` (a recorded session from an MCP client, as a list of calls and one-line results), and the config snippet from the repo. States that it runs locally over stdio and is not hosted.
10. **Limits** (`#limits`): `limits()`, unedited.
11. **Run it yourself** (`#run-it`): the commands from the repo's README.
12. **Footer**: source commit and sync date of `retrieval.json`, the warehouse commit indexed, link to vvizh.com.

Links added elsewhere, each one short paragraph with numbers by reference: on `/pharmacy/` after the paragraph about the agent; on `/pharmacy/agent/` in "What was measured", pointing to `#agent` here; on the home page a third link on the Pharmacy card, "Document search".

## 8. Design

The tokens and rules of [the site spec §8](warehouse-site.md#8-design) and of the agent page apply. Specific to this page:

- **Outcome badges** as on the agent page: "Correct" in the accent colour; "Declined" and "Wrong" outlined. Text and shape, not colour alone.
- **Excerpts** are set in DM Mono inside a bordered block with their id as a caption. A gold passage is marked with the word "gold" next to the id, not by colour alone. Long lines wrap.
- **Examples are closed by default**; the first is open.
- **Charts start at zero.** The paired chart puts development and held-out side by side per variant with a text legend; the held-out bar carries the accent.
- **No JavaScript** on the page.
- Width, contrast and 360 px behaviour as on the case page. Tables wider than the column scroll inside their block.

## 9. Testing

- **Contract:** the vendored file passes `retrieval-v1.schema.json`. A missing key, an unknown top-level key, an `outcome` or `cause` outside its values, and an example whose id is not a development id are rejected with a message naming the key.
- **Load checks:** `correct` equals the sum of `correct_per_run`; `accuracy` equals `correct / answers`; every key of `misses` on the held-out split has a `miss_causes` entry; one retrieval cell per split and method is marked as used for answers.
- **References:** an unknown variant, method, split or example id fails; an example never called fails.
- **Rendering:** an example that declined, an excerpt with `<`, `&` and backticks, a truncated excerpt and a miss with rank `null` are rendered and escaped. Tested with a small sample file in `tests/`, not the real export.
- **No held-out text:** a test checks that the built page contains no `question` text other than those of `examples`, and that every example id is a development id.
- **No typed numbers:** the existing scan, extended to `cases/pharmacy/retrieval/page.md` with its own short allow-list.
- **Generalisation:** the agent page's built HTML is byte-identical before and after the generator change, apart from the one added link paragraph.
- **Build:** two builds give an identical `site/`; internal links and anchors resolve, including `#example-<id>` and the links between the three Pharmacy pages.
- **CI:** unchanged.

In the retrieval repo: the export passes a copy of the schema's key checks, quotes no held-out question (the existing test already scans `export/`), and its sums hold.

### As built

- The renderer has a second, separate page type next to the agent page (`RetrievalPage`, `render_retrieval_body`), not a general list of page kinds; `cross_references()` is the one shared piece, and gives each page of a case what it may quote from the others (`agent_result`, `retrieval_result`, `h_result`).
- References differ slightly from §6: there is no `dec` filter (`num(2)` does it), `tools()` and `session()` are separate, and `corpus_table()`, `h_causes()`, `misses()` and `declined_without_answer()` were added.
- The retrieval table shows the ranking the answer runs used for each search, one row per search.
- Examples carry one of four badges: "Correct", "Correct refusal", "Declined, scored wrong", "Wrong".
- `expect(value, expected)` in the page text fails the build when the data stops saying what a worded sentence assumes ("never cited", "one by the scoring rule").
- Not tested as §9 says: byte-identity of the agent page is checked by hand with `git diff` on `site/`, not by a test.

## 10. Work steps

| Step | Scope | Repo |
| --- | --- | --- |
| 1 | **Done.** `python -m doceval.export_site`, `export/sources.yml`, `export/notes.yml` (examples, miss causes, limits), `export/retrieval_results.yml`, a recorded MCP session, tests; `export/retrieval.json` built and committed | pharmacy-docs-retrieval |
| 2 | Generalise sync and rendering for two companion pages; agent page unchanged | vvizh-warehouse |
| 3 | Schema, loader with references, first sync, tests with a sample file | vvizh-warehouse |
| 4 | Template and partials, the two charts, the diagram, `page.md` with all text by reference; links from `/pharmacy/`, `/pharmacy/agent/` and the home card | vvizh-warehouse |
| 5 | Link preview image, sitemap, a look at 360 px and desktop, owner's review of the text | vvizh-warehouse |
| 6 | Merge to `main` (this deploys), check the live page | vvizh-warehouse |
| 7 | Portfolio card on vvizh.com | vvizh |

Work happens on a branch: a push to `main` deploys. Step 1 calls no model: it reads runs already on disk. Steps 6 and 7 need the owner's go-ahead.

## 11. Done criteria

- [ ] `warehouse.vvizh.com/pharmacy/retrieval/` is live.
- [x] Every number on the page comes from `cases/pharmacy/retrieval/data/retrieval.json`, and the build fails when a reference is broken.
- [x] No held-out question text appears in the export, the vendored copy or the page.
- [x] Every held-out miss of the retrieval variants is in the data with its cause; the page lists those of hybrid search and describes the rest.
- [x] The two results that went against expectation are in the opening or the results section, not only in the limits.
- [x] The agent page renders as before, plus one paragraph that links here.
- [x] The page is readable without JavaScript and looks right at 360 px and on desktop (checked locally).
- [ ] `/pharmacy/`, `/pharmacy/agent/` and the home page link to it; the sitemap lists it.
- [ ] CI is green and `site/` matches its sources.

## 12. Out of scope and open questions

Out of scope: a live search box or a hosted MCP server (a service to run, protect and pay for; the agent page's demo already shows a live model on this warehouse); showing every answer of the evaluation; publishing the raw runs.

Settled on 2026-12-22: the owner took the proposal in each of the five points below.

- **The title and the headline.** Proposed: "Searching the warehouse's own documents", with the headline that every wrong answer was a search miss. The alternative leads with "sending everything beat searching", which is the more surprising result and the less flattering one.
- **How much of variant H to show.** Proposed: a full section here and one linking paragraph on the agent page. It could instead live mainly on the agent page, since it is that page's variant table with one more row; it is kept here because it was measured in this repo and only on development questions.
- **The recorded MCP session.** The check made in phase 5 was read from a client's screen and not saved as data. Step 1 either records a new session with the repo's own stdio test client (no model involved), or the section shows the tools only. Proposed: record one.
- **Which examples.** Chosen in step 1 from development runs; the owner reviews them with the page text.
- **The date of D and F.** If a like-for-like comparison is wanted, D and F can be run again on the development questions on the same day as H before the export is built. It costs two more paid runs; the page is honest without them as long as the dates are shown.
