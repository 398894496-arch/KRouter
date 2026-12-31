"""Regression tests for bench/reproduce.py verdict separation, --strict-gate, and index readiness (#155)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load_reproduce():
    spec = importlib.util.spec_from_file_location("krouter_bench_reproduce", ROOT / "bench/reproduce.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(mod)
    return mod


def _stub_adapters(mod, monkeypatch, *, gate_matched: bool):
    def fake_run_adapter(adapter, tmp_dir, *, live=False, gate_2b_url="", cache_dir=None):
        if adapter == "krouter-gate-2b":
            return {
                "answerable_right": "113/120" if gate_matched else "115/120",
                "refused": "79/80" if gate_matched else "74/80",
                "wrong_citations": 2 if gate_matched else 7,
                "answered": 115 if gate_matched else 122,
                "wrong_citation_rate": 0.017 if gate_matched else 0.057,
                "elapsed_s": 1.2,
            }
        exp = mod.EXPECTED[adapter]
        out = {
            "answerable_right": exp["answerable_right"],
            "refused": exp["refused"],
            "wrong_citations": exp["wrong_citations"],
            "answered": 120,
            "wrong_citation_rate": exp["wrong_citation_rate"],
            "elapsed_s": 0.5,
        }
        if adapter == "krouter":
            out["correction_hit"] = exp["correction_hit"]
            out["current_hit"] = exp["current_hit"]
            out["by_lang"] = {
                "en": {"correction_hit": "25/30", "current_hit": "26/30", "refused": "24/40", "wrong_citation_rate": 0.25},
                "zh": {"correction_hit": "24/30", "current_hit": "26/30", "refused": "24/40", "wrong_citation_rate": 0.26},
            }
        return out

    monkeypatch.setattr(mod, "_run_adapter", fake_run_adapter)
    monkeypatch.setattr(mod, "_run_sync_check", lambda: (True, "ok"))
    monkeypatch.setattr(mod, "_run_paraphrase_probe", lambda use_gate_2b=False: None)
    monkeypatch.setattr(mod, "_run_entity_isolation", lambda use_gate_2b=False: None)


def test_gate_mismatch_reported_separately_and_strict_gate_fails(monkeypatch, capsys):
    mod = _load_reproduce()
    _stub_adapters(mod, monkeypatch, gate_matched=False)

    rc = mod.main(["--gate-2b", "--no-tests", "--json"])
    assert rc == 0
    rep = json.loads(capsys.readouterr().out)
    assert rep["ok"] is True
    assert rep["verdicts"] == {
        "deterministic_baselines": "PASS",
        "core_checks": "PASS",
        "gate_2b_reference": "DIFF",
    }
    assert rep["gate_2b"]["matched"] is False
    assert rep["gate_2b"]["index_readiness"]["mode"] == "cold-start"

    rc_strict = mod.main(["--gate-2b", "--strict-gate", "--no-tests", "--json"])
    assert rc_strict == 1
    rep_strict = json.loads(capsys.readouterr().out)
    assert rep_strict["ok"] is False
    assert rep_strict["strict_gate"] is True
    assert rep_strict["verdicts"]["deterministic_baselines"] == "PASS"
    assert rep_strict["verdicts"]["core_checks"] == "PASS"
    assert rep_strict["verdicts"]["gate_2b_reference"] == "DIFF"


def test_preindex_runs_before_gate_and_reports_readiness(monkeypatch, capsys, tmp_path):
    mod = _load_reproduce()
    _stub_adapters(mod, monkeypatch, gate_matched=True)
    vault = tmp_path / "vault"
    vault.mkdir()
    for i in range(4):
        (vault / f"p{i}.md").write_text(f"# Note {i}\nbody\n", encoding="utf-8")
    monkeypatch.setattr(mod, "HELDOUT3_VAULT", vault)

    called = {"preindex": 0}

    def fake_preindex(v, tmp_dir, cache_dir):
        called["preindex"] += 1
        digest = hashlib.sha1(str(v.resolve()).encode("utf-8")).hexdigest()[:12]
        con = sqlite3.connect(cache_dir / f"semantic-{digest}.sqlite")
        con.execute("CREATE TABLE pages(rel TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER)")
        con.executemany("INSERT INTO pages VALUES (?, 1, 10)", [(f"p{i}.md",) for i in range(4)])
        con.commit()
        con.close()
        return True, 0.42, "semantic: 4 pages embedded, 0 dropped in 0s"

    monkeypatch.setattr(mod, "_preindex_semantic", fake_preindex)

    rc = mod.main(["--gate-2b", "--preindex", "--strict-gate", "--no-tests", "--json"])
    assert rc == 0
    assert called["preindex"] == 1
    rep = json.loads(capsys.readouterr().out)
    ir = rep["gate_2b"]["index_readiness"]
    assert ir["mode"] == "preindexed"
    assert ir["before"]["embedded"] == 4 and ir["before"]["total"] == 4 and ir["before"]["ready"] is True
    assert ir["after"]["embedded"] == 4 and ir["after"]["total"] == 4 and ir["after"]["ready"] is True
    assert ir["preindex_elapsed_s"] == 0.42
    assert rep["verdicts"]["gate_2b_reference"] == "EXACT"


def test_semantic_index_stats_counts_partial_and_full(tmp_path):
    mod = _load_reproduce()
    vault = tmp_path / "vault"
    vault.mkdir()
    for i in range(5):
        (vault / f"doc{i}.md").write_text("hello\n", encoding="utf-8")
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()

    s0 = mod._semantic_index_stats(vault, cache_dir)
    assert (s0["embedded"], s0["total"], s0["ready"]) == (0, 5, False)
    assert isinstance(s0["fastembed_in_python"], bool)

    digest = hashlib.sha1(str(vault.resolve()).encode("utf-8")).hexdigest()[:12]
    con = sqlite3.connect(cache_dir / f"semantic-{digest}.sqlite")
    con.execute("CREATE TABLE pages(rel TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER)")
    con.executemany("INSERT INTO pages VALUES (?, 1, 6)", [("doc0.md",), ("doc1.md",), ("doc2.md",)])
    con.commit()
    con.close()

    s1 = mod._semantic_index_stats(vault, cache_dir)
    assert (s1["embedded"], s1["total"], s1["ready"]) == (3, 5, False)
