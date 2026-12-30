"""bench/reproduce.py reproduces all offline heldout3 baselines and matches registered v3.4.0 counts."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "bench/reproduce.py"


def test_reproduce_offline_json_matches_registered_baselines():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--no-tests", "--json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["sync_check"]["ok"] is True
    assert data["adapters"]["bm25"]["matched"] is True
    assert data["adapters"]["bm25-floor"]["matched"] is True
    assert data["adapters"]["krouter"]["matched"] is True
    assert data["adapters"]["krouter"]["answerable_right"] == "101/120"
    assert data["adapters"]["krouter"]["refused"] == "48/80"
    assert data["entity_isolation"]["lexical"]["right"] >= 19
    assert data["entity_isolation"]["lexical"]["superseded_body_leaked"] == 0


def test_reproduce_markdown_output_contains_table():
    proc = subprocess.run(
        [sys.executable, str(SCRIPT), "--no-tests", "--markdown"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "## KRouter reproduction report" in proc.stdout
    assert "| `krouter` | `101/120` | `48/80`" in proc.stdout
    assert "Entity isolation & superseded-body hiding (20q):" in proc.stdout
    assert "EXACT" in proc.stdout
