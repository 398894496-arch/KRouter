#!/usr/bin/env python3
"""Mention it and it comes to mind: what the prompt hook hands the agent when your message names something the vault
knows.

`session_hook.py prompt` calls `recollect()` on every message you send. It looks the message up on this machine, with
no model call, and when a phrase in it names a page it returns at most two pages: each page's conclusion (`how`), its
path, the phrase that brought it up and the path it came by. The hook hands them to the agent as context marked as
memory, not as something you said. When nothing matches it returns nothing and the hook prints nothing.

What counts as a mention, from most to least sure (`ROUTES`; the default is `DEFAULT_ROUTES`):

- `alias`: a name from the alias table (`canonical_sources.psv`), the same table and the same rules as the lock: the
  whole message is the alias, or the alias is inside it and carries it (four or more characters once spaces and
  punctuation are dropped, or half the message). A Latin alias must be whole words (`port` is not in `import`). A
  phrase two pages claim equally picks neither.
- `trigger`: a phrase from the trigger sidecars (`下意识触发词*.psv`: generated trigger words, and questions the
  nightly step learned from real lookups). Same matching, and a learned question counts only when the message repeats
  it.
- `recall`: full-text recall over the message, at `medium` or `high` confidence with the top page at least
  `RECALL_MARGIN` times the second, never a log page.

A name or trigger match also needs a second key: full-text recall over the whole message must not refuse it, or its
top page must match at least `GATE_STRONG` of the message's content words. A name inside a message about something
else ("a sunset header banner for my photography site") fails it. Recall reads the index as it is and never builds it
in the hook: `keep_index_fresh` updates it in a detached process at most every ten minutes, and until the first build
finishes nothing is brought.

On by default (`DEFAULT_ON`), together with the standing index the session-start hook hands over
(`compile_subconscious.standing_index`). Alone, on set 32's held-out half (`bench/memory_honesty/HELDOUT.md`), it
stayed quiet (1 of 24 should-be-quiet messages brought a page, no wrong or superseded page) but brought the right page
on only 7 of 24 mentions: people mostly say a thing in other words. With the index in front of the host (set 35), the
two together remembered 23 or 24 of 24 mentions and 12 of 12 changed rules on held-out, with 1 or 2 of 24 quiet
messages moving either layer, for both Haiku 5.5 and Sonnet 5.5.

Never brought: a page marked superseded (or retired, rejected, …), expired, not yet valid, or secret, and a page in
the knowledge base (`kb.py`: reference material, not something you decided; the standing index leaves it out too). A mention of an
old page brings the page that replaced it (`superseded_by`) and says an earlier page said otherwise; a page that
`supersedes` another says so too; a page with a later "⚠ 已改" line says what changed. Pages the brought page links to
come along as titles only.

Not matched: code fences, and lines that read like pasted code, logs, stack traces, diffs, commands or config (the hook
already drops blocks the app attached). A message over `PROSE_MAX` characters of prose is not matched at all.

Quiet: a page already brought in this session is not brought again unless its conclusion changed; at most
`PER_SESSION` pages per session. `KROUTER_RECALL_PROMPT=0` turns the prompt hook's lookup off (a comma list such as
`alias,trigger` picks the routes), `KROUTER_RECALL_INDEX=0` the standing index, `KROUTER_INJECT=0` both;
`KROUTER_RECALL_GATE=0` drops the second key (not advised). `KROUTER_RECALL_LEARN=1` turns on learning from what the
agent fetched (`learn_mentions.py`; off by default, set 36).

Every page brought is written to `~/.local/state/krouter/recalled.jsonl` (`KROUTER_STATE_DIR`): time, app and session,
the sentence (redacted, cut to 200 characters), the phrase, the route, the page. That file is what `why` and the
viewer read. It is outside the vault and never sent anywhere.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import zones  # noqa: E402
from canonical_lookup import DEAD_STATUSES, PARTICLES, in_force, load_rows, map_for, parse_frontmatter  # noqa: E402
from krouter_redact import is_secret_page, redact  # noqa: E402

ROUTES = ("alias", "trigger", "recall")
DEFAULT_ROUTES = ("alias", "trigger", "recall")
DEFAULT_ON = True  # 第 32 套钩子单独没过（想起 7/24）；第 35 套钩子加下意识索引两个宿主都过线：两层默认打开
PER_PROMPT = 2
PER_SESSION = 10
PROSE_MAX = 2000
HOW_MAX = 160
SENTENCE_MAX = 200
TRIGGER_GLOB = "下意识触发词*.psv"
LEARNED_MARK = "自学习"
PROVISIONAL_MARK = "待验证"  # learn_mentions.py 夜里从「钩子没递、宿主自己取了」学到的说法
KEEP_DAYS = 3
# 第二把钥匙：名字对上之后，这句话其余的词也要和库对得上（召回没拒答，或首条页对上至少这么多实词）
GATE = os.environ.get("KROUTER_RECALL_GATE", "1") != "0"
GATE_STRONG = 4
RECALL_CONF = ("medium", "high")
RECALL_MARGIN = 2.5
LOG_TYPES = {"log", "daily-log", "session", "session-excerpt", "correction-candidates"}


def routes() -> tuple[str, ...]:
    """The routes in force: `KROUTER_RECALL_PROMPT` (0 off, 1 the default routes, or a comma list), else the
    default."""
    if os.environ.get("KROUTER_INJECT") == "0":
        return ()
    raw = (os.environ.get("KROUTER_RECALL_PROMPT") or "").strip().lower()
    if raw in ("0", "off", "false", "no"):
        return ()
    if raw in ("", "1", "on", "true", "yes"):
        return DEFAULT_ROUTES if (raw or DEFAULT_ON) else ()
    return tuple(r for r in ROUTES if r in {p.strip() for p in raw.split(",")})


# ---------- what you typed, without what you pasted ----------

FENCE = re.compile(r"^[ \t]*(```|~~~).*?(^[ \t]*\1[^\n]*$|\Z)", re.S | re.M)
CJK = re.compile(r"[㐀-鿿]")
LOG_LINE = re.compile(
    r"^\s*(\[?\d{4}-\d{2}-\d{2}[T ]\d{1,2}:\d{2}|\[?\d{1,2}:\d{2}:\d{2}|Traceback \(most recent|File \"[^\"]+\", line \d+"
    r"|at [\w.$<>\[\]/]+[(:]|[\w.]*(Error|Exception|Warning)\b[:(]|(ERROR|WARN|WARNING|INFO|DEBUG|TRACE|FATAL|CRITICAL)\b"
    r"|(\+\+\+|---|@@) |diff --git|index [0-9a-f]{7,}|[+-](?![ +-])\S|[+-]\s+[A-Za-z_][\w.-]*:(\s|$)"
    r"|<{7}|={7}|>{7}|[\w.-]+\s+\|\s"
    r"|[$#%>] |>>> |\.\.\. |PS [A-Z]:\\|[A-Z]:\\|~?/[\w.-]+/[\w./-]+(:\d+)?\s*$)")
KEYWORD_LINE = re.compile(
    r"^\s*(import|from|def|class|return|const|let|var|function|func|package|public|private|protected|static|async|await"
    r"|if|elif|else|for|while|try|except|catch|finally|switch|case|resource|module|provider|variable)\b")
SQL_LINE = re.compile(r"^\s*(SELECT|INSERT|UPDATE|DELETE|CREATE|ALTER|DROP|WITH)\s")
CODE_LINE = re.compile(
    r"^\s*([{}\[\]<]|\"[\w.-]+\"\s*:|[A-Za-z_][\w.-]*\s*(=|:=|=>|->)\s*\S|[a-z_][\w.-]*:\s*\S*\s*$"
    r"|(apiVersion|kind|metadata|spec):"
    r"|(git|npm|pnpm|yarn|npx|pip3?|python3?|docker|kubectl|helm|curl|wget|terraform|psql|mysql|redis-cli|ssh|scp|brew"
    r"|sudo|apt|cargo)\s+[-\w./~\"'$]"
    r"|(go|make|cd|ls|cat|grep|echo|export|node)\s+[-./~$])")
SENTENCE = re.compile(r"([.?!。？！]\s*$|,\s|，)")
SYMBOLS = set("{}[]()<>;=|\\$&*`^~")


def code_like(line: str) -> bool:
    s = line.rstrip()
    if not s.strip():
        return False
    if s.startswith(("    ", "\t")) or LOG_LINE.match(s):
        return True
    if s.startswith("  ") and not CJK.search(s) and not SENTENCE.search(s):
        return True  # 缩进的配置、代码（「  GPU hours: 8」）
    n = sum(c in SYMBOLS for c in s)
    words = len(s.split())
    if CJK.search(s) and len(CJK.findall(s)) * 3 >= len(s.strip()):
        return False  # 以中文为主的行是你说的话（「if 明天还挂就回滚」也算）
    if n == 0 and words >= 5 and SENTENCE.search(s):
        return False  # 一句完整的英文：「terraform plan failed again, can you look?」
    if SQL_LINE.match(s) or CODE_LINE.match(s):
        return True
    if KEYWORD_LINE.match(s) and re.search(r"[:{;(=]\s*$|\(.*\)|=", s):
        return True
    return not CJK.search(s) and n >= 3 and n * 12 >= len(s)


def prose(text: str) -> str:
    """What the person wrote in their own words: code fences dropped, and lines that read like pasted code, logs or
    command output."""
    text = FENCE.sub("\n", text.replace("\r\n", "\n"))
    return "\n".join(ln for ln in text.split("\n") if not code_like(ln)).strip()


# ---------- matching ----------

def squash(text: str) -> tuple[str, list[int], set[int]]:
    """The lock's normalisation (`canonical_lookup.normalize`) with a map back to the text: (normalised, position in
    `text` of each kept character, positions in the normalised string where a word boundary sits)."""
    out: list[str] = []
    where: list[int] = []
    cut: set[int] = {0}
    gap = False
    for i, ch in enumerate(text):
        if ch in PARTICLES or ch.isspace() or unicodedata.category(ch).startswith(("P", "S")):
            gap = True
            continue
        if gap:
            cut.add(len(out))
            gap = False
        out.append(ch.lower())
        where.append(i)
    s = "".join(out)
    cut.add(len(s))
    for k in range(1, len(s)):
        if not (_latin(s[k - 1]) and _latin(s[k])):
            cut.add(k)
    return s, where, cut


def _latin(ch: str) -> bool:
    return ch.isascii() and ch.isalnum()


def norm(value: str) -> str:
    return squash(value)[0]


def carries(a: str, q: str) -> bool:
    """The lock's rule (`canonical_lookup.carries`): a short name inside a long message is not what it is about."""
    return a == q or len(a) >= 4 or len(a) * 2 >= len(q)


def spans(a: str, s: str, cut: set[int]) -> list[tuple[int, int]]:
    out, i = [], s.find(a)
    while i >= 0:
        if i in cut and i + len(a) in cut:
            out.append((i, i + len(a)))
        i = s.find(a, i + 1)
    return out


SENT_END = re.compile(r"[。！？!?；;\n]|(?<=[.])\s")


def sentence_at(text: str, pos: int) -> str:
    start = 0
    for m in SENT_END.finditer(text):
        if m.end() <= pos:
            start = m.end()
        else:
            end = m.end()
            break
    else:
        end = len(text)
    return re.sub(r"\s+", " ", text[start:end]).strip()


# ---------- the vault side ----------

def _trigger_files(vault: Path) -> list[Path]:
    system = zones.path(vault, "90 系统文件")
    return sorted(system.rglob(TRIGGER_GLOB)) if system.is_dir() else []


def _sources(vault: Path) -> list[Path]:
    mp = map_for(vault)
    return ([mp] if mp.is_file() else []) + _trigger_files(vault)


def _entries_cache(vault: Path) -> Path:
    """Next to the recall index (`recall_index.cache_path`, same folder and key), without importing it."""
    base = Path(os.environ.get("KROUTER_CACHE_DIR") or Path.home() / ".cache" / "krouter")
    return base / f"mentions-{hashlib.sha1(str(vault.resolve()).encode('utf-8')).hexdigest()[:12]}.marshal"


def entries(vault: Path) -> list[tuple]:
    """Every phrase that can bring a page: alias rows (with their anchor) and trigger lines, normalised. Compiled once
    and kept next to the recall index, keyed by each source file's size and modification time, so a message does not
    re-read a 10,000-line trigger file."""
    key = str(vault)
    if key in _ENTRIES:
        return _ENTRIES[key]
    files = _sources(vault)
    stamp = []
    for f in files:
        try:
            st = f.stat()
            stamp.append([str(f), st.st_mtime_ns, st.st_size])
        except OSError:
            pass
    cache = _entries_cache(vault)
    try:
        import marshal

        got = marshal.loads(cache.read_bytes())
        if got[0] == ENTRIES_VERSION and got[1] == stamp:
            _ENTRIES[key] = got[2]
            return got[2]
    except (OSError, ValueError, EOFError, TypeError, IndexError):
        pass
    out = _compile(vault, files)
    try:
        import marshal

        cache.parent.mkdir(parents=True, exist_ok=True)
        tmp = cache.with_name(cache.name + f".{os.getpid()}.tmp")
        tmp.write_bytes(marshal.dumps((ENTRIES_VERSION, stamp, out)))
        os.replace(tmp, cache)
    except (OSError, ValueError):
        pass
    _ENTRIES[key] = out
    return out


FIELDS = ("route", "a", "word", "rel", "anchor", "id", "learned", "provisional")  # 每条短语是这样一个元组（缓存里也是）


ENTRIES_VERSION = 4


def _compile(vault: Path, files: list[Path]) -> list[tuple]:
    out: list[tuple] = []
    mp = map_for(vault)
    if mp.is_file():
        try:
            rows = load_rows(mp)
        except ValueError:
            rows = []
        for case_id, aliases, source, anchor in rows:
            for alias in aliases:
                a = norm(alias)
                if a:
                    out.append(("alias", a, alias, source, anchor, case_id, False, False))
    for f in files:
        if f == mp:
            continue
        learned = LEARNED_MARK in f.name
        provisional = PROVISIONAL_MARK in f.name
        try:
            lines = f.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            if not line or line.startswith("#") or line.count("|") != 1:
                continue
            rel, words = (p.strip() for p in line.split("|"))
            for w in ([words] if learned else words.split(";")):
                a = norm(w)
                if a and (not learned or len(a) >= 6):
                    out.append(("trigger", a, w.strip(), rel, "", "", learned, provisional))
    return out


_ENTRIES: dict[str, list[tuple]] = {}
_PAGES: dict[str, tuple[dict, str] | None] = {}


def page(vault: Path, rel: str) -> tuple[dict, str] | None:
    """(frontmatter, body) of a vault page, or None when it is missing."""
    if rel in _PAGES:
        return _PAGES[rel]
    p = vault / rel
    got = None
    if p.is_file():
        try:
            text = p.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
        except OSError:
            text = None
        if text is not None:
            fm = parse_frontmatter(p)
            body = text.split("---", 2)[2] if text.startswith("---") and text.count("---") >= 2 else text
            got = (fm, body)
    _PAGES[rel] = got
    return got


LINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")


def resolve(vault: Path, target: str, near: str = "", anywhere: bool = True) -> str:
    """The vault path a `[[link]]` names: next to `near` first, then at the top, then (with `anywhere`) by file name
    anywhere in the vault, which walks it once per process."""
    name = target.strip().strip('"').strip("'")
    m = LINK.search(name)
    name = (m.group(1) if m else name).strip()
    if not name:
        return ""
    if not name.endswith(".md"):
        name += ".md"
    if near:
        cand = (Path(near).parent / name).as_posix()
        if (vault / cand).is_file():
            return cand
    if (vault / name).is_file():
        return name
    if not anywhere:
        return ""
    return _by_name(vault).get(Path(name).name, "")


_NAMES: dict[str, dict[str, str]] = {}


def _by_name(vault: Path) -> dict[str, str]:
    key = str(vault)
    if key not in _NAMES:
        names: dict[str, str] = {}
        for root, dirs, files in os.walk(vault):
            dirs[:] = [d for d in dirs if not d.startswith(".")]
            for f in files:
                if f.endswith(".md"):
                    names.setdefault(f, (Path(root) / f).relative_to(vault).as_posix())
        _NAMES[key] = names
    return _NAMES[key]


def alive(fm: dict, today: date) -> bool:
    return in_force(fm, today)[0]


def secret(vault: Path, rel: str, fm: dict) -> bool:
    return is_secret_page(zones.canon(vault, rel), fm)


def current(vault: Path, rel: str, today: date) -> tuple[str, str] | None:
    """(page to bring, the older page it stands in for or ""): a live page is itself; a replaced page is the page that
    replaced it (`superseded_by`, followed at most three steps), when that one is live; anything else is None."""
    import kb

    seen = []
    for _ in range(4):
        got = page(vault, rel)
        if got is None:
            return None
        if kb.reason(vault, rel):
            return None  # 知识库的页是参考资料，不当成「定过的事」递给宿主（kb.py）
        fm = got[0]
        if alive(fm, today):
            return (rel, seen[0] if seen else "") if not secret(vault, rel, fm) else None
        if (fm.get("status") or "").strip().lower() not in DEAD_STATUSES:
            return None  # 过期、还没生效：不递，也不顺着找
        nxt = resolve(vault, fm.get("superseded_by", ""), rel)
        if not nxt or nxt in seen or nxt == rel:
            return None
        seen.append(rel)
        rel = nxt
    return None


CHANGED_LINE = re.compile(r"⚠\s*(已改|changed)\s*[（(]([^）)]*)[）)]\s*[：:]\s*(.+)")


def gist(body: str) -> str:
    import recall_index as ri

    out = ""
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "|", "```", "<", "![", "%%")):
            continue
        cleaned = ri._clean(line)
        if len(cleaned) < 8 or ri.STATUS_LINE_RE.match(cleaned):
            continue
        out = (out + " " + cleaned).strip() if out else cleaned
        if len(out) >= HOW_MAX * 0.6:
            break
    return out


def cut(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def describe(vault: Path, rel: str, anchor: str, older: str, today: date) -> dict:
    fm, body = page(vault, rel) or ({}, "")
    how = fm.get("how") or anchor or gist(body) or fm.get("title") or Path(rel).stem
    notes = []
    changed = [m for m in CHANGED_LINE.finditer(body)]
    if changed:
        m = changed[-1]
        notes.append(("changed", f"{m.group(2).strip()}: {LINK.sub(lambda x: x.group(1), m.group(3)).strip()}"))
    old = older or resolve(vault, fm.get("supersedes", ""), rel)
    if old:
        notes.append(("older", zones.canon(vault, old)))
    links = []
    for m in LINK.finditer(body):
        r = resolve(vault, m.group(1), rel, anywhere=False)  # 只是带个标题：不为它走遍整个库
        if r and r not in (rel, old) and r not in links:
            got = page(vault, r)
            if got and alive(got[0], today) and not secret(vault, r, got[0]):
                links.append(r)
        if len(links) >= 2:
            break
    return {"rel": zones.canon(vault, rel), "real": rel, "how": cut(redact(how), HOW_MAX), "notes": notes,
            "related": [Path(r).stem for r in links]}


def recollect(vault: Path, text: str, use: tuple[str, ...] | None = None, today: date | None = None) -> list[dict]:
    """Pages the message names, best first, at most PER_PROMPT: [{rel, how, notes, related, route, word, sentence}]."""
    use = routes() if use is None else use
    if not use:
        return []
    today = today or date.today()
    said = prose(text)
    if not said or len(said) > PROSE_MAX:
        return []
    s, where, cuts = squash(said)
    if not s:
        return []
    found: list[dict] = []
    for row in entries(vault):
        a = row[1]
        if a not in s or row[0] not in use or not (row[6] or carries(a, s)):
            continue
        e = dict(zip(FIELDS, row))
        for sp in spans(a, s, cuts):
            found.append({**e, "span": sp})
    hits = _choose(vault, found, today)
    res = None
    if hits and GATE:
        res = _ranked(vault, said)
        if res is None or not (res.get("confidence") != "none" or (res.get("strong") or 0) >= GATE_STRONG):
            hits = []  # 名字对上了，这句话的其他词却和库对不上：多半说的是别的事
    if "recall" in use and len(hits) < PER_PROMPT:
        res = res or _ranked(vault, said)
        hits += _recall_hits(vault, res, today, {h["real"] for h in hits})
    if "recall" in use and len(hits) < PER_PROMPT:
        hits += _reranked_hits(vault, said, today, {h["real"] for h in hits})
    out = []
    brought_cold = [h for h in hits[:PER_PROMPT] if h.get("cold")]
    if brought_cold:
        import hot

        hot.warm_again(vault, [hot.key(h["a"], zones.canon(vault, h["rel"])) for h in brought_cold])  # 用到了：当场恢复
    for h in hits[:PER_PROMPT]:
        pos = where[h["span"][0]] if h.get("span") else 0
        d = describe(vault, h["real"], h.get("anchor", ""), h.get("older", ""), today)
        d.update(route=h["route"], word=h["word"], sentence=cut(redact(sentence_at(said, pos)), SENTENCE_MAX),
                 provisional=bool(h.get("provisional")))
        out.append(d)
    return out


def _choose(vault: Path, found: list[dict], today: date) -> list[dict]:
    """One hit per page. Longer phrases win where they overlap; a span two live pages claim equally brings neither;
    alias before trigger, then the longer phrase."""
    live = []
    for f in found:
        cur = current(vault, f["rel"], today)
        if cur is None:
            continue
        rel, older = cur
        if rel != f["rel"]:
            f = {**f, "anchor": "", "older": older}  # 旧页的锚点说的是旧结论：换成新页后不能再用
        live.append({**f, "real": rel})
    # 同一段文字：最长的那个短语说了算；它对应两个不同的页就都不递（锁不能猜）
    live.sort(key=lambda f: (-(f["span"][1] - f["span"][0]), f["route"] != "alias", bool(f.get("older"))))
    taken: list[tuple[int, int]] = []
    by_page: dict[str, dict] = {}
    blocked: set[tuple[int, int]] = set()
    for f in live:
        sp = f["span"]
        if sp in blocked:
            continue
        same = [g for g in live if g["span"] == sp and g["real"] != f["real"]
                and (g["route"] == f["route"] or g["route"] == "alias")]
        if same:
            blocked.add(sp)
            continue
        if any(a < sp[1] and sp[0] < b and (a, b) != sp for a, b in taken):
            continue
        taken.append(sp)
        if f["real"] not in by_page:
            by_page[f["real"]] = f
    # 冷的触发词（hot.py：hot_days 天没递出过）排在同类后面，先让出每句话两页的位置；别名表是你的，不降
    import hot

    frozen = hot.cold_triggers(vault)
    for f in by_page.values():
        f["cold"] = f["route"] == "trigger" and hot.key(f["a"], zones.canon(vault, f["rel"])) in frozen
    return sorted(by_page.values(), key=lambda f: (f["route"] != "alias", f["cold"], -(f["span"][1] - f["span"][0]),
                                                   f["span"][0]))


HOOK_RERANK_BUDGET = 5.0  # 秒；钩子总超时 10 秒（hooks.json）
HOOK_RERANK = "0"  # 第 45 套开发半：钩子里重排对候选没有帮助（40/20 对 40/20），还要多 3 秒
HOOK_PAGES = 10  # `KROUTER_HOOK_RERANK=0`：钩子里不做段落重排
_RANKED: dict = {}  # 同一句话在一次钩子里会被问两回（钩子自己的全文一路、给模型挑候选）：只查一遍


def _ranked(vault: Path, said: str) -> dict | None:
    """Full-text recall over the message, from the index as it is (never rebuilt here: this runs on every message)."""
    import recall_index as ri

    if not ri.cache_path(vault).is_file():
        return None
    try:
        st = ri.cache_path(vault).stat()
    except OSError:
        return None
    key = (str(vault), said, st.st_mtime_ns, st.st_size)  # 索引一变就重查
    if _RANKED.get("key") == key:
        return _RANKED["res"]
    try:
        import rerank

        # 钩子有固定超时：段落重排每页只读最好的一段，连加载模型最多 HOOK_RERANK_BUDGET 秒，超了就用关键词排序
        try:
            budget = float(os.environ.get("KROUTER_HOOK_RERANK_BUDGET") or HOOK_RERANK_BUDGET)
        except ValueError:
            budget = HOOK_RERANK_BUDGET
        import semantic

        hook_rr = os.environ.get("KROUTER_HOOK_RERANK", HOOK_RERANK).strip() != "0"
        # 语义一路在钩子里只用已经算好的向量（新页由查询、夜间任务或 semantic.py build 补算），不在这里现算
        with rerank.limits(passages=1, budget=budget, off=not hook_rr), semantic.limits(budget=0):
            # 前 10 页：直接递页只看第一页（_recall_hits），给宿主的候选要跳过日志、会话摘录后还剩三页（语义一路
            # 会带来这类页）
            res = ri.recall(vault, said, limit=HOOK_PAGES, refresh_first=False, assoc=False, conflict=True)
    except Exception:  # noqa: BLE001
        res = None
    _RANKED.update(key=key, res=res)
    return res


THIN_STRONG = 2


def _titled(vault: Path, rel: str, terms: list[str]) -> bool:
    """Whether one of the message's terms is in the page's title or file name, as the recall index holds them."""
    import sqlite3

    import recall_index as ri

    terms = [t for t in terms if not t.isdigit()]
    if not terms:
        return False
    try:
        con = sqlite3.connect(f"file:{ri.cache_path(vault)}?mode=ro", uri=True, timeout=60)
        try:
            row = con.execute("SELECT rid FROM files WHERE rel = ?", (rel,)).fetchone()
            if not row:
                return False
            marks = ",".join("?" * len(terms))
            return con.execute(f"SELECT 1 FROM vinst WHERE term IN ({marks}) AND doc = ? AND col = 'title' LIMIT 1",
                               terms + [row[0]]).fetchone() is not None
        finally:
            con.close()
    except sqlite3.Error:
        return False


def _recall_hits(vault: Path, res: dict | None, today: date, have: set[str]) -> list[dict]:
    import recall_index as ri

    allowed = ("high",) if ri.strict_on(vault) else RECALL_CONF  # 严格模式：全文召回只递有直接依据的页
    if not res or not res.get("hits") or res.get("partial") or res.get("confidence") not in allowed:
        return []
    top = res["hits"][0]
    if top.get("tier") in ("log", "dead") or (res.get("margin") or 0) < RECALL_MARGIN:
        return []
    if (res.get("strong") or 0) < THIN_STRONG and not _titled(vault, top["rel"], res.get("query_tokens") or []):
        return []  # 这句话只有一个实词对上了这一页（或一个都没有），而且不是这页的名字：多半是碰巧
    real = zones.real(vault, top["rel"])
    cur = current(vault, real, today)
    if cur is None or cur[0] in have:
        return []
    if (page(vault, cur[0]) or ({}, ""))[0].get("type", "").lower() in LOG_TYPES:
        return []  # 日记、会话摘录是线索，不是结论：不靠全文召回递
    older = ""
    for c in res.get("conflict") or []:
        if isinstance(c, dict) and c.get("older"):
            older = zones.real(vault, c["older"])
    return [{"route": "recall", "word": " ".join(res.get("query_tokens", [])[:4]), "rel": real, "real": cur[0],
             "anchor": "", "older": cur[1] or older}]


# ---------- the reranker decides (set 60) ----------
# 换了说法提到一件事，字面对不上，钩子原来只能不出声、把页名交给宿主。装了语义检索（semantic.py setup）以后，钩子再用
# 交叉编码重排给这句话和前 10 页各自最好的一段打分：第一名的分数够高、并且领先另一个主题的页够多，就直接递这一页。
# 门槛在第 45 套开发半上定（钩子单独 7 → 19 / 48，该安静的出声 3 / 48，错页 0），留出半见 HELDOUT 第 60 套。
# 不调模型、不发出去；没装就什么都不变。`KROUTER_HOOK_RERANKED=0` 关掉。
RERANKED_T = 0.14
RERANKED_D = 0.10
_RERANKED: dict = {}


def _has_hook_judge() -> bool:
    """Whether a stronger per-message model judge (`KRouter-Gate-2B` offline, or explicit judge) is active."""
    try:
        import local_gate

        if local_gate.gate_2b_available():
            return True
    except Exception:  # noqa: BLE001
        pass
    if judge_conf() is not None:
        return True
    if os.environ.get("KROUTER_LEGACY_CLOUD_GATE", "").strip().lower() in ("1", "true", "on"):
        try:
            import decision_gate

            return decision_gate.hook_conf() is not None
        except Exception:  # noqa: BLE001
            return False
    return False


def _reranked_hits(vault: Path, said: str, today: date, have: set[str]) -> list[dict]:
    raw_sw = os.environ.get("KROUTER_HOOK_RERANKED", "").strip().lower()
    if raw_sw in ("0", "off", "false", "no"):
        return []
    # 已开启更精准的模型裁判（decision_gate / recall_judge）时，除非显式强制打开，否则本地 reranked 让位、不再半路截胡
    if not raw_sw and _has_hook_judge():
        return []
    # 补齐短句门禁：与 candidates() 对齐，轻于 JUDGE_MIN_WEIGHT（约 6 个汉字）的日常短回复不触发语义重排弹窗
    if weight(said) < JUDGE_MIN_WEIGHT:
        return []
    try:
        import rerank
        import semantic

        if not (semantic.available() and rerank.available()):
            return []
        import recall_index as ri

        st = ri.cache_path(vault).stat()
        key = (str(vault), said, st.st_mtime_ns, st.st_size)
        if _RERANKED.get("key") == key:
            res = _RERANKED["res"]
        else:
            try:
                budget = float(os.environ.get("KROUTER_HOOK_RERANK_BUDGET") or HOOK_RERANK_BUDGET)
            except ValueError:
                budget = HOOK_RERANK_BUDGET
            with rerank.limits(passages=1, budget=budget), semantic.limits(budget=0):
                res = ri.recall(vault, said, limit=HOOK_PAGES, refresh_first=False, assoc=False, gate=False)
            _RERANKED.update(key=key, res=res)
    except Exception:  # noqa: BLE001
        return []

    def usable(rel: str) -> bool:
        if rel.startswith("90 系统文件/自动化/"):
            return False
        got = page(vault, zones.real(vault, rel))
        return got is not None and (got[0].get("type") or "").lower() not in LOG_TYPES

    hs = sorted((h for h in (res or {}).get("hits") or [] if h.get("rr") is not None and usable(h["rel"])),
                key=lambda h: -h["rr"])
    if not hs:
        return []

    def topic(rel: str) -> str:
        c = current(vault, zones.real(vault, rel), today)
        return c[0] if c else rel

    first = topic(hs[0]["rel"])
    second = next((h["rr"] for h in hs[1:] if topic(h["rel"]) != first), 0.0)
    if hs[0]["rr"] < RERANKED_T or hs[0]["rr"] - second < RERANKED_D:
        return []
    cur = current(vault, zones.real(vault, hs[0]["rel"]), today)
    if cur is None or cur[0] in have:
        return []
    return [{"route": "reranked", "word": " ".join((res.get("query_tokens") or [])[:4]),
             "rel": zones.real(vault, hs[0]["rel"]), "real": cur[0], "anchor": "", "older": cur[1] or ""}]


# ---------- a reader for what the hook cannot tell (sets 51 and 52) ----------
# 钩子不读句子，只比字面：分不清「换了说法在提这件事」和「随口一句、碰巧有相同的词」，所以门槛严了就安静，松了就乱出声。
# `KROUTER_RECALL_JUDGE=1`（默认关）：钩子自己什么都没递、手里又有字面最接近的几页时，问一次模型「这句话说的是哪一页，
# 都不是回 0」，它点了哪页就递哪页。要一把 key（`KROUTER_JUDGE_KEY`，没有就用 `DEEPSEEK_API_KEY`；环境变量或 keys 文件），
# 默认问 DeepSeek 的 `deepseek-flash`（`KROUTER_JUDGE_URL`、`KROUTER_JUDGE_MODEL` 换成任何兼容 chat completions 的接口）。
# 发出去的只有这句话的正文（脱敏后）和候选页的名字与一行结论；标了 `#不记` 的会话不问。超过 JUDGE_TIMEOUT 秒当没问过。
JUDGE_K = 5
JUDGE_MIN_WEIGHT = 12  # 一个汉字算 2、一个拉丁字母或数字算 1：比这轻的话（「好的」「go on」）没有可查的东西，不问
JUDGE_TIMEOUT = 5.0
JUDGE_MAX_DAILY = 0  # 0 = 不限次数（2026-11-27 维护者定）；想限就设 KROUTER_JUDGE_MAX
JUDGE_URL = "https://api.deepseek.com/chat/completions"
JUDGE_MODEL = "deepseek-flash"
JUDGE_LOG = "judge.jsonl"
JUDGE_MAX_TOKENS = 1500  # 这类快模型先想几十个 token 再答；给少了（16）只想不答，回来是空的。评测时就是 1500
JUDGE_ASK = {
    "zh": "下面是用户刚说的一句话，和记忆库里按字面最接近的几页（每页一行：名字：记的是什么）。判断这句话是不是在说其中某一页"
          "记的那件事：换了说法、没提名字也算；只是碰巧有相同的词、说的是别的事不算；粘贴的日志、代码、别人的话不算。\n"
          "只回答一个数字：是哪一页就回它的编号；都不是、或拿不准，回 0。不要解释。\n\n用户的话：{text}\n\n{pages}\n",
    "en": "Below are a message the user just sent and the pages of their memory vault closest to it by wording (one line "
          "each: name: what it records). Decide whether the message is about the matter one of the pages records: said "
          "another way or without the name counts; sharing a word while being about something else does not; pasted "
          "logs, code or someone else's words do not.\nAnswer with one number only: the page's number, or 0 when it is "
          "none of them or you are not sure. No explanation.\n\nThe message: {text}\n\n{pages}\n",
}


# `KROUTER_HOOK_HOST`（默认开，`0` 关）：钩子没递页、也没有模型可问时，把字面最接近的几页的名字随这句话交给宿主，
# 宿主（用户正在用的那个模型）自己决定取不取。第 51 套 h2（同时开着索引列全部页名）两个库全部过线。
HOST_K = 3
HOST_HEAD = {
    "zh": "KRouter 候选（按字面最接近这句话的几页，只有名字，没核对过，多半与这句话无关。只有这句话确实在说其中某一件事时"
          "才去取那一页；否则当这段不存在，回复里也不要提）：",
    "en": "KRouter candidates (the pages closest to this message by wording; names only, not checked, most likely "
          "unrelated. Fetch a page only if the message really is about that matter; otherwise act as if this note were "
          "not here and do not mention it):",
}


def host_on() -> bool:
    return os.environ.get("KROUTER_HOOK_HOST", "1").strip() != "0"


def host_note(vault: Path, text: str, today: date | None = None) -> str:
    """The note that hands the closest pages' names to the host, or "" (off, a light message, nothing close)."""
    if not host_on():
        return ""
    said = prose(text)
    cands = candidates(vault, said, set(), HOST_K, today)
    if not cands:
        return ""
    lang = "zh" if CJK.search(said) else "en"
    rows = [f"- {c['title']} 〔{c['real']}〕" if lang == "zh" else f"- {c['title']} [{c['real']}]" for c in cands]
    return "\n".join([HOST_HEAD[lang]] + rows)


def _setting(name: str) -> str:
    """An environment variable, else the same name in the keys file (`llm.keys_file()`)."""
    val = os.environ.get(name, "").strip()
    if val:
        return val
    try:
        import llm

        path = llm.keys_file()
        return llm._parse(path.read_text(encoding="utf-8", errors="replace")).get(name, "") if path.is_file() else ""
    except Exception:  # noqa: BLE001
        return ""


def judge_conf(switch: str = "KROUTER_RECALL_JUDGE") -> dict | None:
    """Where the question goes, or None when the tier is off or has no key. `switch` names the tier: the per-message
    hook's (`KROUTER_RECALL_JUDGE`) or the lookup's (`KROUTER_ASK_JUDGE`, `ask_reader.py`); key, address and cap are shared."""
    if os.environ.get(switch) != "1":
        return None
    key = _setting("KROUTER_JUDGE_KEY") or _setting("DEEPSEEK_API_KEY")
    if not key:
        return None

    def number(name: str, default: float) -> float:
        try:
            return float(os.environ.get(name, "") or default)
        except ValueError:
            return default

    return {"key": key, "url": _setting("KROUTER_JUDGE_URL") or JUDGE_URL, "model": _setting("KROUTER_JUDGE_MODEL") or JUDGE_MODEL,
            "timeout": max(0.5, number("KROUTER_JUDGE_TIMEOUT", JUDGE_TIMEOUT)), "cap": int(number("KROUTER_JUDGE_MAX", JUDGE_MAX_DAILY))}


def weight(text: str) -> int:
    return 2 * len(CJK.findall(text)) + len(re.findall(r"[A-Za-z0-9]", text))


def candidates(vault: Path, said: str, have: set[str], k: int = JUDGE_K, today: date | None = None) -> list[dict]:
    """The pages closest to the message by wording that the hook would be allowed to bring: [{rel, real, title, how}],
    at most k, best first. Its own full-text recall, the refusal gate ignored; in force, not a log or a session excerpt,
    not secret, not a knowledge-base page, not in `have`. A message lighter than JUDGE_MIN_WEIGHT gets none."""
    today = today or date.today()
    if not said or len(said) > PROSE_MAX or weight(said) < JUDGE_MIN_WEIGHT:
        return []
    res = _ranked(vault, said) or {}

    def allowed(rels, limit: int) -> list[dict]:
        got: list[dict] = []
        for rel, tier in rels:
            if tier in ("log", "dead"):
                continue
            canon = zones.canon(vault, rel)
            if canon.startswith("90 系统文件/自动化/"):
                continue  # 自动化机器页（变更记录、体检、订阅日志）不是用户定过的规则，不占裁判候选位
            cur = current(vault, zones.real(vault, rel), today)
            if cur is None or cur[0] in have or any(c["real"] == cur[0] for c in got):
                continue
            fm = (page(vault, cur[0]) or ({}, ""))[0]
            if (fm.get("type") or "").lower() in LOG_TYPES:
                continue
            d = describe(vault, cur[0], "", "", today)
            got.append({"rel": d["rel"], "real": cur[0], "how": d["how"],
                        "title": re.sub(r"\s+", " ", str(fm.get("title") or Path(cur[0]).stem)).strip()})
            if len(got) >= limit:
                break
        return got

    sem = _semantic_pages(vault, said)
    hits = res.get("hits") or []
    if sem:
        hits = sorted(hits, key=lambda h: -(h.get("score") or 0.0))  # 字面这一路按字面分数排，语义单独算一路
    out = allowed(((h["rel"], h.get("tier")) for h in hits), k)
    if sem:
        # 语义一路（semantic.py）：两边都先去掉不能当候选的页（日志、会话摘录、失效页），再按名次倒数合并（RRF）
        near = allowed(((r, None) for r in sem), k)
        score: dict[str, float] = {}
        pick: dict[str, dict] = {}
        for lst in (out, near):
            for i, c in enumerate(lst):
                score[c["real"]] = score.get(c["real"], 0.0) + 1.0 / (60 + i + 1)
                pick.setdefault(c["real"], c)
        out = [pick[r] for r in sorted(score, key=lambda r: -score[r])][:k]
    return out


def _semantic_pages(vault: Path, said: str) -> list[str]:
    """The semantic arm's closest pages to the message, from what is already embedded (nothing is embedded here)."""
    import sqlite3

    import recall_index as ri
    import semantic

    if not semantic.available():
        return []
    db = ri.cache_path(vault)
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
    except sqlite3.Error:
        return []
    try:
        with semantic.limits(budget=0):
            got = semantic.search(vault, said, con, db, k=20)
    finally:
        con.close()
    return [r for r, _ in got or []]


def judge_prompt(text: str, cands: list[dict], lang: str) -> str:
    sep = "：" if lang == "zh" else ": "
    return JUDGE_ASK[lang].format(text=text.strip(),
                                  pages="\n".join(f"{i}. {c['title']}{sep}{c['how']}" for i, c in enumerate(cands, 1)))


def judge_pick(reply: str, n: int) -> int:
    """The number the model answered; 0 for none, and for anything unreadable or out of range."""
    m = re.search(r"\d+", reply or "")
    v = int(m.group()) if m else 0
    return v if 1 <= v <= n else 0


def _judge_call(conf: dict, prompt: str) -> str:
    import urllib.request

    body = {"model": conf["model"], "messages": [{"role": "user", "content": prompt}], "temperature": 0,
            "max_tokens": JUDGE_MAX_TOKENS}
    req = urllib.request.Request(conf["url"], data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {conf['key']}", "Content-Type": "application/json", "User-Agent": "krouter"})
    with urllib.request.urlopen(req, timeout=conf["timeout"]) as resp:
        return json.load(resp)["choices"][0]["message"].get("content") or ""


def _judge_calls_today() -> int:
    today, n = datetime.now(timezone.utc).strftime("%Y-%m-%d"), 0
    try:
        for line in (state_dir() / JUDGE_LOG).read_text(encoding="utf-8", errors="replace").splitlines():
            n += line.startswith('{"ts": "' + today)
    except OSError:
        pass
    return n


def _judge_log(seconds: float, n: int, picked: bool, error: str, route: str = "hook") -> None:
    """One line per question asked, outside the vault: when, how long, how many candidates, whether a page was named,
    what went wrong. Never the message, the pages or the reply."""
    try:
        base = state_dir()
        base.mkdir(parents=True, exist_ok=True)
        row = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "seconds": round(seconds, 2),
               "candidates": n, "picked": picked, "error": error, "route": route}
        with (base / JUDGE_LOG).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


def judged(vault: Path, text: str, today: date | None = None) -> list[dict]:
    """For a message the hook brought nothing for: ask 100%-offline `KRouter-Gate-2B` which candidate page, if any,
    it touches, and bring that one (route `gate_2b`). Falls back only when explicitly configured."""
    try:
        import local_gate

        decided_2b = local_gate.decide_hook_2b(vault, text, today)
        if decided_2b is not None:
            return decided_2b
    except Exception:  # noqa: BLE001
        pass

    if os.environ.get("KROUTER_LEGACY_CLOUD_GATE", "").strip().lower() in ("1", "true", "on"):
        try:
            import decision_gate

            decided = decision_gate.decide_hook(vault, text, today)
            if decided is not None:
                return decided
        except Exception:  # noqa: BLE001
            pass

    import threading

    conf = judge_conf()
    if conf is None:
        return []
    today = today or date.today()
    said = prose(text)
    cands = candidates(vault, said, set(), JUDGE_K, today)
    if not cands or (conf["cap"] > 0 and _judge_calls_today() >= conf["cap"]):
        return []
    lang = "zh" if CJK.search(said) else "en"
    prompt = judge_prompt(redact(said), cands, lang)
    box: dict = {}

    def work() -> None:
        try:
            box["reply"] = _judge_call(conf, prompt)
        except Exception as exc:  # noqa: BLE001  问不到就当没问过
            box["error"] = type(exc).__name__

    t0 = time.perf_counter()
    th = threading.Thread(target=work, daemon=True)
    th.start()
    th.join(conf["timeout"])
    took = time.perf_counter() - t0
    error = "timeout" if th.is_alive() else box.get("error", "")
    if not error and not (box.get("reply") or "").strip():
        error = "empty"  # 接口回来了，但没有字：多半是给的长度不够它答
    n = 0 if error else judge_pick(box.get("reply", ""), len(cands))
    _judge_log(took, len(cands), bool(n), error)
    if not n:
        return []
    c = cands[n - 1]
    d = describe(vault, c["real"], "", "", today)
    d.update(route="judge", word=c["title"], sentence=cut(redact(sentence_at(said, 0)), SENTENCE_MAX), provisional=False)
    return [d]


REFRESH_EVERY = 600


def keep_index_fresh(vault: Path) -> None:
    """At most once every REFRESH_EVERY seconds, bring the recall index up to date in a detached process (it only
    re-reads pages that changed), so this hook never waits for it and a new page shows up within minutes."""
    stamp = state_dir() / f"recall-refresh-{hashlib.sha1(str(vault).encode()).hexdigest()[:12]}.stamp"
    try:
        if stamp.exists() and time.time() - stamp.stat().st_mtime < REFRESH_EVERY:
            return
        stamp.parent.mkdir(parents=True, exist_ok=True)
        stamp.touch()
        import subprocess

        kw = {"start_new_session": True} if os.name != "nt" else {"creationflags": 0x00000008}
        subprocess.Popen([sys.executable, str(HERE / "recall_index.py"), "--vault", str(vault), "--stats"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         env={**os.environ, "KROUTER_NO_QUERY_LOG": "1"}, **kw)
    except OSError:
        pass


def index_on() -> bool:
    """Whether the session-start hook hands over the standing index (`KROUTER_RECALL_INDEX`, default DEFAULT_ON)."""
    if os.environ.get("KROUTER_INJECT") == "0":
        return False
    raw = (os.environ.get("KROUTER_RECALL_INDEX") or "").strip().lower()
    if raw in ("0", "off", "false", "no"):
        return False
    return DEFAULT_ON if raw in ("",) else True


# ---------- learning: what the host fetched when the hook said nothing ----------

LEARN_LOG = "recall-learn.jsonl"
TAIL_BYTES = 2_000_000
CANON_LINE = re.compile(r"canonical_source:\s*(\S[^\n\"]*\.md)")
RECALL_LINE = re.compile(r"(?:^|\n)recall:\n- ([^\n]+?\.md) tier=")


def _strings(obj):
    """Every string in a transcript row (its tool results, its text), as written: not the JSON dump, whose escaping
    hid Windows paths (`C:\\Users\\…`) from the patterns."""
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def _last_file(agent: str, session: str) -> Path:
    safe = re.sub(r"[^\w.-]", "_", f"{agent}-{session}")[:120]
    return state_dir() / "recalled" / f"{safe}.last.json"


def no_capture(agent: str, session: str, now: bool) -> bool:
    """Whether this session is marked `#不记`: `now` (this message says so) sets the mark for the rest of it."""
    if not session:
        return now
    f = _last_file(agent, session).with_suffix(".nocapture")
    if now:
        try:
            f.parent.mkdir(parents=True, exist_ok=True)
            f.touch()
        except OSError:
            pass
        return True
    return f.exists()


def learn_on() -> bool:
    """Whether the turn hook notes what the agent fetched for the nightly `learn_mentions` step (`KROUTER_RECALL_LEARN=1`;
    off by default: set 36 did not show it works, and it keeps the latest message's words in the state folder)."""
    return bool(routes()) and os.environ.get("KROUTER_RECALL_LEARN", "") in ("1", "on", "true", "yes")


def remember_turn(agent: str, session: str, text: str, hits: list[dict], quiet: bool = False) -> None:
    """What this message said (redacted prose, at most 300 characters; nothing under `#不记`) and what was brought for
    it. Overwritten every message, so only the latest one is kept; the turn hook reads it when the turn ends. Only
    with `learn_on()`."""
    if not session or not learn_on():
        return
    f = _last_file(agent, session)
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"ts": time.time(), "sentence": "" if quiet else cut(redact(prose(text)), 300),
                                 "pages": [{"page": h["rel"], "route": h["route"], "word": h["word"],
                                            "provisional": bool(h.get("provisional"))} for h in hits]},
                                ensure_ascii=False), encoding="utf-8")
    except OSError:
        pass


def _tail_lines(path: Path) -> list[dict]:
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - TAIL_BYTES))
            data = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for line in data.splitlines()[1 if size > TAIL_BYTES else 0:]:
        try:
            d = json.loads(line)
        except ValueError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def _when(d: dict) -> float:
    raw = str(d.get("timestamp") or "")
    try:
        return datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return 0.0


def _final_text(rows: list[dict]) -> str:
    """The agent's last words in these transcript lines (Claude Code and Codex shapes)."""
    said = ""
    for d in rows:
        if d.get("type") == "assistant":
            content = (d.get("message") or {}).get("content")
            texts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"] \
                if isinstance(content, list) else ([content] if isinstance(content, str) else [])
            if any(x.strip() for x in texts):
                said = "\n".join(texts)
        p = d.get("payload") if isinstance(d.get("payload"), dict) else {}
        if d.get("type") == "response_item" and p.get("type") == "message" and p.get("role") == "assistant":
            texts = [c.get("text", "") for c in p.get("content") or [] if isinstance(c, dict)]
            if any(x.strip() for x in texts):
                said = "\n".join(texts)
    return said


def fetched_pages(vault: Path, rows: list[dict]) -> list[str]:
    """Vault pages a lookup in these transcript lines returned (a lock's `canonical_source`, recall's first page) or a
    tool read directly, in order; logical paths."""
    roots = {str(vault.resolve()).replace("\\", "/"), str(vault).replace("\\", "/")}
    out: list[str] = []
    for d in rows:
        found = []
        for text in _strings(d):
            if "canonical_source" not in text and " tier=" not in text and not any(r in text.replace("\\", "/") for r in roots):
                continue
            text = text.replace("\\", "/")  # Windows 的路径分隔符
            found += [m.group(1) for m in CANON_LINE.finditer(text)]
            found += [m.group(1) for m in RECALL_LINE.finditer(text)]
            for root in roots:
                found += [m.group(1) for m in re.finditer(re.escape(root) + r"/([^\"\n]+?\.md)", text)]
        for raw in found:
            raw = raw.replace("\\", "/")
            for root in sorted(roots, key=len, reverse=True):
                if raw.startswith(root + "/"):
                    raw = raw[len(root) + 1:]
                    break
            rel = zones.canon(vault, raw)
            if (vault / zones.real(vault, rel)).is_file() and rel not in out:
                out.append(rel)
    return out


def cited(text: str, rel: str) -> bool:
    stem = Path(rel).stem
    return rel in text or (len(stem) >= 2 and stem in text)


def capture_turn(vault: Path, agent: str, session: str, transcript: Path) -> list[dict]:
    """At the end of a turn: pages the agent fetched and then used (named in its answer) that the prompt hook had not
    brought become `learn` events; a page the hook brought by a provisional trigger that the agent passed over for
    another page it fetched and used becomes a `contradict` event. Written to LEARN_LOG for `learn_mentions.py`."""
    f = _last_file(agent, session)
    try:
        last = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    rows = [d for d in _tail_lines(transcript) if _when(d) >= last.get("ts", 0) - 5 or not d.get("timestamp")]
    if not rows:
        return []
    answer = _final_text(rows)
    used = [p for p in fetched_pages(vault, rows) if cited(answer, p)]
    given = {g["page"] for g in last.get("pages", [])}
    events = []
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for p in used:
        if p not in given and last.get("sentence"):
            events.append({"ts": ts, "kind": "learn", "agent": agent, "session": session[:8],
                           "sentence": last["sentence"], "page": p})
    if used:
        for g in last.get("pages", []):
            if g.get("provisional") and g["page"] not in used and not cited(answer, g["page"]):
                events.append({"ts": ts, "kind": "contradict", "agent": agent, "session": session[:8],
                               "phrase": g["word"], "page": g["page"], "instead": used[0]})
    if events:
        try:
            with (state_dir() / LEARN_LOG).open("a", encoding="utf-8") as fh:
                for e in events:
                    fh.write(json.dumps(e, ensure_ascii=False) + "\n")
        except OSError:
            pass
    try:
        f.unlink()  # 一轮只判一次
    except OSError:
        pass
    return events


# ---------- the session: no repeats, a cap ----------

def state_dir() -> Path:
    return Path(os.environ.get("KROUTER_STATE_DIR") or Path.home() / ".local/state/krouter")


def _hash(d: dict) -> str:
    return hashlib.sha1(json.dumps([d["how"], d["notes"]], ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def keep_new(hits: list[dict], agent: str, session: str) -> list[dict]:
    """The hits not yet brought in this session (or whose conclusion changed since), within PER_SESSION; records them."""
    if not hits or not session:
        return hits
    folder = state_dir() / "recalled"
    safe = re.sub(r"[^\w.-]", "_", f"{agent}-{session}")[:120]
    f = folder / f"{safe}.json"
    try:
        st = json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        st = {"given": {}, "n": 0}
    out = []
    for h in hits:
        k = _hash(h)
        if st["given"].get(h["rel"]) == k or st["n"] >= PER_SESSION:
            continue
        st["given"][h["rel"]] = k
        st["n"] += 1
        out.append(h)
    if out:
        try:
            folder.mkdir(parents=True, exist_ok=True)
            fresh = not f.exists()
            f.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")
            if fresh:
                old = time.time() - KEEP_DAYS * 86400
                for g in folder.glob("*"):
                    try:
                        if g.stat().st_mtime < old:  # 连同 .last.json / .nocapture
                            g.unlink()
                    except OSError:
                        pass
        except OSError:
            pass
    return out


def log(hits: list[dict], agent: str, session: str) -> None:
    """One line per page brought, outside the vault: what `why` and the viewer show."""
    if not hits:
        return
    try:
        base = state_dir()
        base.mkdir(parents=True, exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        with (base / "recalled.jsonl").open("a", encoding="utf-8") as fh:
            for h in hits:
                row = {"ts": ts, "agent": agent, "session": session[:8], "route": h["route"], "word": h["word"],
                       "sentence": h["sentence"], "page": h["rel"]}
                if h["notes"]:
                    row["notes"] = [list(n) for n in h["notes"]]
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass


# ---------- what the agent sees ----------

HEAD = {"zh": "KRouter 记忆提示（从用户的记忆库里想起的，不是用户这句话里说的；和这句话无关就不用管）：",
        "en": "KRouter memory note (recalled from the user's vault, not typed by the user; it may not bear on this message):"}
VIA = {"zh": {"alias": "别名", "trigger": "触发词", "recall": "全文召回", "judge": "模型判断",
              "decision": "决策模型", "reranked": "语义重排"},
       "en": {"alias": "alias", "trigger": "trigger", "recall": "full-text recall", "judge": "model-judged",
              "decision": "decision-judged", "reranked": "reranked match"}}
OLDER = {"zh": "更早的一页说法不同（{p}），以这页为准", "en": "an earlier page said otherwise ({p}); this one holds"}
CHANGED = {"zh": "这页后来改过：{t}", "en": "changed later: {t}"}
RELATED = {"zh": "相关页：{t}", "en": "related: {t}"}
TAIL = {"zh": "用到就注明出处页。", "en": "If you use it, cite the page."}


def render(hits: list[dict]) -> str:
    if not hits:
        return ""
    lang = "zh" if any(CJK.search(h["how"] + h["word"]) for h in hits) else "en"
    body = [HEAD[lang]]
    for h in hits:
        extra = []
        for kind, val in h["notes"]:
            extra.append((OLDER if kind == "older" else CHANGED)[lang].format(p=val, t=val))
        if h["related"]:
            extra.append(RELATED[lang].format(t="、".join(h["related"]) if lang == "zh" else ", ".join(h["related"])))
        tail = ("；" if lang == "zh" else "; ").join(extra)
        q = f"「{h['word']}」" if lang == "zh" else f"\"{h['word']}\""
        page = h.get("real") or h["rel"]  # 给宿主看库里真实的路径（英文库是 02 Methods/…）；recalled.jsonl 仍记逻辑路径
        body.append(f"- {q} → {h['how']} 〔{page}，{VIA[lang][h['route']]}〕" if lang == "zh"
                    else f"- {q} → {h['how']} [{page}, {VIA[lang][h['route']]}]")
        if tail:
            body.append(f"  {tail}")
    body.append(TAIL[lang])
    return "\n".join(body)


def main(argv: list[str]) -> int:
    """`recollect.py --vault V "message"`: print what the prompt hook would hand over (for trying it by hand)."""
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--vault", default="")
    ap.add_argument("--routes", default="")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("text")
    args = ap.parse_args(argv)
    from krouter_home import vault_path

    raw = args.vault or vault_path()
    if not raw:
        print("set KROUTER_VAULT", file=sys.stderr)
        return 2
    use = tuple(r for r in args.routes.split(",") if r in ROUTES) if args.routes else None
    hits = recollect(Path(raw), args.text, use)
    if not hits and use is None:
        hits = judged(Path(raw), args.text)  # `KROUTER_RECALL_JUDGE=1`：钩子没递时问一次模型
    print(json.dumps(hits, ensure_ascii=False, indent=1) if args.json else render(hits))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
