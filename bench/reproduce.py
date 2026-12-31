#!/usr/bin/env python3
"""One-command deterministic reproduction of KRouter's published local benchmarks and checks.

Runs in an isolated temporary cache/state directory (never touches the host's query log or vault),
pins offline deterministic settings (`KROUTER_SEMANTIC=0`, `KROUTER_RERANK=0`, `KROUTER_DECISION_GATE=0`),
checks every measured count against the registered v3.4.0 baselines in `bench/memory_honesty/HELDOUT.md`,
and prints either a compact summary table, JSON (`--json`), or a GitHub-ready Markdown report (`--markdown`).

Examples:
    python3 bench/reproduce.py                  # offline heldout3 baselines + sync check + core tests
    python3 bench/reproduce.py --semantic       # also run offline paraphrase probe (lexical vs local embeddings)
    python3 bench/reproduce.py --gate-2b        # also run 100%-offline KRouter-Gate-2B (needs KROUTER_GATE_2B_URL)
    python3 bench/reproduce.py --gate-2b --preindex --strict-gate  # pre-index vault before Q1 & fail on Gate diff
    python3 bench/reproduce.py --markdown       # print a report ready to paste into issue #139
    python3 bench/reproduce.py --live-decision  # also run live gemini-decision-2 (requires GEMINI_API_KEY)
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUN_PY = ROOT / "bench/memory_honesty/run.py"
SEMANTIC_PY = ROOT / "skill/krouter/scripts/semantic.py"
HELDOUT3_VAULT = ROOT / "bench/memory_honesty/vault3"
SYNC_PY = ROOT / "scripts/sync_status.py"
CORE_TESTS = [
    "tests/test_local_gate.py",
    "tests/test_entity_and_superseded_isolation.py",
    "tests/test_v4_offline_single_tier.py",
    "tests/test_exec_gate.py",
    "tests/test_secrets.py",
    "tests/test_docs_status.py",
    "tests/test_server_json.py",
    "tests/test_reproduce.py",
]

# Registered v4.0.0 deterministic internal lexical base on `heldout3` (200 zh/en questions, strict Top-1)
EXPECTED = {
    "bm25": {
        "answerable_right": "83/120",
        "refused": "1/80",
        "wrong_citations": 116,
        "wrong_citation_rate": 0.583,
    },
    "bm25-floor": {
        "answerable_right": "67/120",
        "refused": "64/80",
        "wrong_citations": 18,
        "wrong_citation_rate": 0.212,
    },
    "krouter": {
        "answerable_right": "101/120",
        "refused": "48/80",
        "wrong_citations": 35,
        "wrong_citation_rate": 0.257,
        "correction_hit": "49/60",
        "current_hit": "52/60",
    },
}

LIVE_REFERENCE = {
    "answerable_right": "119/120",
    "refused": "79/80",
    "wrong_citations": 2,
    "wrong_citation_rate": 0.017,
}

GATE_2B_REFERENCE = {
    "answerable_right": "113/120",
    "refused": "79/80",
    "wrong_citations": 2,
    "wrong_citation_rate": 0.017,
}


def _git_short_head() -> str:
    try:
        out = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True, timeout=5)
        return out.strip()
    except Exception:
        return "unknown"


def _package_version() -> str:
    try:
        return json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    except Exception:
        return "unknown"


def _base_env(tmp_dir: str, *, allow_decision: bool = False, cache_dir: Path | None = None) -> dict[str, str]:
    env = dict(os.environ)
    if not allow_decision:
        for k in list(env):
            if k.endswith("_API_KEY"):
                env.pop(k, None)
    for k in ("KROUTER_GATE_2B_URL", "KROUTER_GATE_2B_PROFILE", "KROUTER_LOCAL_GATE", "KROUTER_LEGACY_CLOUD_GATE"):
        env.pop(k, None)
    env.update(
        PYTHONUTF8="1",
        KROUTER_CACHE_DIR=str(cache_dir if cache_dir is not None else Path(tmp_dir) / "cache"),
        KROUTER_STATE_DIR=str(Path(tmp_dir) / "state"),
        KROUTER_NO_QUERY_LOG="1",
        KROUTER_DENSE="0",
        KROUTER_SEMANTIC="0",
        KROUTER_RERANK="0",
        KROUTER_DECISION_GATE="1" if allow_decision else "0",
    )
    return env


def _semantic_index_stats(vault: Path, cache_dir: Path) -> dict:
    """Inspect embedded/total page counts for `vault` inside `cache_dir` without triggering writes."""
    digest = hashlib.sha1(str(vault.resolve()).encode("utf-8")).hexdigest()[:12]
    recall_db = cache_dir / f"recall-{digest}.sqlite"
    sem_db = cache_dir / f"semantic-{digest}.sqlite"

    total = 0
    if recall_db.is_file():
        try:
            con = sqlite3.connect(f"file:{recall_db}?mode=ro", uri=True)
            try:
                total = int(con.execute("SELECT COUNT(*) FROM files").fetchone()[0])
            finally:
                con.close()
        except sqlite3.Error:
            total = 0
    if total == 0 and vault.is_dir():
        total = sum(
            1
            for p in vault.rglob("*.md")
            if p.is_file() and not any(part.startswith(".") for part in p.relative_to(vault).parts)
        )

    embedded = 0
    if sem_db.is_file():
        try:
            con = sqlite3.connect(f"file:{sem_db}?mode=ro", uri=True)
            try:
                embedded = int(con.execute("SELECT COUNT(*) FROM pages").fetchone()[0])
            finally:
                con.close()
        except sqlite3.Error:
            embedded = 0

    return {
        "embedded": embedded,
        "total": total,
        "ready": bool(total > 0 and embedded >= total),
        "fastembed_in_python": importlib.util.find_spec("fastembed") is not None,
    }


def _preindex_semantic(vault: Path, tmp_dir: str, cache_dir: Path) -> tuple[bool, float, str]:
    """Explicitly embed all pages of `vault` into `cache_dir` before question 1."""
    t0 = time.monotonic()
    env = _base_env(tmp_dir, allow_decision=False, cache_dir=cache_dir)
    env["KROUTER_SEMANTIC"] = "1"
    proc = subprocess.run(
        [sys.executable, str(SEMANTIC_PY), "build", str(vault)],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    elapsed = round(time.monotonic() - t0, 2)
    msg = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, elapsed, msg


def _answerable_right(res: dict) -> str:
    c_hit, c_tot = (int(x) for x in res["correction_hit"].split("/"))
    r_hit, r_tot = (int(x) for x in res["current_hit"].split("/"))
    return f"{c_hit + r_hit}/{c_tot + r_tot}"


def _run_adapter(
    adapter: str,
    tmp_dir: str,
    *,
    live: bool = False,
    gate_2b_url: str = "",
    cache_dir: Path | None = None,
) -> dict:
    t0 = time.monotonic()
    cmd = [sys.executable, str(RUN_PY), "--set", "heldout3", "--adapter", adapter, "--by-lang"]
    env = _base_env(tmp_dir, allow_decision=live, cache_dir=cache_dir)
    if gate_2b_url:
        env["KROUTER_GATE_2B_URL"] = gate_2b_url
        env["KROUTER_SEMANTIC"] = "1"
        env["KROUTER_LOCAL_GATE"] = "1"
        env["KROUTER_BENCH_REUSE_CACHE"] = "1"
    proc = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{adapter} failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")
    data = json.loads(proc.stdout)
    data["answerable_right"] = _answerable_right(data)
    data["elapsed_s"] = round(time.monotonic() - t0, 2)
    return data


def _matches_expected(actual: dict, expected: dict) -> tuple[bool, list[str]]:
    diffs = []
    for k, want in expected.items():
        got = actual.get(k)
        if k == "wrong_citation_rate":
            if round(float(got), 3) != round(float(want), 3):
                diffs.append(f"{k}: got {got}, expected {want}")
        elif got != want:
            diffs.append(f"{k}: got {got!r}, expected {want!r}")
    return (not diffs), diffs


def _run_sync_check() -> tuple[bool, str]:
    proc = subprocess.run([sys.executable, str(SYNC_PY), "--check"], cwd=ROOT, capture_output=True, text=True)
    out = (proc.stdout + proc.stderr).strip()
    return proc.returncode == 0, out


def _run_core_tests(tmp_dir: str) -> tuple[str, str]:
    if importlib.util.find_spec("pytest") is None:
        return "skipped", "pytest not installed in current Python environment"
    cmd = [sys.executable, "-m", "pytest", "-q", *CORE_TESTS]
    proc = subprocess.run(cmd, cwd=ROOT, env=_base_env(tmp_dir), capture_output=True, text=True)
    summary = (proc.stdout + proc.stderr).strip().splitlines()
    tail = summary[-1] if summary else ""
    return ("passed" if proc.returncode == 0 else "failed"), tail


def _run_paraphrase_probe(*, use_gate_2b: bool = False) -> dict:
    probe_py = ROOT / "bench/paraphrase_probe/run.py"
    cmd = [sys.executable, str(probe_py), "--json"]
    if use_gate_2b:
        cmd.append("--gate-2b")
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=240)
    if proc.returncode != 0:
        raise RuntimeError(f"paraphrase_probe failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")
    return json.loads(proc.stdout)


def _run_entity_isolation(*, use_gate_2b: bool = False) -> dict:
    ent_py = ROOT / "bench/entity_isolation/run.py"
    cmd = [sys.executable, str(ent_py), "--json"]
    if use_gate_2b:
        cmd.append("--gate-2b")
    proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=120)
    if proc.returncode != 0:
        raise RuntimeError(f"entity_isolation failed (exit {proc.returncode}):\n{proc.stderr or proc.stdout}")
    return json.loads(proc.stdout)


def _format_markdown(report: dict) -> str:
    env = report["environment"]
    lines = [
        f"## KRouter reproduction report — v{env['version']} (`{env['commit']}`)",
        "",
        f"- **OS:** {env['os']} ({env['arch']})",
        f"- **Python:** {env['python']}",
        f"- **Mode:** deterministic offline baselines"
        + (" + live `gemini-decision-2`" if report.get("live_decision") else " (no external API calls)"),
        "",
        "| Adapter (`heldout3`, strict Top-1) | Answerable right | Refused | Wrong citations | Match registered | Time |",
        "|---|---:|---:|---:|:---:|---:|",
    ]
    for name in ("bm25", "bm25-floor", "krouter"):
        row = report["adapters"][name]
        status = "EXACT" if row["matched"] else "DIFF: " + "; ".join(row["diffs"])
        rate_pct = f"{row['wrong_citation_rate'] * 100:.1f}%"
        lines.append(
            f"| `{name}` | `{row['answerable_right']}` | `{row['refused']}` | `{row['wrong_citations']}/{row['answered']} ({rate_pct})` | {status} | {row['elapsed_s']}s |"
        )
    if report.get("gate_2b"):
        row = report["gate_2b"]
        rate_pct = f"{row['wrong_citation_rate'] * 100:.2f}%"
        status = "EXACT (Set 73)" if row["matched"] else "DIFF vs Set 73: " + "; ".join(row["diffs"])
        lines.append(
            f"| `krouter-gate-2b` (offline) | `{row['answerable_right']}` | `{row['refused']}` | `{row['wrong_citations']}/{row['answered']} ({rate_pct})` | {status} | {row['elapsed_s']}s |"
        )
    if report.get("live_decision"):
        row = report["live_decision"]
        rate_pct = f"{row['wrong_citation_rate'] * 100:.1f}%"
        status = "EXACT (Set 66)" if row["matched"] else "DIFF vs Set 66: " + "; ".join(row["diffs"])
        lines.append(
            f"| `krouter-decision` (live) | `{row['answerable_right']}` | `{row['refused']}` | `{row['wrong_citations']}/{row['answered']} ({rate_pct})` | {status} | {row['elapsed_s']}s |"
        )
    kr = report["adapters"]["krouter"]
    en, zh = kr["by_lang"]["en"], kr["by_lang"]["zh"]
    lines += [
        "",
        f"- **By language (`krouter` offline):** EN right `{_answerable_right(en)}`, refused `{en['refused']}`, wrong `{en['wrong_citation_rate']*100:.1f}%`; "
        f"ZH right `{_answerable_right(zh)}`, refused `{zh['refused']}`, wrong `{zh['wrong_citation_rate']*100:.1f}%`.",
        f"- **`scripts/sync_status.py --check`:** `{'PASS' if report['sync_check']['ok'] else 'FAIL'}` ({report['sync_check']['output']})",
        f"- **Core unit tests:** `{report['core_tests']['status']}` ({report['core_tests']['summary']})",
    ]
    if report.get("gate_2b") and report["gate_2b"].get("index_readiness"):
        ir = report["gate_2b"]["index_readiness"]
        bef, aft = ir["before"], ir["after"]
        extra = f", pre-index `{ir['preindex_elapsed_s']}s`" if ir.get("preindex_elapsed_s") is not None else ""
        if ir.get("preindex_error"):
            extra += f", pre-index note: `{ir['preindex_error']}`"
        elif ir["mode"] == "cold-start" and not aft.get("ready"):
            extra += "; pass `--preindex` to embed all pages before Q1"
        lines.append(
            f"- **Gate-2B semantic index readiness:** `{ir['mode']}` — "
            f"before `{bef['embedded']}/{bef['total']}`, after `{aft['embedded']}/{aft['total']}`{extra}"
        )
    verdicts = report.get("verdicts")
    if verdicts:
        lines.append(
            f"- **Verdicts:** deterministic baselines `{verdicts['deterministic_baselines']}` · "
            f"core checks `{verdicts['core_checks']}` · "
            f"Gate-2B reference `{verdicts['gate_2b_reference']}`"
        )
    if report.get("entity_isolation"):
        el = report["entity_isolation"]["lexical"]
        eg = report["entity_isolation"].get("gate_2b")
        line = (
            f"- **Entity isolation & superseded-body hiding (20q):** lexical `{el['right']}/20` "
            f"(superseded leaked `{el['superseded_body_leaked']}`)"
        )
        if eg:
            line += f"; `KRouter-Gate-2B` `{eg['right']}/20` (refused `{eg['refused']}`, wrong `{eg['wrong_citations']}`)"
        lines.append(line)
    if report.get("paraphrase_probe"):
        pp = report["paraphrase_probe"]
        lex, sem = pp["lexical"], pp["semantic"]
        lines += [
            "",
            f"### Offline paraphrase probe ({pp['pages']} bilingual pages, {pp['queries']} keyword-avoiding paraphrases, 0 API keys)",
            "",
            "| Offline Mode | Top-1 candidate (`gate=False`) | Top-5 pool (`host_judge:`) | Stale > Live | Time |",
            "|---|---:|---:|---:|---:|",
            f"| `lexical` (0-setup default) | `{lex['top1_open']}/{lex['total']}` | `{lex['top5_open']}/{lex['total']}` | `{lex['stale_above_live']}/{lex['changed_total']}` | {lex['elapsed_s']}s |",
        ]
        if sem.get("available"):
            lines.append(
                f"| `lexical + local semantic` (0 API key) | `{sem['top1_open']}/{sem['total']}` | `{sem['top5_open']}/{sem['total']}` | `{sem['stale_above_live']}/{sem['changed_total']}` | {sem['elapsed_s']}s |"
            )
        else:
            lines.append(f"| `lexical + local semantic` | skipped ({sem.get('reason')}) | — | — | — |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Reproduce KRouter's published heldout3 baselines and core checks in one command.")
    ap.add_argument("--gate-2b", action="store_true", help="also run offline KRouter-Gate-2B on heldout3 (needs KROUTER_GATE_2B_URL)")
    ap.add_argument("--gate-2b-url", default="", help="override KROUTER_GATE_2B_URL (e.g. http://127.0.0.1:18080)")
    ap.add_argument("--preindex", action="store_true", help="pre-embed the entire heldout3 vault before Q1 when running --gate-2b (matches Set 73 protocol)")
    ap.add_argument("--strict-gate", action="store_true", help="exit non-zero if --gate-2b differs from the registered Set 73 reference")
    ap.add_argument("--live-decision", action="store_true", help="also run live gemini-decision-2 on heldout3 (requires GEMINI_API_KEY)")
    ap.add_argument("--semantic", action="store_true", help="also run offline paraphrase probe comparing lexical vs local semantic embeddings")
    ap.add_argument("--no-tests", action="store_true", help="skip pytest core unit tests")
    ap.add_argument("--json", action="store_true", dest="as_json", help="emit structured JSON")
    ap.add_argument("--markdown", action="store_true", help="emit a GitHub-ready Markdown report for issue #139")
    args = ap.parse_args(argv)

    baselines_ok = True
    with tempfile.TemporaryDirectory(prefix="krouter-repro-") as tmp_dir:
        adapters: dict[str, dict] = {}
        for name in ("bm25", "bm25-floor", "krouter"):
            res = _run_adapter(name, tmp_dir, live=False)
            matched, diffs = _matches_expected(res, EXPECTED[name])
            res["matched"] = matched
            res["diffs"] = diffs
            adapters[name] = res
            if not matched:
                baselines_ok = False

        gate_2b_res = None
        if args.gate_2b:
            g_url = args.gate_2b_url or os.environ.get("KROUTER_GATE_2B_URL", "http://127.0.0.1:18080")
            gate_cache_dir = Path(tmp_dir) / "cache_gate2b"
            gate_cache_dir.mkdir(parents=True, exist_ok=True)
            preindex_elapsed = None
            preindex_error = ""
            if args.preindex:
                pre_ok, preindex_elapsed, pre_msg = _preindex_semantic(HELDOUT3_VAULT, tmp_dir, gate_cache_dir)
                if not pre_ok:
                    preindex_error = pre_msg.splitlines()[-1] if pre_msg else "semantic build failed"
            before_stats = _semantic_index_stats(HELDOUT3_VAULT, gate_cache_dir)
            gate_2b_res = _run_adapter(
                "krouter-gate-2b",
                tmp_dir,
                live=False,
                gate_2b_url=g_url,
                cache_dir=gate_cache_dir,
            )
            after_stats = _semantic_index_stats(HELDOUT3_VAULT, gate_cache_dir)
            matched, diffs = _matches_expected(gate_2b_res, GATE_2B_REFERENCE)
            gate_2b_res["matched"] = matched
            gate_2b_res["diffs"] = diffs
            gate_2b_res["index_readiness"] = {
                "mode": "preindexed" if args.preindex else "cold-start",
                "before": before_stats,
                "after": after_stats,
                **({"preindex_elapsed_s": preindex_elapsed} if preindex_elapsed is not None else {}),
                **({"preindex_error": preindex_error} if preindex_error else {}),
            }

        live_res = None
        if args.live_decision:
            live_res = _run_adapter("krouter-decision", tmp_dir, live=True)
            matched, diffs = _matches_expected(live_res, LIVE_REFERENCE)
            live_res["matched"] = matched
            live_res["diffs"] = diffs

        sync_ok, sync_out = _run_sync_check()

        if args.no_tests:
            test_status, test_summary = "skipped", "disabled via --no-tests"
        else:
            test_status, test_summary = _run_core_tests(tmp_dir)

        paraphrase_res = _run_paraphrase_probe(use_gate_2b=args.gate_2b) if (args.semantic or args.gate_2b) else None
        entity_res = _run_entity_isolation(use_gate_2b=args.gate_2b)

    core_checks_ok = sync_ok and (test_status != "failed")
    gate_verdict = (
        "skipped"
        if gate_2b_res is None
        else ("EXACT" if gate_2b_res["matched"] else "DIFF")
    )
    ok = baselines_ok and core_checks_ok
    if args.strict_gate:
        ok = ok and bool(gate_2b_res and gate_2b_res["matched"])

    verdicts = {
        "deterministic_baselines": "PASS" if baselines_ok else "FAIL",
        "core_checks": "PASS" if core_checks_ok else "FAIL",
        "gate_2b_reference": gate_verdict,
    }

    report = {
        "ok": ok,
        "strict_gate": bool(args.strict_gate),
        "verdicts": verdicts,
        "environment": {
            "version": _package_version(),
            "commit": _git_short_head(),
            "os": f"{platform.system()} {platform.release()}",
            "arch": platform.machine(),
            "python": platform.python_version(),
        },
        "adapters": adapters,
        "gate_2b": gate_2b_res,
        "live_decision": live_res,
        "paraphrase_probe": paraphrase_res,
        "entity_isolation": entity_res,
        "sync_check": {"ok": sync_ok, "output": sync_out},
        "core_tests": {"status": test_status, "summary": test_summary},
    }

    if args.as_json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    elif args.markdown:
        print(_format_markdown(report))
    else:
        print(_format_markdown(report))
        print("")
        print(
            "VERDICT [deterministic baselines]:",
            "PASS (all deterministic baselines matched registered v4.0.0 counts)" if baselines_ok else "FAIL (see diffs above)",
        )
        print(
            "VERDICT [core checks]:",
            "PASS" if core_checks_ok else "FAIL (sync_status or pytest failed)",
        )
        if gate_2b_res is not None:
            if gate_2b_res["matched"]:
                print("VERDICT [gate-2b reference]: EXACT (matched Set 73 reference)")
            else:
                suffix = " (failing due to --strict-gate)" if args.strict_gate else " (pass --strict-gate to fail exit code)"
                print(f"VERDICT [gate-2b reference]: DIFF vs Set 73{suffix}")

    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
