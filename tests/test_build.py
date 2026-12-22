import filecmp
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from warehouse_site.data import BuildError
from warehouse_site.render import build

ROOT = Path(__file__).resolve().parents[1]


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.ids = [], set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        for key in ("href", "src"):
            if attrs.get(key):
                self.links.append(attrs[key])


def parse(path: Path) -> Links:
    parser = Links()
    parser.feed(path.read_text(encoding="utf-8"))
    return parser


def resolve(out: Path, page: Path, link: str) -> tuple[Path, str]:
    target, _, anchor = link.partition("#")
    if not target:
        return page, anchor
    base = out if target.startswith("/") else page.parent
    path = base / target.lstrip("/")
    return (path / "index.html" if target.endswith("/") or path.is_dir() else path), anchor


def test_build_writes_every_page_and_internal_links_resolve(site_root):
    out = build(site_root)
    pages = sorted(out.rglob("*.html"))
    assert {p.relative_to(out).as_posix() for p in pages} == {
        "index.html",
        "404.html",
        "pharmacy/index.html",
        "pharmacy/agent/index.html",
        "pharmacy/retrieval/index.html",
        "demo/index.html",
    }
    for page in pages:
        for link in parse(page).links:
            if re.match(r"^(https?:|mailto:)", link):
                continue
            target, anchor = resolve(out, page, link)
            assert target.is_file(), f"{page.relative_to(out)}: link {link} does not point to a file"
            if anchor and target.suffix == ".html":
                assert anchor in parse(target).ids, f"{page.relative_to(out)}: anchor #{anchor} does not exist"


def test_build_is_deterministic(site_root, tmp_path):
    first = build(site_root, tmp_path / "a")
    second = build(site_root, tmp_path / "b")
    compare = filecmp.dircmp(first, second)

    def same(cmp) -> bool:
        return not (cmp.left_only or cmp.right_only or cmp.diff_files) and all(same(s) for s in cmp.subdirs.values())

    assert same(compare)
    for path in first.rglob("*.html"):
        assert filecmp.cmp(path, second / path.relative_to(first), shallow=False)


def test_second_case_needs_no_generator_change(site_root):
    out = build(site_root)
    home = (out / "index.html").read_text(encoding="utf-8")
    demo = (out / "demo" / "index.html").read_text(encoding="utf-8")
    assert 'href="/demo/"' in home and 'href="/pharmacy/"' in home
    assert "Jakarta sold Rp 2.5 million, 1.7 times Bandung." in demo
    assert '<td class="num">2,500,000.5</td>' in demo
    assert "<td>yes</td>" in demo and '<td class="num">\u2013</td>' in demo  # null in a numeric column


def test_pharmacy_page_numbers_come_from_data(site_root):
    out = build(site_root)
    html = (out / "pharmacy" / "index.html").read_text(encoding="utf-8")
    assert "<dd>335,466</dd>" in html
    assert "<dd>Rp 7.92 billion</dd>" in html
    assert "Net sales, 2025" in html
    assert "{{" not in html and "{%" not in html


def test_broken_reference_in_page_fails_the_build(site_root):
    page = site_root / "cases" / "demo" / "page.md"
    page.write_text(page.read_text(encoding="utf-8").replace("'Jakarta'", "'Jakarta Raya'", 1), encoding="utf-8")
    with pytest.raises(BuildError, match="0 rows"):
        build(site_root)


def test_committed_site_matches_its_sources(tmp_path):
    """Same as the CI check: the committed site/ must match the build output from its sources."""
    fresh = build(ROOT, tmp_path / "site")
    committed = ROOT / "site"
    files = sorted(p.relative_to(fresh) for p in fresh.rglob("*") if p.is_file())
    assert files == sorted(p.relative_to(committed) for p in committed.rglob("*") if p.is_file())
    for rel in files:
        assert filecmp.cmp(fresh / rel, committed / rel, shallow=False), f"site/{rel.as_posix()} is stale"


def test_markdown_after_an_anchored_heading_is_rendered(site_root):
    """Regression: the heading regex used to swallow the blank line, so a list after it showed as raw text."""
    out = build(site_root)
    html = (out / "pharmacy" / "index.html").read_text(encoding="utf-8")
    tests_section = html.split('id="tests"', 1)[1].split('id="run"', 1)[0]
    assert "<ul>" in tests_section and "<strong>" in tests_section
    assert "**" not in html and "](" not in html


def test_findings_get_charts_and_sql_links(site_root):
    out = build(site_root)
    demo = (out / "demo" / "index.html").read_text(encoding="utf-8")
    assert demo.count('<svg class="chart"') == 1
    assert "Jakarta (capital)" in demo  # label translated through [labels]
    assert 'href="https://github.com/example/demo/blob/main/analysis/01_omzet_per_kota.sql"' in demo
    pharmacy = (out / "pharmacy" / "index.html").read_text(encoding="utf-8")
    for n in range(1, 11):
        assert f'id="finding-{n:02d}"' in pharmacy
    assert pharmacy.count('<svg class="chart"') == 12


def test_chart_without_a_finding_on_the_page_fails(site_root):
    page = site_root / "cases" / "demo" / "page.md"
    page.write_text(page.read_text(encoding="utf-8").replace("{{ finding('01') }}", ""), encoding="utf-8")
    with pytest.raises(BuildError, match="without finding"):
        build(site_root)


def test_deploy_files_are_written(site_root):
    out = build(site_root)
    sitemap = (out / "sitemap.xml").read_text(encoding="utf-8")
    assert "<loc>https://warehouse.vvizh.com/demo/</loc>" in sitemap
    assert "<loc>https://warehouse.vvizh.com/pharmacy/</loc>" in sitemap
    assert "Sitemap: https://warehouse.vvizh.com/sitemap.xml" in (out / "robots.txt").read_text(encoding="utf-8")
    assert "X-Content-Type-Options: nosniff" in (out / "_headers").read_text(encoding="utf-8")


def test_og_image_only_when_it_exists(site_root):
    out = build(site_root)
    pharmacy = (out / "pharmacy" / "index.html").read_text(encoding="utf-8")
    demo = (out / "demo" / "index.html").read_text(encoding="utf-8")
    assert '<meta property="og:image" content="https://warehouse.vvizh.com/assets/og/pharmacy.png">' in pharmacy
    assert (out / "assets" / "og" / "pharmacy.png").is_file()
    assert "og:image" not in demo  # the sample case has no image yet
