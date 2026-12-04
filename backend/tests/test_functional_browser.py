import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"


def test_browser_functional_flows():
    npm = shutil.which("npm")
    if not npm:
        pytest.skip("npm is required to run the browser functional suite")

    playwright = FRONTEND / "node_modules" / ".bin" / ("playwright.cmd" if os.name == "nt" else "playwright")
    if not playwright.is_file():
        pytest.skip("install frontend dependencies before running the browser functional suite")

    environment = os.environ.copy()
    environment["CI"] = "1"
    result = subprocess.run(
        [npm, "run", "test:e2e"],
        cwd=FRONTEND,
        env=environment,
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert result.returncode == 0, f"Playwright failed:\n{result.stdout}\n{result.stderr}"
