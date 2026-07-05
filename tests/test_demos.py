"""Every demo must exit 0 offline."""
import os
import runpy
import sys
from pathlib import Path

import pytest

DEMOS = Path(__file__).resolve().parent.parent / "demos"
SCRIPTS = sorted(p.name for p in DEMOS.glob("demo_*.py"))


@pytest.fixture(autouse=True)
def _offline(monkeypatch):
    monkeypatch.setenv("GEOPULSE_OFFLINE", "1")


def test_have_many_demos():
    assert len(SCRIPTS) >= 10


@pytest.mark.parametrize("script", SCRIPTS)
def test_demo_runs(script, capsys):
    rc = 0
    try:
        runpy.run_path(str(DEMOS / script), run_name="not_main")
        # scripts define main(); call it explicitly via a fresh run
    except SystemExit as e:  # pragma: no cover
        rc = e.code or 0
    # Import and call main() directly for a deterministic exit code.
    import importlib.util
    spec = importlib.util.spec_from_file_location(script[:-3], DEMOS / script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main() == 0


def test_run_all_exits_zero():
    import importlib.util
    spec = importlib.util.spec_from_file_location("run_all", DEMOS / "run_all.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.main() == 0
