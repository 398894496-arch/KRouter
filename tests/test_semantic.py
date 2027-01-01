"""Whole-vault semantic recall (semantic.py): what it embeds and when, what it finds, how recall fuses it, and that
recall is unchanged when it is off, missing or broken. A stand-in model that maps synonyms to the same direction, so no
download and no fastembed."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))

import recall_index as ri  # noqa: E402
import rerank  # noqa: E402
import semantic  # noqa: E402

AXES = [("deprecation", "drop", "retire", "sunset", "废弃"), ("coffee", "espresso", "咖啡"), ("deploy", "release", "发版")]


class Fake:
    def __init__(self):
        self.embedded: list[str] = []

    @staticmethod
    def vec(t: str):
        t = t.lower()
        v = [sum(t.count(w) for w in ax) for ax in AXES] + [0.05]
        return np.array(v, dtype=np.float32)

    def embed(self, texts, batch_size=8):
        self.embedded.extend(texts)
        return [self.vec(t) for t in texts]

    def query_embed(self, texts):
        return [self.vec(t) for t in texts]


@pytest.fixture()
def fake(monkeypatch, tmp_path):
    m = Fake()
    monkeypatch.setattr(semantic, "_STATE", {"ok": True, "m": m})
    monkeypatch.setattr(semantic, "_LIMITS", {})
    monkeypatch.setattr(rerank, "_STATE", {"ok": False})
    monkeypatch.delenv("KROUTER_SEMANTIC", raising=False)
    monkeypatch.setenv("KROUTER_CACHE_DIR", str(tmp_path / "cache"))
    return m


def write(vault: Path, rel: str, text: str) -> None:
    p = vault / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def vault_of(tmp_path: Path) -> Path:
    v = tmp_path / "vault"
    write(v, "Handbook/API deprecation.md", "---\ntitle: API deprecation\n---\nWe retire old fields after two minor versions.")
    write(v, "Handbook/Coffee.md", "# Coffee\n\nThe office espresso machine is on floor 3.")
    write(v, "Handbook/Release.md", "# Release\n\nWe deploy on Fridays after the tests pass.")
    write(v, "Private/passwords.md", "---\nsecret: true\n---\ndrop table retire sunset")
    return v


def indexed(v: Path):
    con = ri.connect(ri.cache_path(v))
    ri.refresh(v, con)
    return con


def test_sync_embeds_new_and_changed_pages_skips_secret_and_drops_removed(tmp_path, fake):
    v = vault_of(tmp_path)
    con = indexed(v)
    db = ri.cache_path(v)
    got = semantic.sync(v, con, db, None)
    assert got["embedded"] == 4 and got["waiting"] == 0
    assert not any("drop table" in t for t in fake.embedded)  # 机密页不算向量
    fake.embedded.clear()
    assert semantic.sync(v, con, db, None)["embedded"] == 0  # 没变的页不再算
    write(v, "Handbook/Coffee.md", "# Coffee\n\nThe espresso machine moved to floor 4.")
    (v / "Handbook/Release.md").unlink()
    ri.refresh(v, con)
    got = semantic.sync(v, con, db, None)
    assert got["embedded"] == 1 and got["dropped"] == 1
    assert any("floor 4" in t for t in fake.embedded)
    con.close()


def test_a_zero_budget_embeds_nothing(tmp_path, fake):
    v = vault_of(tmp_path)
    con = indexed(v)
    got = semantic.sync(v, con, ri.cache_path(v), 0)
    assert got == {"embedded": 0, "dropped": 0, "waiting": 4}
    with semantic.limits(budget=0):
        assert semantic.search(v, "sunset the field", con, ri.cache_path(v)) is None  # 什么都没算好：只用字面
    con.close()


def test_a_long_page_stops_on_time_between_batches_and_carries_on_next_time(tmp_path, fake, monkeypatch):
    v = tmp_path / "vault"
    write(v, "Log/day.md", "# Day\n\n" + "\n".join(f"line {i} " + "x" * 990 for i in range(20)))
    con = indexed(v)
    db = ri.cache_path(v)
    clock = {"t": 0.0}
    monkeypatch.setattr(semantic.time, "monotonic", lambda: clock["t"])
    real = fake.embed

    def slow(texts, batch_size=8):
        clock["t"] += 1.0  # 每批一秒
        return real(texts, batch_size)

    monkeypatch.setattr(fake, "embed", slow)
    total = len(semantic.page_passages(v, "Log/day.md"))
    assert total > 8
    got = semantic.sync(v, con, db, 1.5)  # 一页要算好几批：时间到了就停，不把整页算完
    assert got == {"embedded": 0, "dropped": 0, "waiting": 1}
    first = len(fake.embedded)
    assert first == 8  # 两批（每批 4 段）后停
    while semantic.sync(v, con, db, 1.5)["waiting"]:
        pass
    assert len(fake.embedded) == total  # 接着算，没有一段算两遍
    assert semantic.search(v, "line 3", con, db) is not None
    con.close()


def test_the_nightly_step_embeds_what_changed_and_is_off_without_the_extras(tmp_path, fake, monkeypatch, capsys):
    import json

    v = vault_of(tmp_path)
    assert semantic.main(["nightly", "--vault", str(v)]) == 0
    row = json.loads(capsys.readouterr().out)
    assert row["embed"] == "done" and row["embedded"] == 4 and row["waiting"] == 0
    monkeypatch.setattr(semantic, "_STATE", {"ok": False})
    assert semantic.main(["nightly", "--vault", str(v)]) == 0
    assert json.loads(capsys.readouterr().out) == {"embed": "off"}


def test_search_finds_the_page_in_other_words(tmp_path, fake):
    v = vault_of(tmp_path)
    con = indexed(v)
    got = semantic.search(v, "should we sunset that field", con, ri.cache_path(v), k=2)
    assert got[0][0] == "Handbook/API deprecation.md"
    assert "Private/passwords.md" not in [r for r, _ in got]
    con.close()


def test_recall_brings_a_page_that_shares_no_word(tmp_path, fake, monkeypatch):
    v = vault_of(tmp_path)
    res = ri.recall(v, "should we sunset that field", gate=False, assoc=False)
    assert res["hits"][0]["rel"] == "Handbook/API deprecation.md"
    assert res["hits"][0]["sem"] == 1
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    semantic._STATE.pop("ok", None)
    plain = ri.recall(v, "should we sunset that field", gate=False, assoc=False)
    assert "Handbook/API deprecation.md" not in [h["rel"] for h in plain["hits"]]


def test_zero_lexical_overlap_still_runs_semantic_for_host_and_gate_off(tmp_path, fake):
    """Even when zero query tokens appear anywhere in the vault (`qtok == []`), semantic recall still runs for
    `gate=False` (host_judge / Decision Gate candidates) while `gate=True` preserves lexical refusal and dead pages
    sink behind live ones."""
    v = tmp_path / "clean_vault"
    write(v, "Handbook/API deprecation.md", "---\ntitle: API deprecation\nstatus: active\n---\nWe retire old fields after two minor versions.")
    write(v, "Handbook/Old deprecation.md", "---\ntitle: Old deprecation\nstatus: superseded\n---\nWe used to drop old fields immediately.")
    write(v, "Handbook/Release.md", "# Release\n\nWe deploy on Fridays after the tests pass.")
    # "废弃" 在全库零字面出现（qtok == []），但向量落入 deprecation 语义轴
    gated = ri.recall(v, "什么时候废弃", gate=True, assoc=False)
    assert gated["confidence"] == "none"
    open_res = ri.recall(v, "什么时候废弃", gate=False, assoc=False)
    assert open_res["query_tokens"] == []
    assert open_res["hits"], "expected semantic candidates when qtok is empty and gate=False"
    assert open_res["hits"][0]["rel"] == "Handbook/API deprecation.md"
    assert open_res["hits"][0]["sem"] >= 1
    # 已被取代的旧页必须沉在现行页后面
    rels = [h["rel"] for h in open_res["hits"]]
    if "Handbook/Old deprecation.md" in rels:
        assert rels.index("Handbook/API deprecation.md") < rels.index("Handbook/Old deprecation.md")


def test_the_gate_still_weighs_words_only(tmp_path, fake, monkeypatch):
    v = vault_of(tmp_path)
    qs = ["should we sunset that field", "what is the espresso policy", "is the coffee on floor 3", "kubernetes upgrade"]
    on = [(ri.recall(v, q)["confidence"], ri.recall(v, q).get("margin")) for q in qs]
    monkeypatch.setenv("KROUTER_SEMANTIC", "0")
    semantic._STATE.pop("ok", None)
    off = [(ri.recall(v, q)["confidence"], ri.recall(v, q).get("margin")) for q in qs]
    assert on == off  # 拒答和置信度只看字面：语义找到的页不会把「库里没有」变成「有」


def test_fuse_is_reciprocal_rank_and_leaves_the_rest_in_order():
    lex = [{"rel": r} for r in ("a", "b", "c", "d")]
    got = ri.fuse(lex, ["d", "c"])
    assert [h["rel"] for h in got][:2] == ["d", "c"] or [h["rel"] for h in got][:2] == ["c", "d"]
    assert [h["rel"] for h in got if "sem" not in h] == ["a", "b"]
    assert ri.fuse(lex, ["zzz"]) is None


def test_a_broken_model_gives_lexical_recall(tmp_path, fake, monkeypatch):
    v = vault_of(tmp_path)

    class Broken(Fake):
        def query_embed(self, texts):
            raise RuntimeError("model gone")

    semantic.search(v, "warm", indexed(v), ri.cache_path(v))
    monkeypatch.setattr(semantic, "_STATE", {"ok": True, "m": Broken()})
    con = indexed(v)
    assert semantic.search(v, "sunset", con, ri.cache_path(v)) is None
    con.close()
    res = ri.recall(v, "we deploy on fridays", gate=False, assoc=False)
    assert res["hits"][0]["rel"] == "Handbook/Release.md"


# ---------- the extras' environment (semantic.py setup) ----------
import os  # noqa: E402
import subprocess  # noqa: E402

import krouter_home  # noqa: E402


def test_the_extras_python_is_found_unless_switched_off(tmp_path, monkeypatch):
    venv = tmp_path / "venv"
    monkeypatch.setenv("KROUTER_EXTRAS_VENV", str(venv))
    monkeypatch.setenv("KROUTER_NO_EXTRAS", "")
    assert krouter_home.extras_python() is None
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").write_text("")
    assert krouter_home.extras_python() == venv / "bin" / "python"
    monkeypatch.setenv("KROUTER_NO_EXTRAS", "1")
    assert krouter_home.extras_python() is None


@pytest.mark.skipif(os.name == "nt", reason="a POSIX shell script stands in for the environment's Python")
def test_the_launcher_prefers_the_extras_python(tmp_path):
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    fake = venv / "bin" / "python"
    fake.write_text('#!/bin/sh\ncase "$1" in -c) exit 0;; esac\necho "extras $KROUTER_EXTRAS_ACTIVE $*"\n')
    fake.chmod(0o755)
    script = f'. "{REPO}/skill/krouter/scripts/pyfind.sh"; krouter_exec_python hello.py a'
    env = {**os.environ, "KROUTER_EXTRAS_VENV": str(venv), "KROUTER_NO_EXTRAS": ""}
    out = subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True).stdout
    assert out.strip() == "extras 1 hello.py a"
    env["KROUTER_NO_EXTRAS"] = "1"
    out = subprocess.run(["sh", "-c", script + " 2>/dev/null; true"], env=env, capture_output=True, text=True).stdout
    assert "extras" not in out


def test_download_keeps_only_files_that_match(tmp_path, monkeypatch):
    import hashlib
    import io
    import urllib.request

    body = {"http://x/w": b"weights", "http://x/c": b"cfg", "http://x/bad": b"tampered"}
    calls = []

    def urlopen(url, timeout=60):
        calls.append(url)
        return io.BytesIO(body[url])

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    sha = hashlib.sha256(b"weights").hexdigest()
    assert semantic.download(tmp_path, [("onnx/model.onnx", "http://x/w", sha, None), ("config.json", "http://x/c", None, 3)]) == 0
    assert (tmp_path / "onnx/model.onnx").read_bytes() == b"weights"
    calls.clear()
    assert semantic.download(tmp_path, [("onnx/model.onnx", "http://x/w", sha, None)]) == 0
    assert calls == []  # 已经有、对得上：不再下
    assert semantic.download(tmp_path, [("x.onnx", "http://x/bad", sha, None)]) == 1
    assert not (tmp_path / "x.onnx").exists() and not (tmp_path / "x.onnx.part").exists()


def test_fetch_takes_the_half_precision_weights_under_the_local_name(monkeypatch):
    got = []
    monkeypatch.setattr(semantic, "download", lambda dest, files: got.extend(files) or 0)
    assert semantic.fetch("modelscope") == 0
    weights = [f for f in got if f[0] == "onnx/model.onnx"][0]
    assert weights[1].endswith("onnx/model_fp16.onnx") and weights[2] == semantic.SHA256["onnx/model.onnx"]
    assert semantic.model_dir().name.endswith("-fp16")


@pytest.mark.skipif(os.name == "nt", reason="the link is how POSIX venvs are made; Windows copies the launcher")
def test_a_venv_python_linked_to_this_python_still_counts_as_another_environment(tmp_path, monkeypatch):
    """On Linux and macOS `venv/bin/python` links to the Python that made it: the extras' environment is told apart by
    `sys.prefix`, not by the resolved interpreter path (or plain `python3` never switches and semantic recall stays off)."""
    venv = tmp_path / "venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").symlink_to(sys.executable)
    monkeypatch.setenv("KROUTER_EXTRAS_VENV", str(venv))
    monkeypatch.setenv("KROUTER_NO_EXTRAS", "")
    assert krouter_home.extras_python() is not None
    assert krouter_home.in_extras() is False  # 同一个解释器文件，但不在那个环境里：要切换
    monkeypatch.setattr(sys, "prefix", str(venv))
    assert krouter_home.in_extras() is True


def test_krouter_cli_exposes_semantic_subcommand():
    sys.path.insert(0, str(REPO / "sdk"))
    from krouter.cli import build_parser

    ns = build_parser().parse_args(["semantic", "status"])
    assert ns.cmd == "semantic" and ns.rest == ["status"]
    ns2 = build_parser().parse_args(["semantic", "setup", "--source=huggingface"])
    assert ns2.cmd == "semantic" and ns2.rest == ["setup", "--source=huggingface"]


def test_paraphrase_probe_lexical_baseline_runs_offline(tmp_path, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("paraphrase_probe_run", REPO / "bench/paraphrase_probe/run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    v = tmp_path / "vault"
    mod._build_vault(v)
    res = mod._eval_mode(v, tmp_path / "cache", use_semantic=False)
    assert res["available"] is True
    assert res["total"] == len(mod.QUERIES) == 24
    assert 0 <= res["top1_open"] <= res["top5_open"] <= res["total"]
    assert set(res["by_lang"]) == {"en", "zh", "cross"}


def test_semantic_skips_automation_log_and_prioritizes_small_rules(tmp_path, fake):
    """Generated automation logs (`type: automation-log` / `status: generated`, like 237 KB `记忆变更记录.md`)
    must not consume embedding budget or starve newly written small rule/correction pages."""
    v = tmp_path / "vault"
    (v / "90 系统文件/自动化").mkdir(parents=True)
    (v / "02 经验与方法").mkdir(parents=True)
    rule = v / "02 经验与方法/新发布门禁.md"
    rule.write_text("---\ntitle: 新发布门禁\nstatus: active\n---\n每次发布前必须先更新本机并在本机跑测零bug再发。\n", encoding="utf-8")
    auto_log = v / "90 系统文件/自动化/记忆变更记录.md"
    auto_log.write_text(
        "---\ntitle: 记忆变更记录\ntype: automation-log\nstatus: generated\n---\n" + ("- log entry\n" * 3000),
        encoding="utf-8",
    )
    assert semantic.page_passages(v, "90 系统文件/自动化/记忆变更记录.md") is None
    assert semantic.page_passages(v, "02 经验与方法/新发布门禁.md") is not None
    con = indexed(v)
    try:
        res = semantic.sync(v, con, ri.cache_path(v), budget=5.0)
        assert res["embedded"] >= 1
    finally:
        con.close()
