"""Charts per finding from cases/<slug>/charts.toml (spec §7.2).

File format:

    [labels]                      # translations of data labels to English, applied to all charts of the case
    "Vitamin & Suplemen" = "Vitamins & supplements"

    [[charts]]
    finding = "02"                # analysis id
    table = 1                     # table number n in the analysis result
    type = "bars"                 # bars | paired_bars | dumbbell | heatmap | lines
    title = "..."                 # the finding sentence
    label = "supplier"            # label column (bars, paired_bars, dumbbell, heatmap) or x axis (lines)
    values = ["kerugian_per_pembelian_pct"]
    format = "pct"                # see FORMATS
    # optional: series (series names), columns (heatmap column titles), highlight, sort ("desc"/"asc"), x_format,
    #           scale = "independent" (paired_bars: each series is scaled on its own; say so in the title)
"""

from __future__ import annotations

import tomllib
from collections.abc import Callable
from pathlib import Path

from markupsafe import Markup

from . import charts, fmt
from .data import BuildError, Case

FORMATS: dict[str, Callable[[float], str]] = {
    "pct": lambda v: fmt.pct(v, 1),
    "num": lambda v: fmt.num(v, 1),
    "num2": lambda v: fmt.num(v, 2),
    "pct2": lambda v: fmt.pct(v, 2),
    "int": fmt.int_,
    "days": lambda v: f"{fmt.num(v, 1)} d",
    "idr": lambda v: fmt.idr(v, 1),
    "idr_million": lambda v: fmt.idr(v * 1_000_000, 1),
    "idr_thousand": lambda v: fmt.idr(v * 1_000, 0),
}
TYPES = {"bars", "paired_bars", "dumbbell", "heatmap", "lines"}
VALUE_COUNT = {"bars": 1, "paired_bars": 2, "dumbbell": 2}


def load_config(path: Path) -> dict:
    if not path.exists():
        return {"labels": {}, "charts": []}
    try:
        config = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise BuildError(f"{path}: invalid TOML: {exc}") from exc
    config.setdefault("labels", {})
    config.setdefault("charts", [])
    for n, chart in enumerate(config["charts"], start=1):
        where = f"{path} chart {n}"
        for key in ("finding", "table", "type", "title", "label", "values", "format"):
            if key not in chart:
                raise BuildError(f"{where}: needs {key!r}")
        if chart["type"] not in TYPES:
            raise BuildError(f"{where}: type {chart['type']!r} is not recognised ({', '.join(sorted(TYPES))})")
        if chart["format"] not in FORMATS:
            raise BuildError(f"{where}: format {chart['format']!r} is not recognised ({', '.join(FORMATS)})")
        expected = VALUE_COUNT.get(chart["type"])
        if expected and len(chart["values"]) != expected:
            raise BuildError(f"{where}: {chart['type']} needs {expected} columns in values")
    return config


def _columns(case: Case, chart: dict) -> tuple[list[str], list[list]]:
    table = case.table(chart["finding"], chart["table"])
    names = [c["name"] for c in table["columns"]]
    for name in [chart["label"], *chart["values"]]:
        if name not in names:
            raise BuildError(
                f"charts.toml {chart['finding']}/{chart['table']}: column {name!r} does not exist; existing columns: "
                + ", ".join(names)
            )
    return names, table["rows"]


def render_chart(case: Case, chart: dict, labels: dict[str, str]) -> Markup:
    names, rows = _columns(case, chart)
    label_at = names.index(chart["label"])
    value_at = [names.index(v) for v in chart["values"]]
    if chart.get("sort") in ("desc", "asc"):
        rows = sorted(rows, key=lambda r: r[value_at[0]] or 0, reverse=chart["sort"] == "desc")
    number = FORMATS[chart["format"]]
    title = chart["title"]

    def name(raw: object) -> str:
        if "x_format" in chart and chart["type"] == "lines":
            return chart["x_format"].format(raw)
        text = str(raw)
        return labels.get(text, text)

    kind = chart["type"]
    if kind == "bars":
        svg = charts.bars(
            [(name(r[label_at]), r[value_at[0]]) for r in rows],
            number,
            title,
            highlight=[labels.get(h, h) for h in chart.get("highlight", [])],
        )
    elif kind in ("paired_bars", "dumbbell"):
        series = tuple(chart.get("series", chart["values"]))
        data = [(name(r[label_at]), r[value_at[0]], r[value_at[1]]) for r in rows]
        if kind == "paired_bars":
            svg = charts.paired_bars(data, series, number, title, shared_scale=chart.get("scale", "shared") == "shared")
        else:
            svg = charts.dumbbell(data, series, number, title)
    elif kind == "heatmap":
        columns = chart.get("columns", chart["values"])
        svg = charts.heatmap([(name(r[label_at]), [r[i] for i in value_at]) for r in rows], columns, number, title)
    else:
        series = chart.get("series", chart["values"])
        svg = charts.lines(
            [name(r[label_at]) for r in rows],
            [(series[k], [r[i] for r in rows]) for k, i in enumerate(value_at)],
            number,
            title,
        )
    return Markup(svg)


def charts_for(case: Case, config: dict, finding: str) -> list[dict]:
    out = []
    for chart in config["charts"]:
        if chart["finding"] != finding:
            continue
        try:
            svg = render_chart(case, chart, config["labels"])
        except ValueError as exc:
            raise BuildError(f"charts.toml {finding}/{chart['table']} ({chart['type']}): {exc}") from exc
        out.append({"title": chart["title"], "svg": svg})
    return out


def sql_url(case: Case, finding: str) -> str:
    """Link to the finding's SQL on GitHub, at the data source commit when recorded."""
    path = case.results[finding]["sql_path"]
    ref = case.source.get("commit", "main")
    kind = "tree" if path.endswith("/") else "blob"
    return f"{case.meta['repo_url']}/{kind}/{ref}/{path.rstrip('/')}"
