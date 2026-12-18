"""Bangun situs: cases/ + templates/ + static/ -> site/ (ADR 0003).

    uv run python scripts/build.py

Gagal dengan pesan yang jelas bila data tidak sesuai kontrak atau rujukan nilai di page.md rusak.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from warehouse_site.data import BuildError  # noqa: E402
from warehouse_site.render import build  # noqa: E402


def main() -> None:
    try:
        out = build(ROOT)
    except BuildError as exc:
        raise SystemExit(f"build gagal: {exc}") from None
    files = sorted(p.relative_to(ROOT).as_posix() for p in out.rglob("*") if p.is_file())
    print(f"{len(files)} file di {out.relative_to(ROOT).as_posix()}/")


if __name__ == "__main__":
    main()
