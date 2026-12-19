from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def site_root(tmp_path: Path) -> Path:
    """A copy of the site repo (templates, static, Pharmacy case) plus the sample case `demo`."""
    for name in ("templates", "static", "cases"):
        shutil.copytree(ROOT / name, tmp_path / name)
    shutil.copytree(FIXTURES / "demo", tmp_path / "cases" / "demo")
    return tmp_path


@pytest.fixture
def demo_data(tmp_path: Path) -> Path:
    target = tmp_path / "demo-data"
    shutil.copytree(FIXTURES / "demo" / "data", target)
    return target
