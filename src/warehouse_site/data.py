"""Load and validate case data (contract v1, ADR 0002), and reference its values through value()."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
SUPPORTED_MAJOR = "1"


class BuildError(Exception):
    """Broken data or a broken reference. The build stops with this message."""


@dataclass
class Case:
    path: Path
    meta: dict
    results: dict[str, dict]
    source: dict[str, str] = field(default_factory=dict)

    @property
    def slug(self) -> str:
        return self.meta["slug"]

    def value(self, analysis: str, *, table: int, col: str, where: dict | None = None) -> object:
        """The value of one cell: table number `table` (from 1) in the result of `analysis`, the row matching `where`.

        Fails when the filter does not find exactly one row, the column does not exist, or the value is null (spec §6).
        """
        where = where or {}
        ref = f"value({analysis!r}, table={table}, col={col!r}, where={where!r}) in case {self.slug!r}"
        if analysis not in self.results:
            raise BuildError(f"{ref}: analysis does not exist")
        tables = self.results[analysis]["tables"]
        if not 1 <= table <= len(tables):
            raise BuildError(f"{ref}: table {table} does not exist ({len(tables)} available)")
        data = tables[table - 1]
        names = [c["name"] for c in data["columns"]]
        for name in [col, *where]:
            if name not in names:
                raise BuildError(f"{ref}: column {name!r} does not exist; existing columns: {', '.join(names)}")
        rows = [row for row in data["rows"] if all(row[names.index(k)] == v for k, v in where.items())]
        if len(rows) != 1:
            raise BuildError(f"{ref}: filter matches {len(rows)} rows, must be exactly 1")
        result = rows[0][names.index(col)]
        if result is None:
            raise BuildError(f"{ref}: the value is null")
        return result

    def column(self, analysis: str, *, table: int, col: str, where: dict | None = None) -> list[float]:
        """All numeric values in one column (rows matching `where`), for total, minimum and maximum."""
        data = self.table(analysis, table)
        names = [c["name"] for c in data["columns"]]
        for name in [col, *(where or {})]:
            if name not in names:
                raise BuildError(
                    f"column {name!r} does not exist in {analysis}/{table}; existing columns: {', '.join(names)}"
                )
        picked = [
            row[names.index(col)]
            for row in data["rows"]
            if all(row[names.index(k)] == v for k, v in (where or {}).items())
        ]
        if not picked or any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in picked):
            raise BuildError(f"column {col!r} in {analysis}/{table}: no matching rows, or a value is not a number")
        return picked

    def total(self, analysis: str, **kwargs) -> float:
        return sum(self.column(analysis, **kwargs))

    def lowest(self, analysis: str, **kwargs) -> float:
        return min(self.column(analysis, **kwargs))

    def highest(self, analysis: str, **kwargs) -> float:
        return max(self.column(analysis, **kwargs))

    def rows(self, name: str) -> int:
        """Row count of the marts table `name` according to case.json."""
        for table in self.meta["tables"]:
            if table["name"] == name:
                return table["rows"]
        raise BuildError(f"table {name!r} does not exist in case.json of case {self.slug!r}")

    def count(self, kind: str) -> int:
        """Number of marts tables of kind `kind` (fact or dimension)."""
        return sum(1 for table in self.meta["tables"] if table["kind"] == kind)

    def table(self, analysis: str, table: int) -> dict:
        if analysis not in self.results or not 1 <= table <= len(self.results[analysis]["tables"]):
            raise BuildError(f"table {table} in analysis {analysis!r} of case {self.slug!r} does not exist")
        return self.results[analysis]["tables"][table - 1]


def _validator(name: str) -> Draft202012Validator:
    schema = json.loads((SCHEMAS / name).read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _check(validator: Draft202012Validator, obj: dict, where: Path) -> None:
    errors = sorted(validator.iter_errors(obj), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [f"  {'/'.join(map(str, e.absolute_path)) or '(root)'}: {e.message}" for e in errors[:10]]
        raise BuildError(f"{where} does not match the contract:\n" + "\n".join(lines))


def _read_json(path: Path) -> dict:
    if not path.exists():
        raise BuildError(f"{path} does not exist")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path} is not valid JSON: {exc}") from exc


def _major(obj: dict, where: Path) -> None:
    version = str(obj.get("schema_version", ""))
    if version.split(".")[0] != SUPPORTED_MAJOR:
        raise BuildError(f"{where}: schema_version {version!r} is not supported (supported: {SUPPORTED_MAJOR}.x)")


def read_source(data_dir: Path) -> dict[str, str]:
    """The `key: value` lines of SOURCE (repo, commit, synced), or nothing when the file does not exist."""
    source = {}
    source_path = data_dir / "SOURCE"
    if source_path.exists():
        for line in source_path.read_text(encoding="utf-8").splitlines():
            key, _, val = line.partition(":")
            if val:
                source[key.strip()] = val.strip()
    return source


def load_case(data_dir: Path) -> Case:
    """Read case.json, results/*.json, assets/ and SOURCE from one data folder, then validate everything."""
    case_path = data_dir / "case.json"
    meta = _read_json(case_path)
    _major(meta, case_path)
    _check(_validator("case-v1.schema.json"), meta, case_path)

    results_validator = _validator("results-v1.schema.json")
    results = {}
    for analysis in meta["analyses"]:
        path = data_dir / "results" / f"{analysis}.json"
        result = _read_json(path)
        _major(result, path)
        _check(results_validator, result, path)
        if result["id"] != analysis:
            raise BuildError(f"{path}: id {result['id']!r} does not match the file name")
        for number, table in enumerate(result["tables"], start=1):
            width = len(table["columns"])
            bad = [i for i, row in enumerate(table["rows"], start=1) if len(row) != width]
            if bad:
                raise BuildError(f"{path}: table {number} row {bad[0]} does not have {width} columns")
        results[analysis] = result

    for asset in meta["assets"]:
        if not (data_dir / "assets" / asset).is_file():
            raise BuildError(f"{data_dir / 'assets' / asset} is listed in case.json but does not exist")

    return Case(path=data_dir, meta=meta, results=results, source=read_source(data_dir))
