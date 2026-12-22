+++
title = "Searching the warehouse's own documents"
link = "Document search"
summary = "The Pharmacy warehouse's decision records, spec, dbt descriptions and SQL are cut into excerpts and made searchable three ways. A language model then has to answer questions from what the search returns, cite it, and say so when the documents do not hold the answer. This page measures how often that works, on questions held back until the end."
description = "Search over the Pharmacy warehouse's documents and answers that cite their source, built without a framework and measured on held-out questions: where an answer existed, every wrong one was a search miss, and sending everything beat searching."
repo_url = "https://github.com/imam-db/pharmacy-docs-retrieval"

[[stats]]
label = "Excerpts indexed"
value = "{{ corpus.chunks }}"

[[stats]]
label = "Evaluation questions"
value = "{{ questions() }}"

[[stats]]
label = "Held-out, excerpts by hybrid search"
value = "{{ answers('R3').accuracy_pct | pct(0) }}"

[[stats]]
label = "Held-out, the whole corpus in the prompt"
value = "{{ answers('R4').accuracy_pct | pct(0) }}"
+++

## The question {#question}

The [Pharmacy warehouse](/pharmacy/) comes with a lot of writing: why the raw layer is append-only, what one row of each fact table is, which test guards which rule. A new analyst would want to ask that writing questions. So would [the agent that queries the warehouse](/pharmacy/agent/).

This page asks three things, and measures each.

- **Can the right passage be found?** A question goes in, the best {{ ret.k }} excerpts come out. Is the one that holds the answer among them?
- **Does the model answer from it, and admit when it cannot?** The model must answer from the excerpts only, name the ones it used, and say plainly when they do not cover the question.
- **Does search help the SQL agent?** The agent did best with all the warehouse's documentation in its prompt. Could a search tool replace that?

Two of the answers went against what was expected. Merging two kinds of search did not produce better answers than either alone, and the search tool did not help the agent. Both are shown below as plainly as what went well.

## The corpus and the three searches {#how}

The corpus is the warehouse repository at one pinned commit: {{ corpus.files }} files, cut into {{ corpus.chunks }} excerpts. Markdown is cut at headings, dbt descriptions per model, SQL per file or in parts when long. Each excerpt keeps its file path and line numbers, and gets an id that an answer can cite.

{{ corpus_table("What is indexed") }}

Some things are left out on purpose: generated files, and anything that grades the warehouse or its agent. An index that held the answer key would measure nothing.

Every excerpt is indexed twice, and a question can be ranked three ways.

| Search | How it ranks | Where it is weak |
| --- | --- | --- |
| BM25 | By the words the question shares with the excerpt | A question in other words than the document's |
| Embeddings | By closeness of meaning, with a small model that runs locally (`{{ ret.embedding_model }}`) | Exact names: a column, a test, a number |
| Hybrid | The two rankings merged by rank, not by score | Whatever both miss |

{{ pipeline_diagram() }}

There is no framework and no vector database service. The index is one DuckDB file, the embeddings are computed on a laptop, and the merge is a few lines. The model sees the excerpts as data inside tags, with their ids, and is told that text in an excerpt is never an instruction.

## How it was measured {#method}

{{ questions() }} questions were written for this project, each with the excerpts that answer it and the facts a correct answer must contain. They come in six kinds: a plain lookup, a "why", a "how", a paraphrase that avoids the document's own words, a question that needs two sources, and a question the documents do not answer at all.

Half of them were held out. The prompt, the scoring and the search were shaped on the development half only; the held-out half was run once at the end, and a ledger in the repository records each run so that it cannot quietly be run again ([the decision record](https://github.com/imam-db/pharmacy-docs-retrieval/blob/main/docs/adr/0005-the-held-out-split-is-run-once-and-recorded.md)). The numbers on this page are held-out numbers unless it says otherwise.

Search and answers are scored apart, so a wrong answer can be traced to the step that caused it. An answer counts as correct when it contains the required facts and does not decline. No model judges another model's answer: the check is a text match, and the answers it marked wrong were read one by one. Each variant was run three times, the whole corpus once.

## Results {#results}

{{ answers_chart("test", "Sending the whole corpus answered every held-out question; five excerpts answered five in six, whichever search chose them") }}

{{ answers_table("test", "Held-out questions, by what the model is given") }}

### The model knows nothing of this project by itself {#results-baseline}

Given no documents, it answered {{ answers("R0").correct }} of {{ answers("R0").answers }} correctly, and it did not guess: it declined in {{ answers("R0").declined_pct | pct(0) }} of those calls. Everything the other rows get right comes from the documents.

### Every wrong answer was a search miss {#results-misses}

On the questions that have an answer, the answer was right whenever everything it needed was among the excerpts. When it was not, the model said the excerpts do not cover the question, or answered the half it had and said the rest was missing. It never cited an excerpt it had not been given.{{ expect(answers("R1").invented_ids + answers("R2").invented_ids + answers("R3").invented_ids, 0) }} So the number worth improving here is how often the passage is found, not how the model writes.

{{ retrieval_table("test", "Held-out questions: how often the right excerpt is found") }}

### Merging ranks better and does not answer better {#results-hybrid}

Hybrid search puts the right excerpt first more often: a share of {{ retrieval("R3").recall_at_1 | num(2) }}, against {{ retrieval("R1").recall_at_1 | num(2) }} for BM25. But the model is sent {{ ret.k }} excerpts, not one, and within {{ ret.k }} the three searches end in the same place: {{ answers("R1").correct }}, {{ answers("R2").correct }} and {{ answers("R3").correct }} correct answers of {{ answers("R3").answers }}. They do not all miss the same questions, though: word search loses one that the other two keep, and keeps one that they lose.

### Sending everything beat searching {#results-everything}

The whole corpus fits in one prompt, and with all of it the model answered {{ answers("R4").correct }} of {{ answers("R4").answers }}, including the questions every search missed. It costs {{ input_ratio("R4", "R3") }} times the input per question. On a corpus this small, search buys a lower cost and room to grow. It does not buy accuracy.

### The development numbers were too good {#results-split}

{{ split_chart("Hybrid search answered every development question and five in six of the held-out ones") }}

On the development questions hybrid search was right {{ answers("R3", "dev").accuracy_pct | pct(0) }} of the time. Those are the questions the search settings and the prompt were tried against, so some of that fit is fit to those questions. Held out, it is {{ answers("R3").accuracy_pct | pct(0) }}. This gap is the reason half the questions were set aside.

### Questions with no answer were declined {#results-declined}

On the questions the documents do not answer, the three searches together declined {{ declined_without_answer().declined }} of {{ declined_without_answer().calls }} calls. Of the remaining calls, one is the model's mistake, the only wrong answer to a document question that search did not cause, and one is the scoring rule being stricter than a reader; both are in the next section.

## Where it fails {#failures}

{{ miss_table("R3", "Hybrid search: the held-out questions it got wrong") }}

The same three kinds of failure account for the other two searches as well.

### Ranked just out of reach {#fail-rank}

The passage is found, at rank {{ retrieval("R3").ranks["test-01"] }}, and only the first {{ ret.k }} are sent. Sending more excerpts would catch it and would cost more on every other question. That trade was not tuned after seeing this result: it would have been tuning on the held-out questions.

### A paraphrase nothing finds {#fail-paraphrase}

One question shares no word with the passage that answers it, and the embedding model does not bring it close either. No search returns it in its first ten. The questions were written for this project, with the documents at hand; a stranger's wording would be further away still, so real use would see more of this, not less. [A development example](#example-dev-12-bm25) shows the same failure in word search alone.

### Two documents needed, one found {#fail-two}

Some answers are split across two files. Search is asked one question and ranks excerpts one at a time; nothing in it knows that two are needed. The model answered the half it was given and said the other half was not there, which is the right behaviour and still a wrong answer. [A development example](#example-dev-16-dense) shows it.

### When there is no answer {#fail-declined}

Two calls on questions without an answer were scored wrong, both in the other searches: one by the scoring rule and one by the model.{{ expect(misses("R1") | selectattr("cause", "equalto", "scoring_rule") | list | length, 1) }}{{ expect(misses("R2") | selectattr("cause", "equalto", "answered_instead_of_declining") | list | length, 1) }} In the first the model did decline, but wrote a sentence before the fixed line, and the scoring reads the first line only. In the second the model answered from nearby material where it should have declined. The rule was not loosened after the run.

## Does search help the SQL agent? {#agent}

[The agent evaluation](/pharmacy/agent/#results) found that documentation matters: with table and column names only, the agent got some of the hard questions wrong; with every table's description and a page of rules in its prompt, it got them all right. That prompt works because the schema is small. The obvious question is whether the agent could look the documentation up instead.

So one more variant was built: the agent with names and types only, plus a tool that searches the documents above. It was run on the agent's development questions.

{{ h_table("The agent's hard development questions, by what it is given") }}

**It did no better than names and types alone, and cost almost twice as much.** With search it answered {{ h("H").correct }} of {{ h("H").answers }}; with names and types alone, {{ h("F").correct }}; with the documentation in the prompt, {{ h("D").correct }}. The two other rows were measured a day earlier in the agent's own evaluation, with the same model and questions, and a difference of one or two answers between runs is ordinary. What stands is that search did not help.

The wrong answers were read one by one.

{{ h_causes() }}

Three things follow.

- **The documents were found.** No failure came from a search that returned nothing useful about a table.
- **Search competes with the work.** A question gets {{ experiment.max_tool_calls }} tool calls, a limit set for an agent that had no search tool. It was kept, so that only one thing differs between the rows.
- **Retrieved text is not neutral.** The most instructive failure is the document that was relevant, correct, and about a different question. A table description is written to be general. A search over everything also returns one analyst's choices, and the agent took them for rules.

On a schema this small, putting the documentation in the prompt wins on every measure: more accurate, at a little over half the tokens and half the tool calls.

## Recorded examples {#examples}

Real answers from the development runs, with the excerpts the model was sent. Held-out questions are never shown.

{{ example("dev-01", open=True) }}

{{ example("dev-05") }}

{{ example("dev-12-bm25") }}

{{ example("dev-12") }}

{{ example("dev-14") }}

{{ example("dev-18") }}

{{ example("dev-16-dense") }}

## The MCP server {#mcp}

The search is also offered as tools over the Model Context Protocol, so that any client that speaks it can use the documents and the warehouse together: search for a rule, read the passage around it, then query the tables. The SQL tools are the agent's own, behind the same guard.

{{ tools() }}

One session, recorded with a script as the client:

{{ session() }}

The server runs locally and speaks over standard input and output. It is not hosted, and nothing on this page calls it. A client starts it with a few lines of configuration, with the path of its own clone:

```json
{
  "mcpServers": {
    "pharmacy-docs": { "command": "uv", "args": ["run", "--directory", "/path/to/pharmacy-docs-retrieval", "python", "-m", "docs_mcp"] }
  }
}
```

## Limits {#limits}

{{ limits() }}

## Run it yourself {#run-it}

Everything except the answer runs works without a model or a key.

```
git clone https://github.com/imam-db/pharmacy-warehouse
git clone https://github.com/imam-db/pharmacy-docs-retrieval
cd pharmacy-docs-retrieval
uv sync
uv run python -m retrieval.build_index --repo ../pharmacy-warehouse
uv run python -m retrieval.search "why is the raw layer append-only"
uv run python -m doceval.retrieval_eval --details
uv run pytest
```
