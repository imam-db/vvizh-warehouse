"""Salin export/ dari repo kasus ke cases/<slug>/data/ (ADR 0002, spesifikasi §4).

    uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse

Menolak bila repo kasus punya perubahan yang belum di-commit, supaya salinan selalu bisa ditelusuri ke satu commit.
Commit sumber dan tanggal sinkronisasi dicatat di cases/<slug>/data/SOURCE. Data hasil sinkronisasi divalidasi dulu.
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from warehouse_site.data import load_case  # noqa: E402


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug")
    parser.add_argument("--from", dest="source", type=Path, required=True, help="path repo kasus")
    args = parser.parse_args()

    repo = args.source.resolve()
    export = repo / "export"
    if not (export / "case.json").exists():
        raise SystemExit(f"{export} tidak berisi case.json; jalankan ekspor di repo kasus dulu")
    if git(repo, "status", "--porcelain", "--", "export"):
        raise SystemExit("export/ di repo kasus punya perubahan yang belum di-commit; commit dulu")
    commit = git(repo, "rev-parse", "HEAD")

    target = ROOT / "cases" / args.slug / "data"
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "data"
        shutil.copytree(export, staged)
        case = load_case(staged)  # validasi sebelum menimpa salinan lama
        if case.meta["slug"] != args.slug:
            raise SystemExit(f"slug di case.json adalah {case.meta['slug']!r}, bukan {args.slug!r}")
        (staged / "SOURCE").write_text(
            f"repo: {case.meta['repo_url']}\ncommit: {commit}\nsynced: {dt.date.today().isoformat()}\n",
            encoding="utf-8",
            newline="\n",
        )
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(staged, target)
    print(f"cases/{args.slug}/data <- {repo.name}@{commit[:7]} ({len(case.results)} analisis)")


if __name__ == "__main__":
    main()
