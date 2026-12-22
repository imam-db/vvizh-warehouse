"""Load and reference the evaluation of document search over a case (ADR 0005, docs/specs/retrieval-page.md).

The data is one file, cases/<slug>/retrieval/data/retrieval.json, exported by the retrieval repo. Nothing here
searches anything or calls a model: the page shows measured results and replays recorded examples.

Held-out questions are in the data by id only. The examples, which carry a question and an answer, are development
questions; the schema and the loader both refuse anything else.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import charts, fmt
from .data import BuildError, _check, _major, _read_json, _validator, read_source

SCHEMA = "retrieval-v1.schema.json"
SPLITS = ("dev", "test")
OUTCOMES = {"correct": "Correct", "declined": "Declined", "wrong": "Wrong"}
CAUSES = {
    "not_retrieved": "Not found by the search",
    "ranked_below_k": "Found, but ranked below the excerpts sent",
    "one_of_two_sources": "One of two sources sent",
    "scoring_rule": "Scoring rule, not the model",
    "answered_instead_of_declining": "Answered where it should have declined",
}
AGENT_CAUSES = {
    "searches_used_the_tool_calls": "Searches used up the tool calls",
    "a_retrieved_document_supplied_a_rule": "A retrieved document supplied a rule nobody asked for",
    "right_number_wrong_form": "Right number, answer in the wrong form",
    "rule_not_in_the_documents": "The rule is not in the documents",
    "unrelated_to_search": "Unrelated to search",
}


@dataclass
class Retrieval:
    path: Path
    data: dict
    source: dict[str, str] = field(default_factory=dict)

    def variant(self, name: str) -> dict:
        for variant in self.data["variants"]:
            if variant["name"] == name:
                return variant
        names = ", ".join(v["name"] for v in self.data["variants"])
        raise BuildError(f"variant {name!r} does not exist; existing: {names}")

    def method(self, name: str) -> dict:
        for method in self.data["methods"]:
            if method["name"] == name:
                return method
        names = ", ".join(m["name"] for m in self.data["methods"])
        raise BuildError(f"method {name!r} does not exist; existing: {names}")

    def answers(self, variant: str, split: str = "test") -> dict:
        """One answer cell, with percentages added for the `pct` filter. Fails unless exactly one cell matches."""
        cells = [c for c in self.data["answers"] if (c["variant"], c["split"]) == (variant, split)]
        if len(cells) != 1:
            raise BuildError(f"answers({variant!r}, split={split!r}): matches {len(cells)} cells, must be exactly 1")
        cell = cells[0]
        return {
            **cell,
            "label": self.variant(variant)["label"],
            "accuracy_pct": 100 * cell["correct"] / cell["answers"],
            "declined_pct": 100 * cell["wrongly_declined"] / cell["answers"],
        }

    def answer_cells(self, split: str) -> list[dict]:
        if split not in SPLITS:
            raise BuildError(f"split must be 'dev' or 'test', not {split!r}")
        return [self.answers(v["name"], split) for v in self.data["variants"]]

    def retrieval(self, method: str, split: str = "test") -> dict:
        """The retrieval cell of the ranking the answer runs used for this method."""
        self.method(method)
        cells = [
            c for c in self.data["retrieval"] if (c["method"], c["split"]) == (method, split) and c["used_for_answers"]
        ]
        if len(cells) != 1:
            raise BuildError(f"retrieval({method!r}, split={split!r}): matches {len(cells)} cells, must be exactly 1")
        return {**cells[0], "label": self.method(method)["label"]}

    def retrieval_cells(self, split: str) -> list[dict]:
        return [self.retrieval(m["name"], split) for m in self.data["methods"]]

    def input_ratio(self, a: str, b: str, split: str = "test") -> int:
        """How many times the input of variant `a` is the input of variant `b`, rounded."""
        return round(self.answers(a, split)["mean_input_tokens"] / self.answers(b, split)["mean_input_tokens"])

    def questions(self, split: str | None = None, answerable: bool | None = None) -> int:
        if split not in (None, *SPLITS):
            raise BuildError(f"questions(split={split!r}): split must be 'dev' or 'test'")
        total = 0
        for name in SPLITS if split is None else (split,):
            counts = self.data["question_set"][name]
            total += sum(
                counts[key]
                for key, wanted in (("answerable", True), ("unanswerable", False))
                if answerable in (None, wanted)
            )
        return total

    def declined_without_answer(self, split: str = "test") -> dict:
        """Over the variants that retrieve: calls on questions with no answer, and how many were declined."""
        cells = [self.answers(m["name"], split) for m in self.data["methods"]]
        return {
            "calls": sum(c["no_answer_calls"] for c in cells),
            "declined": sum(c["declined_no_answer"] for c in cells),
        }

    def h(self, variant: str) -> dict:
        for cell in self.data["agent_experiment"]["variants"]:
            if cell["name"] == variant:
                return cell
        names = ", ".join(v["name"] for v in self.data["agent_experiment"]["variants"])
        raise BuildError(f"h({variant!r}): no such variant in the agent experiment; existing: {names}")

    def example(self, example_id: str) -> dict:
        for example in self.data["examples"]:
            if example["id"] == example_id:
                return example
        ids = ", ".join(e["id"] for e in self.data["examples"])
        raise BuildError(f"example({example_id!r}): no such example; existing: {ids}")

    def misses(self, variant: str, split: str = "test") -> list[dict]:
        self.answers(variant, split)
        return [c for c in self.data["miss_causes"] if (c["variant"], c["split"]) == (variant, split)]

    def answers_chart(self, split: str, title: str) -> str:
        rows = [(c["label"], c["accuracy_pct"]) for c in self.answer_cells(split)]
        best = max(value for _, value in rows)
        return charts.bars(rows, lambda v: fmt.pct(v, 0), title, highlight=[label for label, v in rows if v == best])

    def split_chart(self, title: str) -> str:
        """Held-out against development, for every variant that is given documents."""
        rows = [
            (
                v["label"],
                self.answers(v["name"], "test")["accuracy_pct"],
                self.answers(v["name"], "dev")["accuracy_pct"],
            )
            for v in self.data["variants"]
            if v["retrieval"] != "none"
        ]
        return charts.paired_bars(rows, ("Held-out", "Development"), lambda v: fmt.pct(v, 0), title)


def load_retrieval(data_dir: Path) -> Retrieval:
    """Read and validate retrieval.json and SOURCE from one data folder."""
    path = data_dir / "retrieval.json"
    data = _read_json(path)
    _major(data, path)
    _check(_validator(SCHEMA), data, path)

    variants = [v["name"] for v in data["variants"]]
    methods = [m["name"] for m in data["methods"]]
    seen = set()
    for cell in data["answers"]:
        key = (cell["split"], cell["variant"])
        where = f"{path}: answers {'/'.join(key)}"
        if key in seen:
            raise BuildError(f"{where} appears twice")
        seen.add(key)
        if cell["variant"] not in variants:
            raise BuildError(f"{where}: variant is not in `variants`")
        if len(cell["correct_per_run"]) != cell["runs"] or cell["correct"] != sum(cell["correct_per_run"]):
            raise BuildError(f"{where}: correct is {cell['correct']}, the runs give {cell['correct_per_run']}")
        if cell["answers"] != cell["answerable"] * cell["runs"] or cell["correct"] > cell["answers"]:
            raise BuildError(f"{where}: answers must be questions x runs, and correct cannot exceed it")
        if abs(cell["accuracy"] - cell["correct"] / cell["answers"]) > 1e-3:
            raise BuildError(f"{where}: accuracy is not correct over answers")
        if cell["split"] == "test" and cell["variant"] in methods:
            noted = {c["question_id"] for c in data["miss_causes"] if (c["split"], c["variant"]) == key}
            if noted != set(cell["misses"]):
                raise BuildError(f"{where}: every held-out miss needs a cause in `miss_causes`, and only misses")
    if seen != {(s, v) for s in SPLITS for v in variants}:
        raise BuildError(f"{path}: one answers cell per split and variant is expected")
    for split in SPLITS:
        for method in methods:
            used = [
                c for c in data["retrieval"] if (c["split"], c["method"]) == (split, method) and c["used_for_answers"]
            ]
            if len(used) != 1:
                raise BuildError(f"{path}: retrieval {split}/{method}: exactly one cell must be used for answers")
    for cell in data["retrieval"]:
        if cell["method"] not in methods:
            raise BuildError(f"{path}: retrieval cell names method {cell['method']!r}, which is not in `methods`")

    ids = [e["id"] for e in data["examples"]]
    if len(ids) != len(set(ids)):
        raise BuildError(f"{path}: an example id appears twice")
    for example in data["examples"]:
        if example["variant"] not in variants:
            raise BuildError(f"{path}: example {example['id']!r} names a variant that is not in `variants`")
        if not set(example["cited"]) <= {e["id"] for e in example["excerpts"]}:
            raise BuildError(f"{path}: example {example['id']!r} cites an excerpt it does not show")

    experiment = data["agent_experiment"]
    for cell in experiment["variants"]:
        if cell["correct"] != sum(cell["correct_per_run"]) or cell["correct"] > cell["answers"]:
            raise BuildError(f"{path}: agent experiment {cell['name']}: correct is not the sum of its runs")
    measured = [v for v in experiment["variants"] if v["measured_here"]]
    if len(measured) != 1:
        raise BuildError(f"{path}: agent experiment: exactly one variant is measured in the retrieval repo")
    wrong = measured[0]["answers"] - measured[0]["correct"]
    if sum(c["answers"] for c in experiment["failure_causes"]) != wrong:
        raise BuildError(f"{path}: agent experiment: the failure causes do not add up to {wrong} wrong answers")
    for cause in experiment["failure_causes"]:
        if cause["cause"] not in AGENT_CAUSES:
            raise BuildError(f"{path}: agent experiment: unknown failure cause {cause['cause']!r}")
    return Retrieval(path=data_dir, data=data, source=read_source(data_dir))


def pipeline_diagram() -> str:
    """From documents to an answer with citations, as a small SVG."""
    c = charts.COLORS
    title = "From documents to an answer"
    desc = (
        "The documents are cut into chunks. Each chunk is indexed twice: by its words, and by an embedding of its "
        "meaning. A question is ranked by both and the two rankings are merged. The best excerpts go to the model, "
        "which answers with citations or says the documents do not hold the answer."
    )

    def box(x: float, y: float, w: float, label: str, accent: bool = False) -> list[str]:
        stroke = c["accent"] if accent else c["grey"]
        return [
            f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="4" fill="none" stroke="{stroke}"/>',
            charts._text(x + w / 2, y + 25, label, "middle"),
        ]

    def arrow(path: str) -> str:
        return f'<path d="{path}" fill="none" stroke="{c["grey"]}" marker-end="url(#pipe-arrow)"/>'

    body = [
        '<defs><marker id="pipe-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{c["grey"]}"/></marker></defs>',
        *box(0, 30, 110, "Documents"),
        *box(150, 30, 90, "Chunks"),
        *box(290, 0, 180, "Words (BM25)"),
        *box(290, 60, 180, "Meaning (embeddings)"),
        *box(520, 30, 150, "Merged ranking"),
        *box(520, 140, 150, "Best excerpts"),
        *box(340, 140, 110, "Model", accent=True),
        *box(0, 140, 280, "Answer with citations, or a refusal"),
        arrow("M110 50 H148"),
        arrow("M240 50 L288 22"),
        arrow("M240 50 L288 78"),
        arrow("M470 20 L518 44"),
        arrow("M470 80 L518 56"),
        arrow("M595 70 V138"),
        arrow("M520 160 H452"),
        arrow("M340 160 H282"),
        charts._text(605, 110, "the best few", "start", c["grey"]),
    ]
    return charts._svg(184, title, desc, body)
