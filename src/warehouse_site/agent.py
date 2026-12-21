"""Load and reference the evaluation of an agent built on a case (ADR 0005, docs/specs/agent-page.md).

The data is one file, cases/<slug>/agent/data/agent.json, exported by the agent's repo. Nothing here calls a model
or runs SQL: the page shows measured results and replays recorded runs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from . import charts, fmt
from .data import BuildError, _check, _major, _read_json, _validator, read_source

SCHEMA = "agent-v1.schema.json"


def variant_label(variant: dict) -> str:
    """A label that says what the variant gives the model, so readers need not learn the letters."""
    if not variant["describe_table"]:
        return "Docs and notes, schema in prompt"
    return {
        (False, False): "Names and types only",
        (True, False): "Documentation",
        (False, True): "Notes, no documentation",
        (True, True): "Documentation and notes",
    }[(variant["documentation"], variant["domain_notes"])]


@dataclass
class Agent:
    path: Path
    data: dict
    source: dict[str, str] = field(default_factory=dict)

    def variant(self, name: str) -> dict:
        for variant in self.data["variants"]:
            if variant["name"] == name:
                return variant
        raise BuildError(f"variant {name!r} does not exist; existing: {', '.join(self.variant_names())}")

    def variant_names(self) -> list[str]:
        return [v["name"] for v in self.data["variants"]]

    def result(self, variant: str, set: str = "hard", split: str = "test") -> dict:  # noqa: A002
        """One result cell, with `accuracy_pct` added for the `pct` filter. Fails unless exactly one cell matches."""
        ref = f"result({variant!r}, set={set!r}, split={split!r})"
        cells = [c for c in self.data["results"] if (c["variant"], c["set"], c["split"]) == (variant, set, split)]
        if len(cells) != 1:
            raise BuildError(f"{ref}: matches {len(cells)} result cells, must be exactly 1")
        return {**cells[0], "accuracy_pct": 100 * cells[0]["correct"] / cells[0]["answers"]}

    def cells(self, set: str, split: str) -> list[dict]:  # noqa: A002
        """The cells of one question set and split, in the order of `variants`."""
        found = [
            self.result(name, set, split)
            for name in self.variant_names()
            if any((c["variant"], c["set"], c["split"]) == (name, set, split) for c in self.data["results"])
        ]
        if not found:
            raise BuildError(f"no results for set {set!r}, split {split!r}")
        return found

    def questions(self, set: str | None = None, split: str | None = None) -> int:  # noqa: A002
        sets = self.data["question_sets"]
        if set is not None and set not in sets:
            raise BuildError(f"questions(set={set!r}): no such question set; existing: {', '.join(sets)}")
        if split not in (None, "dev", "test"):
            raise BuildError(f"questions(split={split!r}): split must be 'dev' or 'test'")
        return sum(counts[split or "questions"] for name, counts in sets.items() if set in (None, name))

    def corrected(self) -> int:
        return len(self.data["corrections"])

    def run(self, run_id: str) -> dict:
        for run in self.data["recorded_runs"]:
            if run["id"] == run_id:
                return run
        ids = ", ".join(r["id"] for r in self.data["recorded_runs"])
        raise BuildError(f"run({run_id!r}): no such recorded run; existing: {ids}")

    def step_value(self, run_id: str, step: int, col: str, row: int = 1) -> object:
        """One value from the rows a recorded step returned: step and row count from 1."""
        ref = f"step_value({run_id!r}, step={step}, col={col!r}, row={row})"
        steps = self.run(run_id)["steps"]
        if not 1 <= step <= len(steps):
            raise BuildError(f"{ref}: step does not exist ({len(steps)} steps)")
        columns, rows = steps[step - 1].get("columns", []), steps[step - 1].get("rows", [])
        if col not in columns:
            raise BuildError(f"{ref}: column does not exist; existing columns: {', '.join(columns) or 'none'}")
        if not 1 <= row <= len(rows):
            raise BuildError(f"{ref}: row does not exist ({len(rows)} rows shown)")
        value = rows[row - 1][columns.index(col)]
        if value is None:
            raise BuildError(f"{ref}: the value is null")
        return value

    def accuracy_chart(self, set: str, split: str, title: str) -> str:  # noqa: A002
        cells = self.cells(set, split)
        rows = [(variant_label(self.variant(c["variant"])), c["accuracy_pct"]) for c in cells]
        best = max(value for _, value in rows)
        return charts.bars(rows, lambda v: fmt.pct(v, 0), title, highlight=[label for label, v in rows if v == best])


def load_agent(data_dir: Path) -> Agent:
    """Read and validate agent.json and SOURCE from one data folder."""
    path = data_dir / "agent.json"
    data = _read_json(path)
    _major(data, path)
    _check(_validator(SCHEMA), data, path)

    names = [v["name"] for v in data["variants"]]
    seen = set()
    for cell in data["results"]:
        key = (cell["set"], cell["split"], cell["variant"])
        where = f"{path}: result {'/'.join(key)}"
        if key in seen:
            raise BuildError(f"{where} appears twice")
        seen.add(key)
        if cell["variant"] not in names:
            raise BuildError(f"{where}: variant is not in `variants`")
        if cell["set"] not in data["question_sets"]:
            raise BuildError(f"{where}: question set is not in `question_sets`")
        if len(cell["correct_per_run"]) != cell["runs"] or len(cell["correct_per_run_as_scored"]) != cell["runs"]:
            raise BuildError(f"{where}: the per-run lists do not have {cell['runs']} entries")
        if cell["correct"] != sum(cell["correct_per_run"]):
            raise BuildError(
                f"{where}: correct is {cell['correct']}, the runs add up to {sum(cell['correct_per_run'])}"
            )
        if cell["answers"] != cell["questions"] * cell["runs"] or cell["correct"] > cell["answers"]:
            raise BuildError(f"{where}: answers must be questions x runs, and correct cannot exceed it")

    ids = [run["id"] for run in data["recorded_runs"]]
    if len(ids) != len(set(ids)):
        raise BuildError(f"{path}: a recorded run id appears twice")
    for run in data["recorded_runs"]:
        if run["variant"] not in names:
            raise BuildError(f"{path}: recorded run {run['id']!r} names a variant that is not in `variants`")
        for number, step in enumerate(run["steps"], start=1):
            width = len(step.get("columns", []))
            if any(len(row) != width for row in step.get("rows", [])):
                raise BuildError(
                    f"{path}: recorded run {run['id']!r} step {number}: a row does not have {width} columns"
                )
    return Agent(path=data_dir, data=data, source=read_source(data_dir))


def loop_diagram() -> str:
    """The agent loop as a small SVG: question, model, guard, warehouse, and the way back."""
    c = charts.COLORS
    title = "The agent loop"
    desc = (
        "A question goes to the model. The model calls a tool; SQL passes a guard before it reaches the warehouse. "
        "Rows, or the error message, go back to the model. The loop ends when the model calls answer, "
        "with its text, its final SQL and its assumptions."
    )

    def box(x: float, y: float, w: float, label: str, accent: bool = False) -> list[str]:
        stroke = c["accent"] if accent else c["grey"]
        return [
            f'<rect x="{x}" y="{y}" width="{w}" height="40" rx="4" fill="none" stroke="{stroke}"/>',
            charts._text(x + w / 2, y + 25, label, "middle"),
        ]

    def arrow(path: str) -> str:
        return f'<path d="{path}" fill="none" stroke="{c["grey"]}" marker-end="url(#loop-arrow)"/>'

    body = [
        '<defs><marker id="loop-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        f'orient="auto"><path d="M0 0 L10 5 L0 10 z" fill="{c["grey"]}"/></marker></defs>',
        *box(0, 50, 100, "Question"),
        *box(150, 50, 100, "Model", accent=True),
        *box(350, 50, 120, "SQL guard"),
        *box(570, 50, 150, "Warehouse (marts)"),
        *box(95, 140, 210, "Answer, SQL, assumptions"),
        arrow("M100 70 H148"),
        arrow("M250 70 H348"),
        arrow("M470 70 H568"),
        arrow("M645 50 V22 H200 V48"),
        arrow("M200 90 V138"),
        charts._text(300, 62, "tool call", "middle", c["grey"]),
        charts._text(520, 62, "one SELECT", "middle", c["grey"]),
        charts._text(422, 14, "rows, or the error message", "middle", c["grey"]),
        charts._text(210, 120, "answer", "start", c["grey"]),
    ]
    return charts._svg(184, title, desc, body)
