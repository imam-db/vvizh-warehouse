+++
title = "An agent that queries the warehouse"
link = "Agent evaluation"
summary = "A language model is given the Pharmacy star schema, a few tools and a business question, and has to answer with SQL. This page measures how often it is right, shows where it goes wrong, and puts a number on what the warehouse's documentation is worth to it."
description = "A text-to-SQL agent over the Pharmacy star schema, written without a framework and evaluated on questions with known answers: what documentation and domain rules are worth, and where the agent fails."
repo_url = "https://github.com/imam-db/pharmacy-sql-agent"

[[stats]]
label = "Questions with a known answer"
value = "{{ questions() }}"

[[stats]]
label = "Hard held-out, names and types only"
value = "{{ result('F').accuracy_pct | pct(0) }}"

[[stats]]
label = "Hard held-out, documentation and notes"
value = "{{ result('D').accuracy_pct | pct(0) }}"

[[stats]]
label = "Tool calls allowed per question"
value = "{{ agent.max_tool_calls }}"

# The live demo. Remove this table to take the form off the page.
[demo]
endpoint = "https://pharmacy-sql-agent-demo.imam0067.workers.dev"
turnstile_sitekey = "0x4AAAAAAG6l10TH6zVyoG57"
max_question_chars = 300
examples = ["voided-sales", "stock-snapshot", "top-category-per-branch", "last-month", "competitor-prices-refused"]
+++

## The question {#question}

The [Pharmacy warehouse](/pharmacy/) was modelled so that people could ask it questions. Can a language model ask them too, and get the same answers an analyst would?

The model is easy to query badly. Three things on the warehouse page are exactly the things an agent has to get right:

| In the warehouse | What a careless query does |
| --- | --- |
| Voided sales [stay in the fact table](/pharmacy/#case), flagged | Counts them, and overstates revenue |
| Products, members and employees [are versioned](/pharmacy/#model) | Counts versions as if they were products, or reports a sale under today's category |
| Stock is [a daily snapshot](/pharmacy/#model) | Adds up the same stock once per day |

None of these raises an error. The SQL runs, a number comes back, and the number is wrong. So the agent is judged the way the warehouse is: by whether the result is right.

## How it works {#how}

{{ loop_diagram() }}

1. The model gets the question, a list of the tables, and three tools: `list_tables`, `describe_table` and `run_sql`.
2. It calls a tool. A SQL statement must pass a guard before it reaches the database.
3. The rows come back, or the error message does, and the model decides what to do next.
4. After at most {{ agent.max_tool_calls }} tool calls it must call `answer`, with its text, the final SQL and the assumptions it made. It may also say the question cannot be answered.

The loop is written by hand in Python: no agent framework and no vendor SDK. The model is reached through an OpenAI-compatible endpoint, so the provider can be swapped. Everything here was measured with `{{ agent.models[0] }}` at temperature {{ agent.temperature }}.

## Guardrails {#guardrails}

The warehouse file is opened read-only, and every statement is parsed before it runs. One `SELECT`, against the star schema only, with a row limit and a timeout. A refusal is returned to the model as a message it can act on:

{{ guards() }}

## What was measured {#results}

{{ questions() }} questions were written, each with a query that gives the known answer. An answer counts as correct when the model's final SQL returns the same result as that query, whatever the SQL looks like. Unanswerable questions are correct only when the model declines.

The questions are split in two. The development half was used to tune the prompt. The other {{ questions(split="test") }} were held out and run once, at the end, so the prompt could not be fitted to them. Their text is not on this page or anywhere the model can see it; a held-out question appears only by its id.

The same questions were put to {{ agent.variants | length }} variants of the agent, which differ only in what the model is told about the warehouse. Each was run {{ result("B").runs }} times.

{{ variants() }}

The documentation is what the warehouse repo already has: the dbt descriptions of every table and column. The domain notes are a short list of rules written for the agent, such as what "today" means in data that ends on a fixed day.

### Documentation and notes close the gap on hard questions {#results-hard}

{{ accuracy_chart("hard", "test", title="Share of hard held-out questions answered correctly, by what the model is told") }}

{{ variant_table("hard", "test", caption="Hard question set, held-out half") }}

With table and column names alone, the agent answers {{ result("F").correct }} of {{ result("F").answers }} correctly. The dbt documentation takes that to {{ result("A").correct }}; the notes without documentation, to {{ result("G").correct }}. Both together give {{ result("B").correct }}, and putting the whole schema in the prompt instead of behind a tool gives {{ result("D").correct }}, with the fewest tool calls: {{ result("D").mean_tool_calls | num(1) }} per question against {{ result("F").mean_tool_calls | num(1) }} for the variant that has to work the model out from the data.

The gap between the worst and the best variant is real. The gaps between neighbours are a few answers wide, and a few answers is also how much a variant differs from itself between runs, so the order of the top three is not established.

### Looking the documentation up did not replace it {#results-search}

Could the agent search the documentation when it needs it, and not carry all of it in its prompt? That was tried, with a search tool over the warehouse's documents and names and types only in the prompt. On the development questions it answered {{ h_result("H").correct }} of {{ h_result("H").answers }}, no better than with names and types alone, at almost twice the tokens. [The retrieval page](/pharmacy/retrieval/#agent) shows what went wrong.

### The first question set was too easy {#results-main}

{{ variant_table("main", "test", caption="First question set, held-out half") }}

Every variant that was run on the first held-out set answered all of it. That says little about the variants and a lot about the questions, which is why the harder set above was written. The two variants without documentation were added afterwards and were not run on this half.

### One scoring error, corrected {#correction}

On one held-out question the known answer accepted a supplier's code but not its name. {{ corrected() }} answers that gave the name were scored as wrong. They are counted as correct here. The reports in the repository are left as they were scored, with the corrections listed next to them.

## Where it fails {#failures}

### "Last month" follows a rule nobody wrote down {#fail-last-month}

The data ends on the last day of a year. To the business, "last month" is then November; to a model that looks at the data, it is the last month that has any. With documentation but no notes, the agent got this wrong in {{ result("A", set="main", split="dev").failures["time-01"] }} of {{ result("A", set="main", split="dev").runs }} development runs, and a held-out question with the same trap in {{ result("A").failures["hard-time-04"] }} of {{ result("A").runs }}. One line in the notes fixes it. [See the run](#run-last-month).

### An answer to a question that has none {#fail-unanswerable}

Asked for competitors' prices, which the warehouse does not hold, the agent should decline. In {{ result("D", set="main", split="dev").failures["unanswerable-01"] }} of {{ result("D", set="main", split="dev").runs }} development runs one variant answered with the pharmacy's own prices instead. The text is fluent and the SQL runs. This is the failure that matters most, because nothing about the answer looks wrong. [See the run](#run-competitor-prices-answered).

### Without documentation, the steps run out {#fail-steps}

A model that is told nothing has to find the versioning, the void flag and the grain by querying. That costs tool calls, and the limit is {{ agent.max_tool_calls }}. The variant without documentation or notes is the only one that hit the limit on the hard held-out questions. [See the run](#run-no-documentation).

### The right number in the wrong shape {#fail-shape}

In the first development runs the agent sometimes found the right figure and then handed in a query that returned something else: a breakdown where one number was asked for, or a rounded value. The scorer was left alone and the instructions for the final SQL were tightened.

{% if demo_enabled %}
## Ask it yourself {#ask}

The form sends your question to the agent that was measured above: the variant with documentation and domain notes, on the same warehouse. You see each query it runs as it runs, then its answer.

The question goes to a language model provider and is not stored here. Do not type anything private. Each visitor gets a few questions a day, and the demo closes for the day once its budget is spent.

{{ demo() }}

{% endif %}
## Recorded runs {#runs}

{{ agent.recorded_runs | length }} runs from the development questions, chosen to show the loop working and failing. Each is a recording: the SQL, the rows and the answer are what the model wrote and saw.

{{ run("voided-sales", open=True) }}

{{ run("category-at-time-of-sale") }}

{{ run("no-documentation") }}

{{ run("stock-snapshot") }}

{{ run("last-month") }}

{{ run("three-complete-weeks") }}

{{ run("top-category-per-branch") }}

{{ run("competitor-prices-refused") }}

{{ run("competitor-prices-answered") }}

## Limits {#limits}

{{ limits() }}

## Run it yourself {#run-it}

The agent needs the warehouse file from the [Pharmacy Warehouse](/pharmacy/#run) repo and a key for any OpenAI-compatible endpoint. The tests need neither.

```
git clone https://github.com/imam-db/pharmacy-sql-agent
cd pharmacy-sql-agent
uv sync
uv run pytest
cp .env.example .env    # then set LLM_BASE_URL, LLM_API_KEY, LLM_MODEL
uv run --env-file .env python -m agent "Which branch sold the most in March 2025?" --steps
uv run --env-file .env python -m evals.run --variant B --set hard
```
