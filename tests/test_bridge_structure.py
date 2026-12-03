"""Traber subscription and package boundaries."""

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_bridge_has_no_domain_or_await_in_subscription():
    path = ROOT / "custom_components/traber/__init__.py"
    tree = ast.parse(path.read_text())
    subscribe = next(
        n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "subscribe"
    )
    assert not any(isinstance(n, ast.Await) for n in ast.walk(subscribe))
    imports = [n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
    assert not any(name.startswith("core_contracts.") for name in imports)
    text = path.read_text()
    assert "async_track_state_report_event" in text and "require_admin" in text
