import xml.etree.ElementTree as ET

import pytest

from warehouse_site import charts, fmt
from warehouse_site.data import BuildError, load_case
from warehouse_site.findings import charts_for, load_config, sql_url

SVG = "{http://www.w3.org/2000/svg}"
pct = lambda v: fmt.pct(v, 1)  # noqa: E731


def parse(svg: str) -> ET.Element:
    root = ET.fromstring(svg)
    assert root.tag == f"{SVG}svg" and root.get("role") == "img"
    assert root.find(f"{SVG}title").text and root.find(f"{SVG}desc").text
    return root


@pytest.mark.parametrize(
    "svg",
    [
        charts.bars([("A & B", 25.8), ("C", 0.8)], pct, "Title <1>", highlight=["A & B"]),
        charts.paired_bars([("A", 1, 2), ("B", 3, 0.5)], ("x", "y"), pct, "T", shared_scale=False),
        charts.dumbbell([("A", 28.4, 34.7), ("B", 30, 31)], ("Before", "After"), pct, "T"),
        charts.heatmap([("2025-01", [66.1, 77.2]), ("2025-02", [60.9, None])], ["M0", "M1"], pct, "T"),
        charts.lines(["Jan", "Feb", "Mar"], [("Late", [2.9, 5.1, 9.5]), ("Other", [1, 2, 3])], pct, "T"),
    ],
)
def test_every_chart_is_valid_accessible_svg(svg):
    root = parse(svg)
    assert root.get("viewBox").startswith("0 0 720 ")


def test_chart_text_is_escaped_and_described():
    svg = charts.bars([("A & B", 25.8), ("C", 0.8)], pct, "Title <1>")
    assert "A &amp; B" in svg and "Title &lt;1&gt;" in svg
    assert "A & B: 25.8%; C: 0.8%." in parse(svg).find(f"{SVG}desc").text


def test_bar_lengths_are_proportional():
    root = parse(charts.bars([("a", 10), ("b", 5)], pct, "T"))
    widths = [float(r.get("width")) for r in root.iter(f"{SVG}rect")]
    assert widths[0] == pytest.approx(2 * widths[1], rel=0.01)


def test_independent_scale_is_said_in_the_description():
    svg = charts.paired_bars([("A", 10, 0.2)], ("x", "y"), pct, "T", shared_scale=False)
    assert "each scaled to its own maximum" in svg
    widths = [float(r.get("width")) for r in parse(svg).iter(f"{SVG}rect") if r.get("height") == "13"]
    assert widths[0] == pytest.approx(widths[1])


def test_line_axis_uses_round_numbers():
    assert charts._nice_top(18.9) == 20
    assert charts._nice_top(9.7) == 10
    assert charts._nice_top(0.27) == pytest.approx(0.4)


def test_empty_data_is_rejected():
    with pytest.raises(ValueError):
        charts.bars([], pct, "T")


def test_charts_are_deterministic():
    make = lambda: charts.lines(["a", "b"], [("s", [1 / 3, 2 / 3])], pct, "T")  # noqa: E731
    assert make() == make()


def test_chart_config_is_checked(tmp_path, demo_data):
    case = load_case(demo_data)
    path = tmp_path / "charts.toml"
    base = 'finding = "01"\ntable = 1\ntitle = "T"\nlabel = "kota"\n'
    for extra, message in [
        ('type = "pie"\nvalues = ["omzet"]\nformat = "idr"', "type 'pie' is not recognised"),
        ('type = "bars"\nvalues = ["omzet"]\nformat = "euro"', "format 'euro' is not recognised"),
        ('type = "paired_bars"\nvalues = ["omzet"]\nformat = "idr"', "needs 2 columns"),
        ('type = "bars"\nvalues = ["omzet"]', "needs 'format'"),
    ]:
        path.write_text(f"[[charts]]\n{base}{extra}\n", encoding="utf-8")
        with pytest.raises(BuildError, match=message):
            load_config(path)
    path.write_text(f'[[charts]]\n{base}type = "bars"\nvalues = ["laba"]\nformat = "idr"\n', encoding="utf-8")
    with pytest.raises(BuildError, match="column 'laba' does not exist"):
        charts_for(case, load_config(path), "01")


def test_null_values():
    root = parse(charts.bars([("Bandung", 1.0), ("Medan", None)], pct, "T"))
    assert [float(r.get("width")) for r in root.iter(f"{SVG}rect")][1] == 0
    assert "Medan: –" in root.find(f"{SVG}desc").text
    parse(charts.paired_bars([("A", None, 2)], ("x", "y"), pct, "T"))
    with pytest.raises(ValueError, match="null"):
        charts.lines(["a", "b"], [("s", [1, None])], pct, "T")
    with pytest.raises(ValueError, match="null"):
        charts.dumbbell([("A", None, 2)], ("x", "y"), pct, "T")


def test_sql_link_points_at_the_source_commit(demo_data):
    case = load_case(demo_data)
    assert sql_url(case, "01") == "https://github.com/example/demo/blob/main/analysis/01_omzet_per_kota.sql"
    case.source["commit"] = "abc123"
    case.results["01"]["sql_path"] = "analysis/10_x/"
    assert sql_url(case, "01") == "https://github.com/example/demo/tree/abc123/analysis/10_x"
