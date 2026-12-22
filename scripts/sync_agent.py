"""Copy export/agent.json from an agent repo into cases/<slug>/agent/data/ (ADR 0005, docs/specs/agent-page.md §4).

    uv run python scripts/sync_agent.py pharmacy --from ../pharmacy-sql-agent

Kept so the documented command keeps working: it is `sync_companion.py <slug> agent --from ...`.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from sync_companion import main  # noqa: E402

if __name__ == "__main__":
    main([sys.argv[1], "agent", *sys.argv[2:]] if len(sys.argv) > 1 else ["--help"])
