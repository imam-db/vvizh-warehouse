"""Render cases/<slug>/ into static HTML in site/ (ADR 0003, spec §4 and §7).

The page text is in cases/<slug>/page.md: TOML front matter between `+++` lines, then markdown that is first
rendered as a Jinja2 template. Inside it, value(), ratio(), the number format filters and the HTML blocks are available
(architecture(), star_schema(), data_table(), finding()).
Finding charts are read from cases/<slug>/charts.toml. A heading `## Title {#anchor}` gets that anchor as its id.

A case may have companion pages (ADR 0005). cases/<slug>/agent/ holds page.md and data/agent.json and is written to
/<slug>/agent/; its references are in render_agent_body(). cases/<slug>/retrieval/ holds page.md and
data/retrieval.json and is written to /<slug>/retrieval/; its references are in render_retrieval_body().
"""

from __future__ import annotations

import html
import re
import shutil
import tomllib
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markdown_it import MarkdownIt
from markupsafe import Markup

from . import findings, fmt
from .agent import Agent, load_agent, loop_diagram, variant_label
from .data import BuildError, Case, load_case
from .retrieval import AGENT_CAUSES, CAUSES, Retrieval, load_retrieval, pipeline_diagram

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://warehouse.vvizh.com"
HOME_HEADING = "From the database a business runs on, to the warehouse it can ask questions of."
HOME_TEXT = (
    "Data modelling case studies: star schemas built from operational databases, tested, "
    "with the findings they make possible."
)
# Headers for Cloudflare Workers static assets (site/_headers).
HEADERS = """/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: DENY
  Permissions-Policy: camera=(), microphone=(), geolocation=()

/assets/*
  Cache-Control: public, max-age=86400

/*/assets/*
  Cache-Control: public, max-age=86400
"""
HEADING = re.compile(r"^(#{2,4}) (.+?) \{#([a-z0-9-]+)\}[ \t]*$", re.M)  # do not swallow the blank line after it
FACT_TYPES = {
    "transaction": "Transaction",
    "periodic_snapshot": "Periodic snapshot",
    "accumulating_snapshot": "Accumulating snapshot",
    "factless": "Factless",
}


OUTCOMES = {"correct": "Correct", "wrong": "Wrong", "no_answer": "No answer"}


@dataclass
class AgentPage:
    agent: Agent
    front: dict
    body: str  # markdown + Jinja, not rendered yet


@dataclass
class RetrievalPage:
    retrieval: Retrieval
    front: dict
    body: str  # markdown + Jinja, not rendered yet


COMPANION_FRONT = ("title", "summary", "description", "repo_url", "stats")


@dataclass
class Page:
    case: Case
    front: dict
    body: str  # markdown + Jinja, not rendered yet
    charts: dict  # contents of charts.toml (findings.load_config)
    companion: AgentPage | None = None  # the page at /<slug>/agent/, when the case has one
    retrieval: RetrievalPage | None = None  # the page at /<slug>/retrieval/, when the case has one


def split_front_matter(path: Path, required: tuple[str, ...]) -> tuple[dict, str]:
    """The TOML front matter between `+++` lines and the text after it."""
    if not path.exists():
        raise BuildError(f"{path} does not exist")
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\+\+\+\n(.*?)\n\+\+\+\n", text, re.S)
    if not match:
        raise BuildError(f"{path}: must start with TOML front matter between +++ lines")
    try:
        front = tomllib.loads(match.group(1))
    except tomllib.TOMLDecodeError as exc:
        raise BuildError(f"{path}: invalid front matter: {exc}") from exc
    for key in required:
        if key not in front:
            raise BuildError(f"{path}: front matter needs {key!r}")
    return front, text[match.end() :]


def read_page(case_dir: Path, case: Case) -> Page:
    front, body = split_front_matter(case_dir / "page.md", ("summary", "description", "architecture_alt", "stats"))
    charts = findings.load_config(case_dir / "charts.toml")
    companion = None
    if (case_dir / "agent").is_dir():
        agent_front, agent_body = split_front_matter(
            case_dir / "agent" / "page.md", ("title", "summary", "description", "repo_url", "stats")
        )
        companion = AgentPage(agent=load_agent(case_dir / "agent" / "data"), front=agent_front, body=agent_body)
    retrieval = None
    if (case_dir / "retrieval").is_dir():
        r_front, r_body = split_front_matter(case_dir / "retrieval" / "page.md", COMPANION_FRONT)
        retrieval = RetrievalPage(retrieval=load_retrieval(case_dir / "retrieval" / "data"), front=r_front, body=r_body)
    return Page(case=case, front=front, body=body, charts=charts, companion=companion, retrieval=retrieval)


def cross_references(page: Page) -> dict:
    """What one page of a case may quote from the case's other pages, so a link can carry a number by reference."""
    found = {}
    if page.companion:
        found["agent_result"] = page.companion.agent.result
    if page.retrieval:
        found["retrieval_result"] = page.retrieval.retrieval.answers
        found["h_result"] = page.retrieval.retrieval.h
    return found


def load_cases(cases_dir: Path) -> list[Page]:
    pages = []
    for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        case = load_case(case_dir / "data")
        if case.slug != case_dir.name:
            raise BuildError(f"{case_dir}: the folder must be named after the slug {case.slug!r}")
        pages.append(read_page(case_dir, case))
    if not pages:
        raise BuildError(f"no cases in {cases_dir}")
    return pages


def environment(templates: Path) -> Environment:
    env = Environment(
        loader=FileSystemLoader(templates),
        autoescape=select_autoescape(["html"]),
        undefined=StrictUndefined,
        keep_trailing_newline=True,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters.update(fmt.FILTERS)
    env.globals.update(ratio=fmt.ratio, fact_type=lambda key: FACT_TYPES[key], base_url=BASE_URL)
    env.tests["match_numeric"] = is_numeric
    return env


def page_environment(env: Environment) -> Environment:
    """For page.md: `{#anchor}` in a heading is plain text, so Jinja comments use `{##` ... `##}`."""
    return env.overlay(comment_start_string="{##", comment_end_string="##}", autoescape=False)


def markdown() -> MarkdownIt:
    return MarkdownIt("commonmark", {"html": True}).enable("table")


def _block(html_text: str) -> Markup:
    """An HTML block that is safe to insert in markdown: no blank lines, so it stays one HTML block."""
    return Markup("\n".join(line for line in html_text.splitlines() if line.strip()))


NUMERIC = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UBIGINT", "FLOAT", "REAL", "DOUBLE", "DECIMAL")


def is_numeric(kind: str) -> bool:
    return kind.upper().startswith(NUMERIC)


def cell(value: object, kind: str) -> str:
    """Format one data table cell according to its column type."""
    if value is None:
        return "–"
    if isinstance(value, bool):
        return "yes" if value else "no"
    if isinstance(value, int) and is_numeric(kind):
        return fmt.int_(value)
    if isinstance(value, float):
        return fmt.num(value, 2)
    return str(value)


def values(case: Case) -> dict:
    """The value reference functions available in page.md and in the front matter stats (spec §6)."""
    return {
        "case": case.meta,
        "value": case.value,
        "column": case.column,
        "total": case.total,
        "lowest": case.lowest,
        "highest": case.highest,
        "rows": case.rows,
        "count": case.count,
    }


def render_body(env: Environment, page: Page) -> Markup:
    case = page.case

    def architecture() -> Markup:
        return _block(env.get_template("partials/architecture.html").render(page=page))

    def star_schema() -> Markup:
        return _block(env.get_template("partials/star_schema.html").render(case=case))

    def data_table(analysis: str, table: int, caption: str | None = None) -> Markup:
        data = case.table(analysis, table)
        return _block(
            env.get_template("partials/data_table.html").render(
                table=data,
                caption=caption or data["title"],
                cell=cell,
            )
        )

    used: list[str] = []

    def finding(analysis: str) -> Markup:
        if analysis not in case.results:
            raise BuildError(f"finding({analysis!r}): analysis does not exist; existing: {', '.join(case.results)}")
        used.append(analysis)
        result = case.results[analysis]
        return _block(
            env.get_template("partials/finding.html").render(
                charts=findings.charts_for(case, page.charts, analysis),
                result=result,
                sql_url=findings.sql_url(case, analysis),
                cell=cell,
            )
        )

    context = {
        **values(case),
        **cross_references(page),
        "architecture": architecture,
        "finding": finding,
        "star_schema": star_schema,
        "data_table": data_table,
    }
    try:
        text = page_environment(env).from_string(page.body).render(context)
    except BuildError:
        raise
    except Exception as exc:  # Jinja error: show which case it came from
        raise BuildError(f"cases/{case.slug}/page.md: {type(exc).__name__}: {exc}") from exc
    unused = sorted({c["finding"] for c in page.charts["charts"]} - set(used))
    if unused:
        raise BuildError(f"cases/{case.slug}/charts.toml: charts for {', '.join(unused)} without finding() in page.md")

    def heading(match: re.Match) -> str:
        level = len(match.group(1))
        return f'<h{level} id="{match.group(3)}">{html.escape(match.group(2))}</h{level}>'

    return Markup(_markdown_page(HEADING.sub(heading, text)))


def _markdown_page(text: str) -> str:
    rendered = markdown().render(text)
    # Markdown tables (no attributes) are wrapped so they can scroll on narrow screens, like the HTML block tables.
    return rendered.replace("<table>", '<div class="table-wrap">\n<table>').replace("</table>", "</table>\n</div>")


def agent_values(agent: Agent) -> dict:
    """The references available in an agent page's text and front matter stats (docs/specs/agent-page.md §6)."""
    return {
        "agent": agent.data,
        "result": agent.result,
        "questions": agent.questions,
        "corrected": agent.corrected,
        "step_value": agent.step_value,
    }


def agent_cell(value: object) -> str:
    """A value a recorded query returned, shown as the model saw it: no thousands separators, keys stay keys."""
    if value is None:
        return "NULL"
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


LOCAL_ENDPOINT = re.compile(r"^http://(localhost|127\.0\.0\.1)(:\d+)?$")


def demo_settings(raw: object, agent: Agent, where: str) -> dict | None:
    """The live demo's settings from the front matter's [demo] table, checked. None when the page has no demo.

    The form appears only when this table exists, so the page can be published before the service is.
    """
    if raw is None:
        return None
    if not isinstance(raw, dict):
        raise BuildError(f"{where}: front matter 'demo' must be a table")
    endpoint = str(raw.get("endpoint", "")).rstrip("/")
    if not (endpoint.startswith("https://") or LOCAL_ENDPOINT.match(endpoint)):
        raise BuildError(f"{where}: demo.endpoint must be an https:// URL")
    sitekey = raw.get("turnstile_sitekey")
    if not isinstance(sitekey, str) or not sitekey:
        raise BuildError(f"{where}: demo.turnstile_sitekey is missing")
    max_chars = raw.get("max_question_chars")
    if not isinstance(max_chars, int) or max_chars <= 0:
        raise BuildError(f"{where}: demo.max_question_chars must be a positive number")
    # Example questions are taken from recorded runs: development questions that are already on the page.
    examples = list(dict.fromkeys(agent.run(run_id)["question"] for run_id in raw.get("examples", [])))
    return {"endpoint": endpoint, "sitekey": sitekey, "max_chars": max_chars, "examples": examples}


def render_agent_body(env: Environment, page: Page) -> Markup:
    """Render cases/<slug>/agent/page.md. HTML blocks are put in after markdown, so SQL keeps its blank lines."""
    agent = page.companion.agent
    where = f"cases/{page.case.slug}/agent/page.md"
    blocks: list[str] = []
    shown: list[str] = []
    plain = MarkdownIt("commonmark", {"html": False}).enable("table")  # for text from the data: no raw HTML

    def block(template: str, **context) -> str:
        blocks.append(env.get_template(f"partials/{template}.html").render(label=variant_label, **context))
        return f'\n\n<div data-block="{len(blocks) - 1}"></div>\n\n'

    def variants() -> str:
        return block("agent_variants", variants=agent.data["variants"])

    def variant_table(set: str, split: str, caption: str) -> str:  # noqa: A002
        return block("agent_results", cells=agent.cells(set, split), variant=agent.variant, caption=caption)

    def accuracy_chart(set: str, split: str, title: str) -> str:  # noqa: A002
        chart = {"svg": Markup(agent.accuracy_chart(set, split, title)), "title": title}
        blocks.append(
            f'<figure class="chart-figure">\n<div class="chart-scroll">{chart["svg"]}</div>\n'
            f"<figcaption>{html.escape(title)}</figcaption>\n</figure>"
        )
        return f'\n\n<div data-block="{len(blocks) - 1}"></div>\n\n'

    def diagram() -> str:
        blocks.append(f'<figure class="chart-figure">\n<div class="chart-scroll">{loop_diagram()}</div>\n</figure>')
        return f'\n\n<div data-block="{len(blocks) - 1}"></div>\n\n'

    def guards() -> str:
        return block("agent_guards", guards=agent.data["guard_examples"])

    def limits() -> str:
        return "\n".join(f"- {html.escape(limit)}" for limit in agent.data["limits"])

    def run(run_id: str, open: bool = False) -> str:  # noqa: A002
        recorded = agent.run(run_id)
        if run_id in shown:
            raise BuildError(f"{where}: run({run_id!r}) is shown twice")
        shown.append(run_id)
        answer = recorded["answer"]
        # The answer is the model's own markdown. Raw HTML in it is escaped, not passed through.
        answer_html = plain.render(answer["text"]) if answer else ""
        answer_html = answer_html.replace("<table>", '<div class="table-wrap">\n<table>')
        return block(
            "agent_run",
            run=recorded,
            variant=agent.variant(recorded["variant"]),
            outcomes=OUTCOMES,
            inline=lambda text: Markup(plain.renderInline(text)),
            answer_html=Markup(answer_html.replace("</table>", "</table>\n</div>")),
            cell=agent_cell,
            open=open,
        )

    demo_config = demo_settings(page.companion.front.get("demo"), agent, where)

    def demo() -> str:
        if demo_config is None:
            raise BuildError("demo() needs a [demo] table in the front matter; wrap it in {% if demo_enabled %}")
        return block("agent_demo", demo=demo_config)

    context = {
        **cross_references(page),
        **agent_values(agent),
        "demo": demo,
        "demo_enabled": demo_config is not None,
        "case": page.case.meta,
        "variants": variants,
        "variant_table": variant_table,
        "accuracy_chart": accuracy_chart,
        "loop_diagram": diagram,
        "guards": guards,
        "limits": limits,
        "run": run,
    }
    try:
        text = page_environment(env).from_string(page.companion.body).render(context)
    except BuildError as exc:
        raise BuildError(f"{where}: {exc}") from exc
    except Exception as exc:
        raise BuildError(f"{where}: {type(exc).__name__}: {exc}") from exc
    unused = [r["id"] for r in agent.data["recorded_runs"] if r["id"] not in shown]
    if unused:
        raise BuildError(f"{where}: recorded runs without run() on the page: {', '.join(unused)}")

    def heading(match: re.Match) -> str:
        level = len(match.group(1))
        return f'<h{level} id="{match.group(3)}">{html.escape(match.group(2))}</h{level}>'

    rendered = _markdown_page(HEADING.sub(heading, text))
    return Markup(re.sub(r'<div data-block="(\d+)"></div>', lambda m: blocks[int(m.group(1))], rendered))


def expect(value, expected) -> str:
    """Nothing, when the data says what a sentence on the page assumes; otherwise the build fails."""
    if value != expected:
        raise BuildError(f"the page text assumes {expected!r} where the data gives {value!r}")
    return ""


def retrieval_values(retrieval: Retrieval) -> dict:
    """The references available in a retrieval page's text and stats (docs/specs/retrieval-page.md §6)."""
    return {
        "ret": retrieval.data,
        "expect": expect,
        "corpus": retrieval.data["corpus"],
        "experiment": retrieval.data["agent_experiment"],
        "answers": retrieval.answers,
        "retrieval": retrieval.retrieval,
        "input_ratio": retrieval.input_ratio,
        "questions": retrieval.questions,
        "declined_without_answer": retrieval.declined_without_answer,
        "h": retrieval.h,
        "misses": retrieval.misses,
    }


def example_badge(example: dict) -> str:
    """What the badge of a recorded example says: the score, and whether the model declined."""
    if example["outcome"] == "correct":
        return "Correct refusal" if example["declined"] else "Correct"
    return "Declined, scored wrong" if example["declined"] else "Wrong"


def render_retrieval_body(env: Environment, page: Page) -> Markup:
    """Render cases/<slug>/retrieval/page.md. HTML blocks are put in after markdown, so excerpts keep their lines."""
    retrieval = page.retrieval.retrieval
    data = retrieval.data
    where = f"cases/{page.case.slug}/retrieval/page.md"
    blocks: list[str] = []
    shown: list[str] = []
    plain = MarkdownIt("commonmark", {"html": False}).enable("table")  # for text from the data: no raw HTML

    def put(html_text: str) -> str:
        blocks.append(html_text)
        return f'\n\n<div data-block="{len(blocks) - 1}"></div>\n\n'

    def block(template: str, **context) -> str:
        return put(env.get_template(f"partials/{template}.html").render(**context))

    def figure(svg: str, caption: str | None = None) -> str:
        figcaption = f"<figcaption>{html.escape(caption)}</figcaption>\n" if caption else ""
        return put(f'<figure class="chart-figure">\n<div class="chart-scroll">{svg}</div>\n{figcaption}</figure>')

    def answers_chart(split: str, title: str) -> str:
        return figure(retrieval.answers_chart(split, title), title)

    def split_chart(title: str) -> str:
        return figure(retrieval.split_chart(title), title)

    def diagram() -> str:
        return figure(pipeline_diagram())

    def answers_table(split: str, caption: str) -> str:
        return block("retrieval_answers", cells=retrieval.answer_cells(split), caption=caption)

    def retrieval_table(split: str, caption: str) -> str:
        return block("retrieval_recall", cells=retrieval.retrieval_cells(split), caption=caption, k=data["k"])

    def corpus_table(caption: str) -> str:
        return block("retrieval_corpus", corpus=data["corpus"], caption=caption)

    def h_table(caption: str) -> str:
        return block("retrieval_h", experiment=data["agent_experiment"], caption=caption)

    def h_causes() -> str:
        return block("retrieval_causes", causes=data["agent_experiment"]["failure_causes"], labels=AGENT_CAUSES)

    def miss_table(variant: str, caption: str) -> str:
        return block("retrieval_misses", misses=retrieval.misses(variant), labels=CAUSES, caption=caption)

    def tools() -> str:
        return block("retrieval_tools", mcp=data["mcp"])

    def session() -> str:
        return block("retrieval_session", mcp=data["mcp"])

    def limits() -> str:
        return "\n".join(f"- {html.escape(limit)}" for limit in data["limits"])

    def example(example_id: str, open: bool = False) -> str:  # noqa: A002
        recorded = retrieval.example(example_id)
        if example_id in shown:
            raise BuildError(f"{where}: example({example_id!r}) is shown twice")
        shown.append(example_id)
        # The answer is the model's own markdown. Raw HTML in it is escaped, not passed through.
        return block(
            "retrieval_example",
            ex=recorded,
            variant=retrieval.variant(recorded["variant"]),
            badge=example_badge(recorded),
            answer_html=Markup(plain.render(recorded["answer"])),
            open=open,
        )

    context = {
        **cross_references(page),
        **retrieval_values(retrieval),
        "case": page.case.meta,
        "answers_chart": answers_chart,
        "split_chart": split_chart,
        "pipeline_diagram": diagram,
        "answers_table": answers_table,
        "retrieval_table": retrieval_table,
        "corpus_table": corpus_table,
        "h_table": h_table,
        "h_causes": h_causes,
        "miss_table": miss_table,
        "tools": tools,
        "session": session,
        "limits": limits,
        "example": example,
    }
    try:
        text = page_environment(env).from_string(page.retrieval.body).render(context)
    except BuildError as exc:
        raise BuildError(f"{where}: {exc}") from exc
    except Exception as exc:
        raise BuildError(f"{where}: {type(exc).__name__}: {exc}") from exc
    unused = [e["id"] for e in data["examples"] if e["id"] not in shown]
    if unused:
        raise BuildError(f"{where}: examples without example() on the page: {', '.join(unused)}")

    def heading(match: re.Match) -> str:
        level = len(match.group(1))
        return f'<h{level} id="{match.group(3)}">{html.escape(match.group(2))}</h{level}>'

    rendered = _markdown_page(HEADING.sub(heading, text))
    return Markup(re.sub(r'<div data-block="(\d+)"></div>', lambda m: blocks[int(m.group(1))], rendered))


def _stats(env: Environment, front: dict, context: dict) -> list[dict]:
    stats = []
    for stat in front["stats"]:
        rendered = {key: page_environment(env).from_string(stat[key]).render(context) for key in ("label", "value")}
        stats.append(rendered)
    return stats


def render_stats(env: Environment, page: Page) -> list[dict]:
    """The label and value of a front matter stat are small Jinja templates, e.g. `{{ count('fact') }} facts`."""
    return _stats(env, page.front, values(page.case))


def render_agent_stats(env: Environment, page: Page) -> list[dict]:
    return _stats(env, page.companion.front, agent_values(page.companion.agent))


def render_retrieval_stats(env: Environment, page: Page) -> list[dict]:
    return _stats(env, page.retrieval.front, retrieval_values(page.retrieval.retrieval))


def og_pages(root: Path = ROOT) -> dict[str, str]:
    """HTML 1200×630 for the link preview images, per file name in static/og/ (see scripts/og_image.py)."""
    env = environment(root / "templates")
    template = env.get_template("og.html")
    pages = {"home": template.render(heading=HOME_HEADING, text=HOME_TEXT, stats=[])}
    for page in load_cases(root / "cases"):
        stats = render_stats(env, page)[:3]
        pages[page.case.slug] = template.render(
            heading=page.case.meta["title"],
            text=page.front["description"].removeprefix(f"{page.case.meta['title']}: "),
            stats=stats,
        )
        if page.companion:
            pages[f"{page.case.slug}-agent"] = template.render(
                heading=page.companion.front["title"],
                text=page.companion.front["description"],
                stats=render_agent_stats(env, page)[:3],
            )
        if page.retrieval:
            pages[f"{page.case.slug}-retrieval"] = template.render(
                heading=page.retrieval.front["title"],
                text=page.retrieval.front["description"],
                stats=render_retrieval_stats(env, page)[:3],
            )
    return pages


def og_image(root: Path, name: str) -> str | None:
    """Absolute URL of the preview image if it has been made (static/og/<name>.png), otherwise None."""
    return f"{BASE_URL}/assets/og/{name}.png" if (root / "static" / "og" / f"{name}.png").exists() else None


def build(root: Path = ROOT, out: Path | None = None) -> Path:
    """Build the whole site from root/cases into out (default root/site), replacing its contents."""
    out = out or root / "site"
    pages = load_cases(root / "cases")
    env = environment(root / "templates")

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(root / "static", out / "assets")

    cards = []
    urls = ["/", *(f"/{page.case.slug}/" for page in pages)]
    for page in pages:
        stats = render_stats(env, page)
        case_out = out / page.case.slug
        (case_out / "assets").mkdir(parents=True)
        for asset in page.case.meta["assets"]:
            shutil.copyfile(page.case.path / "assets" / asset, case_out / "assets" / asset)
        write(
            case_out / "index.html",
            env.get_template("case.html").render(
                page=page,
                case=page.case.meta,
                source=page.case.source,
                stats=stats,
                body=render_body(env, page),
                path=f"/{page.case.slug}/",
                og_image=og_image(root, page.case.slug),
            ),
        )
        companions = []
        if page.companion:
            path = f"/{page.case.slug}/agent/"
            write(
                case_out / "agent" / "index.html",
                env.get_template("agent.html").render(
                    page=page.companion,
                    case=page.case.meta,
                    agent=page.companion.agent.data,
                    source=page.companion.agent.source,
                    repo_url=page.companion.front["repo_url"],
                    stats=render_agent_stats(env, page),
                    body=render_agent_body(env, page),
                    path=path,
                    og_image=og_image(root, f"{page.case.slug}-agent"),
                ),
            )
            companions.append({"path": path, "title": page.companion.front.get("link", page.companion.front["title"])})
            urls.append(path)
        if page.retrieval:
            path = f"/{page.case.slug}/retrieval/"
            front = page.retrieval.front
            write(
                case_out / "retrieval" / "index.html",
                env.get_template("retrieval.html").render(
                    page=page.retrieval,
                    case=page.case.meta,
                    ret=page.retrieval.retrieval.data,
                    source=page.retrieval.retrieval.source,
                    repo_url=front["repo_url"],
                    has_agent=page.companion is not None,
                    stats=render_retrieval_stats(env, page),
                    body=render_retrieval_body(env, page),
                    path=path,
                    og_image=og_image(root, f"{page.case.slug}-retrieval"),
                ),
            )
            companions.append({"path": path, "title": front.get("link", front["title"])})
            urls.append(path)
        cards.append({"page": page, "case": page.case.meta, "stats": stats[:3], "companions": companions})

    home = {"heading": HOME_HEADING, "text": HOME_TEXT}
    write(
        out / "index.html",
        env.get_template("home.html").render(cards=cards, path="/", og_image=og_image(root, "home"), **home),
    )
    write(out / "404.html", env.get_template("404.html").render(path="/404.html", og_image=None))
    write(out / "sitemap.xml", sitemap(urls))
    write(out / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml")
    write(out / "_headers", HEADERS)
    return out


def sitemap(urls: list[str]) -> str:
    """A sitemap without lastmod, so the build stays deterministic."""
    entries = "\n".join(f"  <url><loc>{BASE_URL}{url}</loc></url>" for url in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>"
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")
