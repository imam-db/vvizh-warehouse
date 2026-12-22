"""The retrieval page (docs/specs/retrieval-page.md §9): contract, references, rendering, no typed numbers."""

import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from warehouse_site.data import BuildError
from warehouse_site.render import build
from warehouse_site.retrieval import load_retrieval, pipeline_diagram

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "cases" / "pharmacy" / "retrieval"


@pytest.fixture(scope="module")
def real() -> dict:
    return json.loads((REAL / "data" / "retrieval.json").read_text(encoding="utf-8"))


def write(tmp_path: Path, data: dict) -> Path:
    (tmp_path / "retrieval.json").write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


def test_committed_retrieval_data_passes_the_contract():
    retrieval = load_retrieval(REAL / "data")
    assert retrieval.source["repo"].endswith("pharmacy-docs-retrieval")
    assert len(retrieval.source["commit"]) == 40
    assert retrieval.answers("R3")["correct"] == sum(retrieval.answers("R3")["correct_per_run"])


def _held_out_example(data):
    data["examples"][0]["id"] = "test-01"


def _unknown_cause(data):
    data["miss_causes"][0]["cause"] = "bad luck"


def _sum(data):
    data["answers"][1]["correct"] += 1


def _miss_without_cause(data):
    data["miss_causes"] = [c for c in data["miss_causes"] if c["variant"] != "R3"]


def _two_used(data):
    for cell in data["retrieval"]:
        cell["used_for_answers"] = True


def _cited_not_shown(data):
    data["examples"][0]["cited"] = ["not/an/excerpt.md"]


def _h_causes(data):
    data["agent_experiment"]["failure_causes"][0]["answers"] += 1


def _extra_key(data):
    data["answers"][0]["question"] = "a question that must not be here"


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.pop("limits"), "'limits' is a required property"),
        (lambda d: d.update(schema_version="2.0"), "not supported"),
        (lambda d: d.update(extra=1), "Additional properties"),
        (_extra_key, "Additional properties"),
        (_held_out_example, "does not match"),
        (_unknown_cause, "is not one of"),
        (_sum, "the runs give"),
        (_miss_without_cause, "every held-out miss needs a cause"),
        (_two_used, "exactly one cell must be used for answers"),
        (_cited_not_shown, "cites an excerpt it does not show"),
        (_h_causes, "do not add up"),
    ],
)
def test_broken_data_is_rejected_with_a_clear_message(tmp_path, real, change, message):
    data = copy.deepcopy(real)
    change(data)
    with pytest.raises(BuildError, match=message):
        load_retrieval(write(tmp_path, data))


def test_references():
    retrieval = load_retrieval(REAL / "data")
    cell = retrieval.answers("R3")
    assert cell["accuracy_pct"] == pytest.approx(100 * cell["correct"] / cell["answers"])
    assert retrieval.retrieval("R3")["query_prefix"] is True and retrieval.retrieval("R1")["query_prefix"] is False
    data = retrieval.data["question_set"]
    assert retrieval.questions() == data["questions"]
    assert retrieval.questions("test", answerable=True) == data["test"]["answerable"]
    assert retrieval.input_ratio("R4", "R3") > 10
    assert retrieval.h("H")["measured_here"] and not retrieval.h("D")["measured_here"]
    assert {m["question_id"] for m in retrieval.misses("R3")} == set(cell["misses"])
    for call, message in [
        (lambda: retrieval.answers("R9"), "variant 'R9' does not exist|matches 0 cells"),
        (lambda: retrieval.answers("R3", "final"), "matches 0 cells"),
        (lambda: retrieval.retrieval("R4"), "method 'R4' does not exist"),
        (lambda: retrieval.questions("final"), "split must be"),
        (lambda: retrieval.h("Z"), "no such variant in the agent experiment"),
        (lambda: retrieval.example("dev-99"), "no such example"),
    ]:
        with pytest.raises(BuildError, match=message):
            call()


def test_pipeline_diagram_is_valid_svg():
    svg = pipeline_diagram()
    assert svg.startswith("<svg") and svg.rstrip().endswith("</svg>")
    assert "<title" in svg and "<desc" in svg


def page_html(root: Path) -> str:
    return (build(root) / "pharmacy" / "retrieval" / "index.html").read_text(encoding="utf-8")


def test_real_page_shows_every_example_and_only_development_questions(site_root, real):
    page = page_html(site_root)
    for example in real["examples"]:
        assert f'id="example-{example["id"]}"' in page
    assert page.count("<details open>") == 1  # examples are closed, except the first
    shown = re.findall(r'<p class="run-question">(.*?)</p>', page, flags=re.S)
    assert len(shown) == len(real["examples"])
    assert all(e["id"].startswith("dev-") for e in real["examples"])
    # Held-out questions are on the page by id, in the table of misses, and nowhere as text.
    for miss in real["miss_causes"]:
        if miss["variant"] == "R3":
            assert f"<code>{miss['question_id']}</code>" in page
    assert "<script" not in page  # the page runs nothing


def test_text_from_the_data_is_escaped(site_root, real):
    data = copy.deepcopy(real)
    data["examples"][0]["excerpts"][0]["text"] = "select 1 where a < b and c & d -- <script>alert(1)</script>"
    data["examples"][0]["answer"] = "It is <b>bold</b> and `code`.\n\n<script>alert(2)</script>"
    target = site_root / "cases" / "pharmacy" / "retrieval" / "data" / "retrieval.json"
    target.write_text(json.dumps(data), encoding="utf-8")
    page = page_html(site_root)
    assert "<script" not in page
    assert "a &lt; b and c &amp; d" in page
    assert "&lt;b&gt;bold&lt;/b&gt;" in page and "<code>code</code>" in page


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('{{ example("dev-05") }}', "", "examples without example\\(\\) on the page: dev-05"),
        ('{{ example("dev-05") }}', '{{ example("dev-01") }}', "shown twice"),
        ('answers("R4").correct', 'answers("R7").correct', "R7"),
        ('{{ miss_table("R3"', '{{ miss_table("R8"', "R8"),
        ("invented_ids, 0) }}", "invented_ids, 7) }}", "the page text assumes 7 where the data gives 0"),
    ],
)
def test_broken_reference_fails_the_build(site_root, old, new, message):
    path = site_root / "cases" / "pharmacy" / "retrieval" / "page.md"
    text = path.read_text(encoding="utf-8")
    assert old in text
    path.write_text(text.replace(old, new, 1), encoding="utf-8")
    with pytest.raises(BuildError, match=message):
        build(site_root)


def test_the_other_pharmacy_pages_link_to_it_and_quote_it_by_reference(site_root, real):
    out = build(site_root)
    case_page = (out / "pharmacy" / "index.html").read_text(encoding="utf-8")
    agent_page = (out / "pharmacy" / "agent" / "index.html").read_text(encoding="utf-8")
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'href="/pharmacy/retrieval/"' in case_page and 'href="/pharmacy/retrieval/"' in home
    assert 'href="/pharmacy/retrieval/#agent"' in agent_page
    h = next(v for v in real["agent_experiment"]["variants"] if v["name"] == "H")
    assert f"{h['correct']} of {h['answers']}" in agent_page
    assert "/pharmacy/retrieval/</loc>" in (out / "sitemap.xml").read_text(encoding="utf-8")


def test_a_case_with_an_agent_page_and_no_retrieval_page_still_builds(site_root):
    """The two companion pages are independent, except for the paragraphs that link them."""
    shutil.rmtree(site_root / "cases" / "pharmacy" / "retrieval")
    for name in ("page.md", "agent/page.md"):
        path = site_root / "cases" / "pharmacy" / name
        text = path.read_text(encoding="utf-8")
        text = re.sub(r"\n## Its documents, searched \{#retrieval\}\n.*?(?=\n## )", "", text, flags=re.S)
        text = re.sub(r"\n### Looking the documentation up .*?(?=\n### )", "", text, flags=re.S)
        path.write_text(text, encoding="utf-8")
    out = build(site_root)
    assert (out / "pharmacy" / "agent" / "index.html").exists()
    assert not (out / "pharmacy" / "retrieval").exists()


def test_no_typed_numbers_on_the_page():
    text = (REAL / "page.md").read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)  # commands and the configuration snippet
    text = re.sub(r"\{\{.*?\}\}|\{#[a-z0-9-]+\}|`[^`]*`|\]\([^)]*\)", "", text, flags=re.S)
    text = re.sub(r"https://\S+", "", text)
    text = re.sub(r"\bBM25\b", "", text)  # the name of a ranking function, not a result
    assert not re.findall(r"\d+", text), "numbers on the retrieval page must be references to the data, not typed"
