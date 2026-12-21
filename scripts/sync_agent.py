"""Copy export/agent.json from an agent repo into cases/<slug>/agent/data/ (ADR 0005, docs/specs/agent-page.md §4).

    uv run python scripts/sync_agent.py pharmacy --from ../pharmacy-sql-agent

Refuses when export/ in the agent repo has uncommitted changes, so the copy can always be traced to one commit.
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


def repo_url(remote: str) -> str:
    """The https URL of a GitHub remote, whether it was cloned over https or ssh."""
    url = remote.removesuffix(".git")
    if url.startswith("git@github.com:"):
        url = "https://github.com/" + url.removeprefix("git@github.com:")
    if not url.startswith("https://github.com/"):
        raise SystemExit(f"the agent repo's origin is {remote!r}; a GitHub remote is needed for the source links")
    return url


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug", help="the case the agent is built on")
    parser.add_argument("--from", dest="source", type=Path, required=True, help="path to the agent repo")
    args = parser.parse_args()

    repo = args.source.resolve()
    export = repo / "export" / "agent.json"
    if not export.exists():
        raise SystemExit(f"{export} does not exist; run the export in the agent repo first")
    if not (ROOT / "cases" / args.slug / "data" / "case.json").exists():
        raise SystemExit(f"cases/{args.slug} is not a case on this site")
    if git(repo, "status", "--porcelain", "--", "export"):
        raise SystemExit("export/ in the agent repo has uncommitted changes; commit them first")
    commit = git(repo, "rev-parse", "HEAD")
    url = repo_url(git(repo, "remote", "get-url", "origin"))

    target = ROOT / "cases" / args.slug / "agent" / "data"
    with tempfile.TemporaryDirectory() as tmp:
        staged = Path(tmp) / "data"
        staged.mkdir()
        shutil.copyfile(export, staged / "agent.json")
        try:
            agent = load_agent(staged)  # validate before overwriting the old copy
        except BuildError as exc:
            raise SystemExit(f"not synced: {exc}") from None
        (staged / "SOURCE").write_text(
            f"repo: {url}\ncommit: {commit}\nsynced: {dt.date.today().isoformat()}\n", encoding="utf-8", newline="\n"
        )
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(staged, target)
    data = agent.data
    print(
        f"cases/{args.slug}/agent/data <- {repo.name}@{commit[:7]} "
        f"({len(data['results'])} result cells, {len(data['recorded_runs'])} recorded runs)"
    )


if __name__ == "__main__":
    main()
