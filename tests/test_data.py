import json
from pathlib import Path

import pytest

from warehouse_site.data import BuildError, load_case

ROOT = Path(__file__).resolve().parents[1]


def test_every_synced_case_matches_the_contract():
    for data_dir in sorted((ROOT / "cases").glob("*/data")):
        case = load_case(data_dir)
        assert case.slug == data_dir.parent.name
        assert set(case.results) == set(case.meta["analyses"])
        assert case.source.get("commit"), f"{data_dir}/SOURCE does not record a commit"


def test_value_finds_exactly_one_cell(demo_data):
    case = load_case(demo_data)
    assert case.value("01", table=1, where={"kota": "Jakarta"}, col="omzet") == 2500000.5
    assert case.value("01", table=1, where={"kota": "Bandung", "aktif": True}, col="omzet") == 1500000
    assert case.rows("fct_order_line") == 1200
    assert case.count("fact") == 1


@pytest.mark.parametrize(
    ("kwargs", "message"),
    [
        ({"table": 1, "col": "omzet"}, "3 rows"),
        ({"table": 1, "col": "omzet", "where": {"kota": "Surabaya"}}, "0 rows"),
        ({"table": 1, "col": "omzet", "where": {"aktif": True}}, "2 rows"),
        ({"table": 1, "col": "laba", "where": {"kota": "Jakarta"}}, "column 'laba' does not exist"),
        ({"table": 1, "col": "omzet", "where": {"provinsi": "Jabar"}}, "column 'provinsi' does not exist"),
        ({"table": 2, "col": "omzet"}, "table 2 does not exist"),
        ({"table": 1, "col": "omzet", "where": {"kota": "Medan"}}, "null"),
    ],
)
def test_value_rejects_broken_references(demo_data, kwargs, message):
    case = load_case(demo_data)
    with pytest.raises(BuildError, match=message):
        case.value("01", **kwargs)
    with pytest.raises(BuildError, match="analysis does not exist"):
        case.value("99", table=1, col="omzet")


def edit(path: Path, change) -> None:
    obj = json.loads(path.read_text(encoding="utf-8"))
    change(obj)
    path.write_text(json.dumps(obj), encoding="utf-8")


@pytest.mark.parametrize(
    ("file", "change", "message"),
    [
        ("case.json", lambda o: o.pop("tables"), "does not match the contract"),
        ("case.json", lambda o: o.update(schema_version="2.0"), "is not supported"),
        ("case.json", lambda o: o["tables"][0].pop("grain"), "grain"),
        ("case.json", lambda o: o.update(assets=["missing.svg"]), "missing.svg"),
        ("case.json", lambda o: o.update(analyses=["01", "02"]), "02.json does not exist"),
        ("results/01.json", lambda o: o.update(id="02"), "does not match the file name"),
        ("results/01.json", lambda o: o["tables"][0]["rows"].append(["x"]), "does not have 3 columns"),
        (
            "results/01.json",
            lambda o: o["tables"][0]["rows"].append([{"a": 1}, 1, True]),
            "does not match the contract",
        ),
    ],
)
def test_broken_data_is_rejected_with_a_clear_message(demo_data, file, change, message):
    edit(demo_data / file, change)
    with pytest.raises(BuildError, match=message):
        load_case(demo_data)


def test_invalid_json_is_reported(demo_data):
    (demo_data / "case.json").write_text("{not json", encoding="utf-8")
    with pytest.raises(BuildError, match="is not valid JSON"):
        load_case(demo_data)
