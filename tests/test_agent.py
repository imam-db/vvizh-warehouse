"""The agent page (docs/specs/agent-page.md §9): contract, references, rendering, and no typed numbers."""

import copy
import json
import re
import shutil
from pathlib import Path

import pytest

from warehouse_site.agent import load_agent, loop_diagram, variant_label
from warehouse_site.data import BuildError
from warehouse_site.render import build

ROOT = Path(__file__).resolve().parents[1]
REAL = ROOT / "cases" / "pharmacy" / "agent"


def cell(variant: str, correct: list[int], **extra) -> dict:
    return {
        "set": "hard",
        "split": "test",
        "variant": variant,
        "questions": 2,
        "runs": 2,
        "correct_per_run_as_scored": correct,
        "correct_per_run": correct,
        "answers": 4,
        "correct": sum(correct),
        "accuracy": sum(correct) / 4,
        "by_category": {"join": {"total": 4, "correct": sum(correct)}},
        "business_term": {"total": 0, "correct": 0},
        "failures": {"hard-join-01": 1} if sum(correct) < 4 else {},
        "stop_reasons": {"answered": 4},
        "mean_tool_calls": 3.5,
        "mean_tokens_per_question": 12345,
        "latency_p50_seconds": 9.25,
        "reports": ["r1.json", "r2.json"],
        **extra,
    }


SAMPLE = {
    "schema_version": "1.0",
    "evaluated_on": "2026-12-21",
    "models": ["sample-model"],
    "temperature": 0,
    "warehouse_commit": "e323dbe",
    "max_tool_calls": 8,
    "question_sets": {"main": {"questions": 5, "dev": 3, "test": 2}, "hard": {"questions": 4, "dev": 2, "test": 2}},
    "variants": [
        {"name": "F", "description": "Baseline.", "documentation": True, "domain_notes": False, "describe_table": True},
        {
            "name": "D",
            "description": "With notes.",
            "documentation": True,
            "domain_notes": True,
            "describe_table": True,
        },
    ],
    "results": [cell("F", [1, 2]), cell("D", [2, 2])],
    "corrections": [{"question_id": "hard-join-01", "report": "r1.json", "reason": "Gold answer too strict."}],
    "recorded_runs": [
        {
            "id": "error-then-rows",
            "title": "An error, then rows",
            "why": "Shows both kinds of step.",
            "variant": "D",
            "outcome": "correct",
            "question": "Which branches sold <most> & least?",
            "category": "join",
            "steps": [
                {"tool": "list_tables", "summary": "12 tables"},
                {"tool": "describe_table", "table": "dim_branch", "summary": "9 columns", "description": "Branches."},
                {
                    "tool": "run_sql",
                    "sql": "select a\n\nfrom t where x < 1 and y = 'q'",
                    "error": 'Binder Error: <a> & "b"',
                },
                {
                    "tool": "run_sql",
                    "sql": "select code, n from t",
                    "columns": ["code", "n"],
                    "rows": [["JKT-01", 20251231], [None, True]],
                    "row_count": 7,
                },
            ],
            "stop_reason": "answered",
            "answer": {
                "text": "**JKT-01** leads. <script>alert(1)</script>",
                "sql": "select code from t",
                "assumptions": ["Voided lines excluded"],
                "cannot_answer": False,
            },
            "usage": {"input_tokens": 1000, "output_tokens": 234, "cached_tokens": 0},
            "seconds": 4.5,
        },
        {
            "id": "gave-up",
            "title": "Out of steps",
            "why": "No answer at all.",
            "variant": "F",
            "outcome": "no_answer",
            "question": "Something hard?",
            "category": "scd2",
            "steps": [],
            "stop_reason": "step_cap",
            "answer": None,
            "usage": {"input_tokens": 10, "output_tokens": 5, "cached_tokens": 0},
            "seconds": 1.0,
        },
    ],
    "guard_examples": [{"label": "A write", "sql": "delete from t where a < 1", "message": "Only SELECT is allowed."}],
    "limits": ["One model & one provider."],
}

PAGE = """+++
title = "Sample agent"
summary = "A sample."
description = "A sample agent page."
repo_url = "https://github.com/example/agent"

[[stats]]
label = "Questions"
value = "{{ questions() }}"
+++

## Results {#results}

Best: {{ result("D").accuracy_pct | pct(0) }}, {{ result("F").correct }} of {{ result("F").answers }} for the baseline.
{{ questions(set="hard", split="test") }} held out, {{ corrected() }} corrected,
key {{ step_value("error-then-rows", step=4, col="n") }}.

{{ variants() }}

{{ accuracy_chart("hard", "test", title="Notes help") }}

{{ variant_table("hard", "test", caption="Sample results") }}

{{ guards() }}

{{ run("error-then-rows", open=True) }}

{{ run("gave-up") }}

{{ limits() }}
"""


def write_sample(root: Path, data: dict = SAMPLE, page: str = PAGE) -> Path:
    """Replace the Pharmacy agent page in a copy of the site with the sample data and text."""
    target = root / "cases" / "pharmacy" / "agent"
    shutil.rmtree(target)
    (target / "data").mkdir(parents=True)
    (target / "data" / "agent.json").write_text(json.dumps(data), encoding="utf-8")
    (target / "page.md").write_text(page, encoding="utf-8")
    return target


def load(tmp_path: Path, data: dict):
    (tmp_path / "agent.json").write_text(json.dumps(data), encoding="utf-8")
    return load_agent(tmp_path)


def changed(**changes) -> dict:
    return {**copy.deepcopy(SAMPLE), **changes}


def test_committed_agent_data_passes_the_contract():
    agent = load_agent(REAL / "data")
    assert agent.source["commit"] and agent.source["repo"].startswith("https://github.com/")
    assert agent.result("D")["answers"] == agent.questions(set="hard", split="test") * agent.result("D")["runs"]


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (lambda d: d.pop("limits"), "'limits' is a required property"),
        (lambda d: d.update(extra=1), "extra"),
        (lambda d: d.update(schema_version="2.0"), "schema_version '2.0' is not supported"),
        (lambda d: d["recorded_runs"][0].update(outcome="maybe"), "recorded_runs/0/outcome"),
        (lambda d: d["results"][0].update(correct=4), "the runs add up to 3"),
        (lambda d: d["results"][0].update(variant="Z"), "variant is not in `variants`"),
        (lambda d: d["results"].append(d["results"][0]), "appears twice"),
        (lambda d: d["recorded_runs"][0]["steps"][3]["rows"].append(["only one"]), "does not have 2 columns"),
    ],
)
def test_broken_data_is_rejected_with_a_clear_message(tmp_path, change, message):
    data = copy.deepcopy(SAMPLE)
    change(data)
    with pytest.raises(BuildError, match=re.escape(message)):
        load(tmp_path, data)


def test_references(tmp_path):
    agent = load(tmp_path, SAMPLE)
    assert agent.result("F")["accuracy_pct"] == 75
    assert agent.questions() == 9 and agent.questions(split="test") == 4 and agent.questions(set="main") == 5
    assert agent.corrected() == 1
    assert agent.step_value("error-then-rows", step=4, col="code") == "JKT-01"
    for call, message in [
        (lambda: agent.result("Z"), "matches 0 result cells"),
        (lambda: agent.result("F", split="dev"), "matches 0 result cells"),
        (lambda: agent.questions(set="easy"), "no such question set"),
        (lambda: agent.run("missing"), "no such recorded run"),
        (lambda: agent.step_value("error-then-rows", step=3, col="n"), "column does not exist"),
        (lambda: agent.step_value("error-then-rows", step=4, col="code", row=2), "the value is null"),
        (lambda: agent.step_value("error-then-rows", step=9, col="n"), "step does not exist"),
    ]:
        with pytest.raises(BuildError, match=message):
            call()


def test_variant_labels_are_distinct():
    flags = [(d, n, t) for d in (True, False) for n in (True, False) for t in (True,)] + [(True, True, False)]
    labels = {variant_label({"documentation": d, "domain_notes": n, "describe_table": t}) for d, n, t in flags}
    assert len(labels) == 5


def test_sample_page_renders_runs_escaped(site_root):
    write_sample(site_root)
    page = (build(site_root) / "pharmacy" / "agent" / "index.html").read_text(encoding="utf-8")
    assert "Best: 100%, 3 of 4 for the baseline." in page
    assert "2 held out, 1 corrected,\nkey 20251231." in page
    assert '<section class="run" id="run-error-then-rows">' in page and "<details open>" in page
    assert "Which branches sold &lt;most&gt; &amp; least?" in page
    assert "select a\n\nfrom t where x &lt; 1 and y = &#39;q&#39;" in page  # the blank line in the SQL survives
    assert "Binder Error: &lt;a&gt; &amp; &#34;b&#34;" in page
    assert "<td>20251231</td>" in page and "<td>NULL</td><td>true</td>" in page  # keys are not given separators
    assert "Showing 2 of 7 rows." in page
    assert "<strong>JKT-01</strong> leads." in page and "<script>" not in page  # markdown yes, raw HTML no
    assert (
        '<span class="badge badge-off">No answer</span>' in page
        and '<span class="badge badge-on">Correct</span>' in page
    )
    assert "<li>One model &amp; one provider.</li>" in page
    assert "data-block" not in page and "{{" not in page
    assert "100%" in page and "75%" in page  # the chart and the table
    home = (site_root / "site" / "index.html").read_text(encoding="utf-8")
    assert '<a class="more" href="/pharmacy/agent/">Sample agent' in home
    assert "<loc>https://warehouse.vvizh.com/pharmacy/agent/</loc>" in (site_root / "site" / "sitemap.xml").read_text()


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('result("D")', 'result("Z")', "matches 0 result cells"),
        ('{{ run("gave-up") }}', "", "recorded runs without run\\(\\) on the page: gave-up"),
        ('{{ run("gave-up") }}', '{{ run("nope") }}', "no such recorded run"),
        ('{{ run("gave-up") }}', '{{ run("gave-up") }}{{ run("gave-up") }}', "shown twice"),
        ("{{ corrected() }}", "{{ agent.cost }}", "UndefinedError"),
    ],
)
def test_broken_reference_fails_the_build(site_root, old, new, message):
    assert old in PAGE
    write_sample(site_root, page=PAGE.replace(old, new))
    with pytest.raises(BuildError, match=message):
        build(site_root)


def test_case_without_an_agent_page_still_builds(site_root):
    shutil.rmtree(site_root / "cases" / "pharmacy" / "agent")
    page = site_root / "cases" / "pharmacy" / "page.md"
    text = page.read_text(encoding="utf-8")
    start, end = text.index("## An agent that queries it"), text.index("## Run it yourself")
    page.write_text(text[:start] + text[end:], encoding="utf-8")
    out = build(site_root)
    assert not (out / "pharmacy" / "agent").exists()
    assert "/pharmacy/agent/" not in (out / "index.html").read_text(encoding="utf-8")


def test_loop_diagram_is_valid_svg():
    import xml.etree.ElementTree as ET

    root = ET.fromstring(loop_diagram())
    assert root.find("{http://www.w3.org/2000/svg}title") is not None
    assert loop_diagram() == loop_diagram()


def test_real_page_shows_every_recorded_run_and_no_typed_numbers(site_root):
    agent = load_agent(REAL / "data")
    page = (build(site_root) / "pharmacy" / "agent" / "index.html").read_text(encoding="utf-8")
    for run in agent.data["recorded_runs"]:
        assert f'id="run-{run["id"]}"' in page
    assert page.count("<details open>") == 1  # recorded runs are closed, except the first

    text = (REAL / "page.md").read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)  # commands
    # The [demo] table is settings for the form (an address, a key, a length), not text a visitor reads as a result.
    text = re.sub(r"^\[demo\]\n.*?(?=^\+\+\+$)", "", text, flags=re.S | re.M)
    text = re.sub(
        r"\{\{.*?\}\}|\{#[a-z0-9-]+\}|`[^`]*`|\]\([^)]*\)", "", text, flags=re.S
    )  # references, anchors, code, links
    text = re.sub(r"https://\S+", "", text)
    text = re.sub(r"^\d+\. ", "", text, flags=re.M)  # ordered list markers
    assert not re.findall(r"\d+", text), "numbers on the agent page must be references to the data, not typed"


# --- the live demo form (ADR 0006) ---

DEMO_FRONT = """
[demo]
endpoint = "https://demo.example.dev/"
turnstile_sitekey = "0xSITEKEY"
max_question_chars = 300
examples = ["error-then-rows", "gave-up", "error-then-rows"]
+++"""
DEMO_PAGE = PAGE.replace(
    "\n+++\n\n## Results", DEMO_FRONT + "\n\n{% if demo_enabled %}\n{{ demo() }}\n{% endif %}\n\n## Results", 1
)


def agent_html(root: Path) -> str:
    return (build(root) / "pharmacy" / "agent" / "index.html").read_text(encoding="utf-8")


def test_without_demo_settings_the_page_has_no_form_and_no_script(site_root):
    write_sample(
        site_root, page=PAGE.replace("## Results", "{% if demo_enabled %}{{ demo() }}{% endif %}\n\n## Results", 1)
    )
    page = agent_html(site_root)
    assert 'id="demo"' not in page and "<script" not in page


def test_demo_form_is_rendered_from_the_settings(site_root):
    write_sample(site_root, page=DEMO_PAGE)
    page = agent_html(site_root)
    assert 'id="demo" data-endpoint="https://demo.example.dev" data-sitekey="0xSITEKEY"' in page  # no trailing slash
    assert 'maxlength="300"' in page
    assert page.count('<script src="/assets/agent-demo.js" defer></script>') == 1
    assert "<noscript>" in page
    # Examples are the questions of recorded runs, each once, escaped.
    assert page.count('data-demo="example"') == 2
    assert '<button type="button" data-demo="example">Which branches sold &lt;most&gt; &amp; least?</button>' in page
    assert (site_root / "site" / "assets" / "agent-demo.js").is_file()


@pytest.mark.parametrize(
    ("old", "new", "message"),
    [
        ('"https://demo.example.dev/"', '"http://demo.example.dev"', "demo.endpoint must be an https:// URL"),
        ('"https://demo.example.dev/"', '"javascript:alert(1)"', "demo.endpoint must be an https:// URL"),
        ('turnstile_sitekey = "0xSITEKEY"', 'turnstile_sitekey = ""', "demo.turnstile_sitekey is missing"),
        (
            "max_question_chars = 300",
            'max_question_chars = "many"',
            "demo.max_question_chars must be a positive number",
        ),
        ('"gave-up"', '"no-such-run"', "no-such-run"),
    ],
)
def test_bad_demo_settings_fail_the_build(site_root, old, new, message):
    write_sample(site_root, page=DEMO_PAGE.replace(old, new))
    with pytest.raises(BuildError, match=re.escape(message)):
        build(site_root)


def test_a_local_endpoint_is_allowed_for_development(site_root):
    write_sample(site_root, page=DEMO_PAGE.replace("https://demo.example.dev/", "http://127.0.0.1:8792"))
    assert 'data-endpoint="http://127.0.0.1:8792"' in agent_html(site_root)


def test_demo_without_settings_is_a_build_error(site_root):
    write_sample(site_root, page=PAGE.replace("## Results", "{{ demo() }}\n\n## Results", 1))
    with pytest.raises(BuildError, match="needs a \\[demo\\] table"):
        build(site_root)


def test_the_script_never_writes_html():
    script = (ROOT / "static" / "agent-demo.js").read_text(encoding="utf-8")
    for unsafe in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert unsafe not in script
