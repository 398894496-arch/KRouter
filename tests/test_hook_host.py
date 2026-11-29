"""`KROUTER_HOOK_HOST` (on by default; set 51's h2 with set 49's titles): when the per-message hook brings no page and
there is no reader to ask, it hands the names of the closest pages to the host in a marked note, and the host decides.
Off with `0`; never for a `#不记` session; never when a reader (`KROUTER_RECALL_JUDGE`) is configured."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from test_prompt_recall import _say, box  # noqa: F401  同一个库和钩子调用

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "skill/krouter/scripts"))
SAID = "下午我先去周会，回来以后你帮我把登录页的表单校验补上，再把按钮颜色统一一下"  # 钩子自己不递页（test_prompt_recall）


def _on(box):  # noqa: F811
    return {**box["env"], "KROUTER_HOOK_HOST": "1"}


def test_the_note_carries_set_51s_words_and_page_names(box):  # noqa: F811
    import recollect

    out = _say(box, SAID, env=_on(box))
    ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
    head, *rows = ctx.splitlines()
    assert head == recollect.HOST_HEAD["zh"] and 1 <= len(rows) <= recollect.HOST_K
    assert all(r.startswith("- ") and "〔" in r and r.endswith("〕") for r in rows)
    spec = importlib.util.spec_from_file_location("bench_candidates", REPO / "bench/subconscious/candidates.py")
    bench = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bench)
    assert recollect.HOST_HEAD == bench.HEAD and recollect.HOST_K == bench.K_HOST


def test_off_with_0_and_never_in_a_quiet_session(box):  # noqa: F811
    assert _say(box, SAID, env={**box["env"], "KROUTER_HOOK_HOST": "0"}) == ""
    assert _say(box, SAID + " #不记", env=_on(box)) == ""


def test_a_configured_reader_decides_instead(box):  # noqa: F811
    env = {**_on(box), "KROUTER_RECALL_JUDGE": "1", "KROUTER_JUDGE_KEY": "test-key",
           "KROUTER_JUDGE_URL": "http://127.0.0.1:9/none", "KROUTER_JUDGE_TIMEOUT": "0.5"}
    assert _say(box, SAID, env=env) == ""  # 问不到模型：什么都不说，也不改递名字
