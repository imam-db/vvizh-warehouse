"""Buat gambar pratinjau tautan (og:image, 1200×630 PNG) untuk beranda dan setiap kasus.

Gambar dirender dari templates/og.html dengan Chrome atau Edge headless, lalu disimpan di static/og/<nama>.png dan
di-commit. Tidak dijalankan di CI (butuh browser dan koneksi ke Google Fonts); jalankan ulang bila judul, ringkasan,
atau statistik pembuka sebuah kasus berubah, lalu `scripts/build.py`.

    uv run python scripts/og_image.py [--browser PATH]
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from warehouse_site.render import og_pages  # noqa: E402

CANDIDATES = [
    "chrome",
    "google-chrome",
    "chromium",
    "msedge",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_browser(given: str | None) -> str:
    for candidate in [given] if given else CANDIDATES:
        found = shutil.which(candidate) or (candidate if Path(candidate).is_file() else None)
        if found:
            return found
    raise SystemExit("Chrome atau Edge tidak ditemukan; beri jalurnya dengan --browser")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--browser")
    args = parser.parse_args()
    browser = find_browser(args.browser)
    out = ROOT / "static" / "og"
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        for name, html in og_pages(ROOT).items():
            page = Path(tmp) / f"{name}.html"
            page.write_text(html, encoding="utf-8")
            target = out / f"{name}.png"
            subprocess.run(
                [
                    browser,
                    "--headless=new",
                    "--hide-scrollbars",
                    "--force-device-scale-factor=1",
                    "--window-size=1200,630",
                    "--virtual-time-budget=8000",
                    f"--user-data-dir={Path(tmp) / 'profile'}",
                    f"--screenshot={target}",
                    page.as_uri(),
                ],
                check=True,
                capture_output=True,
                timeout=120,
            )
            print(f"static/og/{name}.png")


if __name__ == "__main__":
    main()
