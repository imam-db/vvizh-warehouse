"""Copy the export of a companion page's repo into cases/<slug>/<name>/data/ (ADR 0005).

    uv run python scripts/sync_companion.py pharmacy agent --from ../pharmacy-sql-agent
    uv run python scripts/sync_companion.py pharmacy retrieval --from ../pharmacy-docs-retrieval

Refuses when export/ in the source repo has uncommitted changes, so the copy can always be traced to one commit.
The source repo, commit and sync date are recorded in SOURCE. The file is validated before the old copy is replaced.
"""

from __future__ import annotations

import argparse
import datetime as dt
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "scripts"))

from sync_case import git  # noqa: E402

from warehouse_site.agent import load_agent  # noqa: E402
from warehouse_site.data import BuildError  # noqa: E402
from warehouse_site.retrieval import load_retrieval  # noqa: E402


def _agent_summary(loaded) -> str:
    return f"{len(loaded.data['results'])} result cells, {len(loaded.data['recorded_runs'])} recorded runs"


def _retrieval_summary(loaded) -> str:
    return f"{len(loaded.data['answers'])} answer cells, {len(loaded.data['examples'])} examples"


# name of the page -> the file its repo exports, how to load it, and what to say after a sync
COMPANIONS = {
    "agent": ("agent.json", load_agent, _agent_summary),
    "retrieval": ("retrieval.json", load_retrieval, _retrieval_summary),
}


def repo_url(remote: str) -> str:
    """The https URL of a GitHub remote, whether it was cloned over https or ssh."""
    url = remote.removesuffix(".git")
    if url.startswith("git@github.com:"):
        url = "https://github.com/" + url.removeprefix("git@github.com:")
    if not url.startswith("https://github.com/"):
        raise SystemExit(f"the source repo's origin is {remote!r}; a GitHub remote is needed for the source links")
    return url


def sync(slug: str, name: str, source: Path) -> str:
    file_name, load, summarise = COMPANIONS[name]
    repo = source.resolve()
    export = repo / "export" / file_name
    if not export.exists():
        raise SystemExit(f"{export} does not exist; run the export in that repo first")
    if not (ROOT / "cases" / slug / "data" / "case.json").exists():
        raise SystemExit(f"cases/{slug} is not a case on this site")
    if git(repo, "status", "--porcelain", "--", "export"):
        raise SystemExit(f"export/ in {repo.name} has uncommitted changes; commit them first")
    commit = git(repo, "rev-parse", "HEAD")
    url = repo_url(git(repo, "remote", "get-url", "origin"))

    target = ROOT / "cases" / slug / name / "data"
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "data"
        staged.mkdir()
        shutil.copyfile(export, staged / file_name)
        try:
            loaded = load(staged)  # validate before overwriting the old copy
        except BuildError as exc:
            raise SystemExit(f"not synced: {exc}") from None
        (staged / "SOURCE").write_text(
            f"repo: {url}\ncommit: {commit}\nsynced: {dt.date.today().isoformat()}\n", encoding="utf-8", newline="\n"
        )
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(staged, target)
    return f"cases/{slug}/{name}/data <- {repo.name}@{commit[:7]} ({summarise(loaded)})"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug", help="the case the page belongs to")
    parser.add_argument("name", choices=sorted(COMPANIONS), help="the companion page")
    parser.add_argument("--from", dest="source", type=Path, required=True, help="path to the page's source repo")
    args = parser.parse_args(argv)
    print(sync(args.slug, args.name, args.source))


if __name__ == "__main__":
    main()
