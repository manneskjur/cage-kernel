"""The unit as Copybara exports it: its script runs from the tree alone, with no consumer."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

UNIT = Path(__file__).resolve().parent.parent
SCRIPT = UNIT / "scripts" / "cage_kernel.py"


def _run(*argv: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    # The test's own interpreter carries the script's dependencies.
    completed = subprocess.run(
        [sys.executable, str(SCRIPT), *argv],
        cwd=UNIT,
        capture_output=True,
        text=True,
        check=False,
        # A script's own directory is how it finds its modules; Bazel's launcher withholds it.
        env={key: value for key, value in os.environ.items() if key != "PYTHONSAFEPATH"},
    )
    assert not check or completed.returncode == 0, completed.stderr
    return completed


def test_builder_reports_every_platforms_release_assets() -> None:
    names = json.loads(_run("release-assets").stdout)
    assert "source-and-notices.tar" in names
    assert "manifest.json" in names
    assert "SHA256SUMS" in names
    assert any(name.startswith("macos-") for name in names)
    assert any(name.startswith("windows-") for name in names)
    assert len(names) == len(set(names))


def test_standalone_layout_does_not_discover_or_operate_on_a_consumer() -> None:
    assert "hotplug" in _run("macos", "list-profiles").stdout
    usage = _run("macos", "create", "-h").stdout
    # Defaults print relative to the unit: nothing outside it is used.
    assert "default: .local/cage-kernel/macos" in " ".join(usage.split())
    for removed in ("acceptance", "publish", "create"):
        assert _run(removed, check=False).returncode == 2
