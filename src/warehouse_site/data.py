"""Muat dan validasi data kasus (kontrak v1, ADR 0002), dan rujuk nilainya lewat value()."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

SCHEMAS = Path(__file__).resolve().parents[2] / "schemas"
SUPPORTED_MAJOR = "1"


class BuildError(Exception):
    """Data atau rujukan yang rusak. Build berhenti dengan pesan ini."""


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
        """Nilai satu sel: tabel ke-`table` (mulai 1) di hasil `analysis`, baris yang cocok dengan `where`.

        Gagal bila filter tidak menemukan tepat satu baris, kolomnya tidak ada, atau nilainya null (spesifikasi §6).
        """
        where = where or {}
        ref = f"value({analysis!r}, table={table}, col={col!r}, where={where!r}) di kasus {self.slug!r}"
        if analysis not in self.results:
            raise BuildError(f"{ref}: analisis tidak ada")
        tables = self.results[analysis]["tables"]
        if not 1 <= table <= len(tables):
            raise BuildError(f"{ref}: hanya ada {len(tables)} tabel")
        data = tables[table - 1]
        names = [c["name"] for c in data["columns"]]
        for name in [col, *where]:
            if name not in names:
                raise BuildError(f"{ref}: kolom {name!r} tidak ada; kolom yang ada: {', '.join(names)}")
        rows = [row for row in data["rows"] if all(row[names.index(k)] == v for k, v in where.items())]
        if len(rows) != 1:
            raise BuildError(f"{ref}: filter cocok dengan {len(rows)} baris, harus tepat 1")
        result = rows[0][names.index(col)]
        if result is None:
            raise BuildError(f"{ref}: nilainya null")
        return result

    def column(self, analysis: str, *, table: int, col: str, where: dict | None = None) -> list[float]:
        """Semua nilai angka di satu kolom (baris yang cocok dengan `where`), untuk total, minimum, dan maksimum."""
        data = self.table(analysis, table)
        names = [c["name"] for c in data["columns"]]
        for name in [col, *(where or {})]:
            if name not in names:
                raise BuildError(f"kolom {name!r} tidak ada di {analysis}/{table}; kolom yang ada: {', '.join(names)}")
        picked = [
            row[names.index(col)]
            for row in data["rows"]
            if all(row[names.index(k)] == v for k, v in (where or {}).items())
        ]
        if not picked or any(not isinstance(v, (int, float)) or isinstance(v, bool) for v in picked):
            raise BuildError(f"kolom {col!r} di {analysis}/{table}: tidak ada baris cocok, atau ada nilai bukan angka")
        return picked

    def total(self, analysis: str, **kwargs) -> float:
        return sum(self.column(analysis, **kwargs))

    def lowest(self, analysis: str, **kwargs) -> float:
        return min(self.column(analysis, **kwargs))

    def highest(self, analysis: str, **kwargs) -> float:
        return max(self.column(analysis, **kwargs))

    def rows(self, name: str) -> int:
        """Jumlah baris tabel marts `name` menurut case.json."""
        for table in self.meta["tables"]:
            if table["name"] == name:
                return table["rows"]
        raise BuildError(f"tabel {name!r} tidak ada di case.json kasus {self.slug!r}")

    def count(self, kind: str) -> int:
        """Jumlah tabel marts berjenis `kind` (fact atau dimension)."""
        return sum(1 for table in self.meta["tables"] if table["kind"] == kind)

    def table(self, analysis: str, table: int) -> dict:
        if analysis not in self.results or not 1 <= table <= len(self.results[analysis]["tables"]):
            raise BuildError(f"tabel {table} di analisis {analysis!r} kasus {self.slug!r} tidak ada")
        return self.results[analysis]["tables"][table - 1]


def _validator(name: str) -> Draft202012Validator:
    schema = json.loads((SCHEMAS / name).read_text(encoding="utf-8"))
    return Draft202012Validator(schema, format_checker=FormatChecker())


def _check(validator: Draft202012Validator, obj: dict, where: Path) -> None:
    errors = sorted(validator.iter_errors(obj), key=lambda e: list(e.absolute_path))
    if errors:
        lines = [f"  {'/'.join(map(str, e.absolute_path)) or '(akar)'}: {e.message}" for e in errors[:10]]
        raise BuildError(f"{where} tidak sesuai kontrak:\n" + "\n".join(lines))


def _read_json(path: Path) -> dict:
    if not path.exists():
        raise BuildError(f"{path} tidak ada")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path} bukan JSON yang valid: {exc}") from exc


def _major(obj: dict, where: Path) -> None:
    version = str(obj.get("schema_version", ""))
    if version.split(".")[0] != SUPPORTED_MAJOR:
        raise BuildError(f"{where}: schema_version {version!r} tidak didukung (didukung: {SUPPORTED_MAJOR}.x)")


def load_case(data_dir: Path) -> Case:
    """Baca case.json, results/*.json, assets/ dan SOURCE dari satu folder data, lalu validasi semuanya."""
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
            raise BuildError(f"{path}: id {result['id']!r} tidak sama dengan nama file")
        for number, table in enumerate(result["tables"], start=1):
            width = len(table["columns"])
            bad = [i for i, row in enumerate(table["rows"], start=1) if len(row) != width]
            if bad:
                raise BuildError(f"{path}: tabel {number} baris {bad[0]} tidak punya {width} kolom")
        results[analysis] = result

    for asset in meta["assets"]:
        if not (data_dir / "assets" / asset).is_file():
            raise BuildError(f"{data_dir / 'assets' / asset} disebut di case.json tapi tidak ada")

    source = {}
    source_path = data_dir / "SOURCE"
    if source_path.exists():
        for line in source_path.read_text(encoding="utf-8").splitlines():
            key, _, val = line.partition(":")
            if val:
                source[key.strip()] = val.strip()
    return Case(path=data_dir, meta=meta, results=results, source=source)
