"""Copy export/ from a case repo into cases/<slug>/data/ (ADR 0002, spec §4).

    uv run python scripts/sync_case.py pharmacy --from ../pharmacy-warehouse

Refuses when the case repo has uncommitted changes, so the copy can always be traced to one commit.
The source commit and sync date are recorded in cases/<slug>/data/SOURCE. The synced data is validated first.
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
    parser.add_argument("--from", dest="source", type=Path, required=True, help="path to the case repo")
    args = parser.parse_args()

    repo = args.source.resolve()
    export = repo / "export"
    if not (export / "case.json").exists():
        raise SystemExit(f"{export} does not contain case.json; run the export in the case repo first")
    if git(repo, "status", "--porcelain", "--", "export"):
        raise SystemExit("export/ in the case repo has uncommitted changes; commit them first")
    commit = git(repo, "rev-parse", "HEAD")

    target = ROOT / "cases" / args.slug / "data"
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "data"
        shutil.copytree(export, staged)
        case = load_case(staged)  # validate before overwriting the old copy
        if case.meta["slug"] != args.slug:
            raise SystemExit(f"slug in case.json is {case.meta['slug']!r}, not {args.slug!r}")
        (staged / "SOURCE").write_text(
            f"repo: {case.meta['repo_url']}\ncommit: {commit}\nsynced: {dt.date.today().isoformat()}\n",
            encoding="utf-8",
            newline="\n",
        )
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(staged, target)
    print(f"cases/{args.slug}/data <- {repo.name}@{commit[:7]} ({len(case.results)} analyses)")


if __name__ == "__main__":
    main()
