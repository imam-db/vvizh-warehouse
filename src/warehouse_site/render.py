"""Render cases/<slug>/ menjadi HTML statis di site/ (ADR 0003, spesifikasi §4 dan §7).

Teks halaman ada di cases/<slug>/page.md: front matter TOML di antara baris `+++`, lalu markdown yang lebih dulu
dirender sebagai templat Jinja2. Di dalamnya tersedia value(), ratio(), filter format angka, dan potongan HTML
(architecture(), star_schema(), data_table(), finding()).
Grafik temuan dibaca dari cases/<slug>/charts.toml. Heading `## Judul {#anchor}` mendapat id anchor itu.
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
from .data import BuildError, Case, load_case

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://warehouse.vvizh.com"
HOME_HEADING = "From the database a business runs on, to the warehouse it can ask questions of."
HOME_TEXT = (
    "Data modelling case studies: star schemas built from operational databases, tested, "
    "with the findings they make possible."
)
# Header untuk Cloudflare Workers static assets (site/_headers).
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
HEADING = re.compile(r"^(#{2,4}) (.+?) \{#([a-z0-9-]+)\}[ \t]*$", re.M)  # jangan makan baris kosong sesudahnya
FACT_TYPES = {
    "transaction": "Transaction",
    "periodic_snapshot": "Periodic snapshot",
    "accumulating_snapshot": "Accumulating snapshot",
    "factless": "Factless",
}


@dataclass
class Page:
    case: Case
    front: dict
    body: str  # markdown + Jinja, belum dirender
    charts: dict  # isi charts.toml (findings.load_config)


def read_page(case_dir: Path, case: Case) -> Page:
    path = case_dir / "page.md"
    if not path.exists():
        raise BuildError(f"{path} tidak ada")
    text = path.read_text(encoding="utf-8")
    match = re.match(r"\+\+\+\n(.*?)\n\+\+\+\n", text, re.S)
    if not match:
        raise BuildError(f"{path}: harus diawali front matter TOML di antara baris +++")
    try:
        front = tomllib.loads(match.group(1))
    except tomllib.TOMLDecodeError as exc:
        raise BuildError(f"{path}: front matter tidak valid: {exc}") from exc
    for key in ("summary", "description", "architecture_alt", "stats"):
        if key not in front:
            raise BuildError(f"{path}: front matter butuh {key!r}")
    charts = findings.load_config(case_dir / "charts.toml")
    return Page(case=case, front=front, body=text[match.end() :], charts=charts)


def load_cases(cases_dir: Path) -> list[Page]:
    pages = []
    for case_dir in sorted(p for p in cases_dir.iterdir() if p.is_dir()):
        case = load_case(case_dir / "data")
        if case.slug != case_dir.name:
            raise BuildError(f"{case_dir}: folder harus bernama sesuai slug {case.slug!r}")
        pages.append(read_page(case_dir, case))
    if not pages:
        raise BuildError(f"tidak ada kasus di {cases_dir}")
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
    """Untuk page.md: `{#anchor}` di heading adalah teks biasa, jadi komentar Jinja memakai `{##` ... `##}`."""
    return env.overlay(comment_start_string="{##", comment_end_string="##}", autoescape=False)


def markdown() -> MarkdownIt:
    return MarkdownIt("commonmark", {"html": True}).enable("table")


def _block(html_text: str) -> Markup:
    """Potongan HTML yang aman disisipkan di markdown: tanpa baris kosong, supaya tetap satu blok HTML."""
    return Markup("\n".join(line for line in html_text.splitlines() if line.strip()))


NUMERIC = ("TINYINT", "SMALLINT", "INTEGER", "BIGINT", "HUGEINT", "UBIGINT", "FLOAT", "REAL", "DOUBLE", "DECIMAL")


def is_numeric(kind: str) -> bool:
    return kind.upper().startswith(NUMERIC)


def cell(value: object, kind: str) -> str:
    """Format satu sel tabel data menurut tipe kolomnya."""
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
    """Fungsi rujukan nilai yang tersedia di page.md dan di statistik front matter (spesifikasi §6)."""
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
            raise BuildError(f"finding({analysis!r}): analisis tidak ada; yang ada: {', '.join(case.results)}")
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
        "architecture": architecture,
        "finding": finding,
        "star_schema": star_schema,
        "data_table": data_table,
    }
    try:
        text = page_environment(env).from_string(page.body).render(context)
    except BuildError:
        raise
    except Exception as exc:  # galat Jinja: tunjukkan kasusnya
        raise BuildError(f"cases/{case.slug}/page.md: {type(exc).__name__}: {exc}") from exc
    unused = sorted({c["finding"] for c in page.charts["charts"]} - set(used))
    if unused:
        raise BuildError(f"cases/{case.slug}/charts.toml: grafik untuk {', '.join(unused)} tanpa finding() di page.md")

    def heading(match: re.Match) -> str:
        level = len(match.group(1))
        return f'<h{level} id="{match.group(3)}">{html.escape(match.group(2))}</h{level}>'

    rendered = markdown().render(HEADING.sub(heading, text))
    # Tabel dari markdown (tanpa atribut) dibungkus supaya bisa digulir di layar sempit, seperti tabel potongan HTML.
    rendered = rendered.replace("<table>", '<div class="table-wrap">\n<table>').replace("</table>", "</table>\n</div>")
    return Markup(rendered)


def render_stats(env: Environment, page: Page) -> list[dict]:
    """Label dan nilai statistik di front matter adalah templat Jinja kecil, mis. `{{ count('fact') }} facts`."""
    context = values(page.case)
    stats = []
    for stat in page.front["stats"]:
        rendered = {key: page_environment(env).from_string(stat[key]).render(context) for key in ("label", "value")}
        stats.append(rendered)
    return stats


def og_pages(root: Path = ROOT) -> dict[str, str]:
    """HTML 1200×630 untuk gambar pratinjau tautan, per nama file di static/og/ (lihat scripts/og_image.py)."""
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
    return pages


def og_image(root: Path, name: str) -> str | None:
    """URL absolut gambar pratinjau bila sudah dibuat (static/og/<name>.png), selain itu None."""
    return f"{BASE_URL}/assets/og/{name}.png" if (root / "static" / "og" / f"{name}.png").exists() else None


def build(root: Path = ROOT, out: Path | None = None) -> Path:
    """Bangun seluruh situs dari root/cases ke out (bawaan root/site), menggantikan isinya."""
    out = out or root / "site"
    pages = load_cases(root / "cases")
    env = environment(root / "templates")

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(root / "static", out / "assets")

    cards = []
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
        cards.append({"page": page, "case": page.case.meta, "stats": stats[:3]})

    home = {"heading": HOME_HEADING, "text": HOME_TEXT}
    write(
        out / "index.html",
        env.get_template("home.html").render(cards=cards, path="/", og_image=og_image(root, "home"), **home),
    )
    write(out / "404.html", env.get_template("404.html").render(path="/404.html", og_image=None))
    urls = ["/", *(f"/{page.case.slug}/" for page in pages)]
    write(out / "sitemap.xml", sitemap(urls))
    write(out / "robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {BASE_URL}/sitemap.xml")
    write(out / "_headers", HEADERS)
    return out


def sitemap(urls: list[str]) -> str:
    """Sitemap tanpa lastmod, supaya build tetap deterministik."""
    entries = "\n".join(f"  <url><loc>{BASE_URL}{url}</loc></url>" for url in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n</urlset>"
    )


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8", newline="\n")
