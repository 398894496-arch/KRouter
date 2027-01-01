#!/usr/bin/env python3
"""L1 recall: a rebuildable SQLite FTS5 cache over the vault's Markdown.

The lock (canonical_lookup) stays the only thing that may claim a page. Recall only ranks.
Text is pre-split into CJK bigrams and latin words, so FTS5's own bm25() does the scoring.
The cache lives outside the vault, follows file mtimes, and can be deleted at any time.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zones  # noqa: E402
import krouter_redact  # noqa: E402
import associate  # noqa: E402
import kb  # noqa: E402
import evidence  # noqa: E402
import rerank  # noqa: E402
import semantic  # noqa: E402

redact = krouter_redact.redact
is_secret_page = krouter_redact.is_secret_page  # 其他夜间脚本经 ri.is_secret_page 用它

SCHEMA_VERSION = "recall-v19"  # v19：来历分数要正面证据（来源要有网址；没有正面证据又不成段叙述的页不算资料）； v18：段落证据带每页的标题和触发词； v17：段落表、每页的日期和说话人（段落级证据，evidence.py），每页的来历（kb.py 自动识别）； v15：边表（链接、取代、同会话、同一天、共同的词、一起被引用），给联想通路用； v14：多存每页 frontmatter 的文字（字面检索预筛用）；v13：机密页不存 how、脱敏规则扩大
STRONG_W = 0.5  # 软权重 ≥ 此值才算"有效匹配词"
MIN_STRONG_MATCH = 2
SCORE_MIN = 8.5  # bm25×分层权重的绝对下限
SINGLE_TERM_SCORE = 25.0  # 只有一个有效词时，分数要高到这个程度才回答
# 双字"像词"的下限：df(xy)/min(df(x),df(y))；跨词边界的拼接双字通常 < 0.1
WORDNESS_MIN = 0.12
STATUS_LINE_RE = re.compile(r"^(active|provisional|candidate|superseded|retired|rejected|status|状态)\b", re.I)
SKIP_PARTS = {"Clippings", ".trash", ".obsidian", "迁移备份", "node_modules", ".git"}
RULE_PREFIXES = (
    "02 经验与方法/",
    "90 系统文件/Agent记忆/",
    "90 系统文件/自动化/",
)
RULE_FILES = {"AGENTS.md", "Agent第二大脑.md", "01 项目/项目.md"}
DEAD_STATUS = {"superseded", "retired", "rejected", "deprecated", "archived"}
HOW_MAX = 80
# 经验卡（experience.py）：别的任务里的经验，只作为「建议」另行输出，不进事实召回
EXPERIENCE_DIR = "02 经验与方法/经验卡"
# 技能（skills.py）：经验长成的做法，同样只在会话开始的摘要里列名字，宿主要用时取全文，不进事实召回
SKILLS_DIR = "02 经验与方法/技能"


def skills_rel(vault) -> str:
    """This vault's skills folder: an English vault whose zones file predates the `Skills` row still gets `Skills`."""
    rel = zones.real(vault, SKILLS_DIR)
    if rel.endswith("/技能") and zones.lang(vault) == "en":
        rel = rel[: -len("技能")] + "Skills"
    return rel
# 问句里的功能性双字，几乎每页都有，不参与召回
QUERY_STOP = {
    "什么", "怎么", "怎样", "能不", "不能", "是不", "不是", "哪个", "哪些", "哪里", "应该",
    "可以", "现在", "到底", "一下", "我的", "我们", "你的", "为什", "么要", "有没", "没有",
    "是什", "么样", "要不", "不要", "还是", "这个", "那个", "如何", "多少", "吗我",
    "关于", "帮我", "请问", "一首", "一个",
}
# 英文问句里的功能词：小库里多半一次都没出现，但它们不是「问的东西」。不当库外词数，只影响拒答
EN_FUNCTION = set("""
a an the and or but if then so of to in on at by for from with about into over under as is are was were be been
being am do does did done doing have has had having can could should would will shall may might must need needs
what which who whom whose when where why how many much long often far old there here this that these those it its
i me my we us our you your he him his she her they them their one ones any some all each every no not more most
less other else than too very just also only ever still again use used using get got make made way ways thing things
please tell know want like
""".split())
# 含这些虚字的双字（`天的`、`帮我`）出现得极频繁，"像词"指标会误判；只影响拒答，不影响排序
FUNCTION_CHARS = set("的了我你他她吗呢吧啊么什")
CJK_RE = re.compile(r"[㐀-鿿豈-﫿]+")
LATIN_RE = re.compile(r"[a-z0-9]+")  # 与 FTS5 unicode61 的切分一致


def cache_path(vault: Path) -> Path:
    base = Path(os.environ.get("KROUTER_CACHE_DIR") or Path.home() / ".cache" / "krouter")
    digest = hashlib.sha1(str(vault.resolve()).encode("utf-8")).hexdigest()[:12]
    return base / f"recall-{digest}.sqlite"


def tokens(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text or "").lower()
    out: list[str] = []
    for run in CJK_RE.findall(text):
        if len(run) == 1:
            out.append(run)
        else:
            out.extend(run[i : i + 2] for i in range(len(run) - 1))
    out.extend(w for w in LATIN_RE.findall(text) if len(w) >= 2)
    return out


def split_frontmatter(text: str) -> tuple[dict[str, str], str]:
    # Windows 编辑器常存 CRLF：不规范化的话 frontmatter 整个读不出来，`status: superseded` 也就失效
    text = (text or "").replace("\r\n", "\n")
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end < 0:
        return {}, text
    meta: dict[str, str] = {}
    for line in text[4:end].splitlines():
        if ":" in line and not line.startswith((" ", "-", "\t")):
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip().strip('"').strip("'")
    return meta, text[end + 4 :].lstrip("-\n")


def unigrams(text: str) -> list[str]:
    text = unicodedata.normalize("NFKC", text or "").lower()
    return sorted({c for run in CJK_RE.findall(text) for c in run})


def _clean(line: str) -> str:
    line = re.sub(r"^(>\s*(\[![^\]]+\]\s*)?|[-*+]\s+|\d+\.\s+)", "", line.strip())
    return re.sub(r"[*`_]|\[\[([^|\]]*\|)?|\]\]", "", line).strip()


def first_rule_line(body: str) -> str:
    plain = ""
    for raw in body.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "|", "```", "<", "![", "%%")):
            continue
        cleaned = _clean(line)
        if len(cleaned) < 8 or STATUS_LINE_RE.match(cleaned):
            continue
        if "**" in line:
            # 准纠错/方法页的第一条加粗规则就是结论
            text = cleaned
            return text[: HOW_MAX - 1] + "…" if len(text) > HOW_MAX else text
        if not plain:
            plain = cleaned
    return plain[: HOW_MAX - 1] + "…" if len(plain) > HOW_MAX else plain


TRIGGER_GLOB = "下意识触发词*.psv"
CARD_GLOB = "下意识问答*.jsonl"  # answer_cards.py  # 人工/生成的触发词 + 夜间自学习的触发词


def alias_map(vault: Path | None = None) -> tuple[dict[str, list[str]], str]:
    """页面的召回触发词：人工锁别名（canonical_sources.psv）+ 90 系统文件/ 下的旁路 `下意识触发词.psv`（rel|词;词）。

    只用于召回排序，不参与锁定；锁定仍只认人工别名表。
    """
    from canonical_lookup import map_for

    sources = [map_for(vault)]
    system = zones.path(vault, "90 系统文件") if vault is not None else None
    if system is not None and system.is_dir():
        sources += sorted(system.rglob(TRIGGER_GLOB))
        sources += sorted(system.rglob(CARD_GLOB))
    out: dict[str, list[str]] = {}
    digest = hashlib.sha1()
    for path in sources:
        if not path.is_file():
            continue
        data = path.read_bytes()
        digest.update(data)
        for line in data.decode("utf-8", errors="replace").splitlines():
            if not line or line.startswith("#"):
                continue
            if line.startswith("{"):  # answer cards are read by card_triggers(), filtered by page hash
                continue
            parts = line.split("|")
            if len(parts) == 4:  # canonical map: id|aliases|source|anchor
                rel, words = parts[2], parts[1]
            elif len(parts) == 2:  # trigger sidecar: rel|words
                rel, words = parts
            else:
                continue
            out.setdefault(rel.strip(), []).extend(a.strip() for a in words.split(";") if a.strip())
    return out, digest.hexdigest()


TOPIC_PREFIX = "02 经验与方法/主题档案/"


def body_hash(raw_bytes: bytes) -> str:
    """问答卡绑定的哈希：只算正文。frontmatter 由机器和 agent 频繁改写（`nightly_at`、`status`、`verified_at`），
    改了它卡片说的事并没有变，不该让卡作废。"""
    _meta, body = split_frontmatter(raw_bytes.decode("utf-8", errors="replace"))
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:16]


def card_hashes(raw_bytes: bytes) -> frozenset[str]:
    """一张卡还算数的哈希：正文哈希（0.11.1 起写入的卡），或整页哈希（更早写入的卡，不必全部重写）。"""
    return frozenset({body_hash(raw_bytes), hashlib.sha1(raw_bytes).hexdigest()[:16]})


def card_triggers(vault: Path | None) -> dict[str, list[dict]]:
    """{rel: [card]} from 下意识问答*.jsonl; refresh() keeps only cards that match and are grounded in the page."""
    if vault is None or not zones.path(vault, "90 系统文件").is_dir():
        return {}
    return load_cards(vault)


GENERIC_RULE_PREFIXES = (
    "rules/",
    "decisions/",
    "preferences/",
    "policies/",
    "standards/",
    "规则/",
    "规范/",
    "决策/",
    "偏好/",
)
RULE_FRONTMATTER_TYPES = frozenset({"rule", "decision", "preference", "policy", "standard", "constraint"})


def tier_of(rel: str, status: str, page_type: str = "") -> str:
    if status in DEAD_STATUS or status == "generated":
        return "dead"
    if rel.startswith(TOPIC_PREFIX):
        return "topic"
    low = rel.lower()
    if (
        rel in RULE_FILES
        or rel.startswith(RULE_PREFIXES)
        or low.startswith(GENERIC_RULE_PREFIXES)
        or ("协作/" in rel and rel.startswith("90 系统文件/"))
        or (page_type or "").strip().lower() in RULE_FRONTMATTER_TYPES
    ):
        return "rule"
    if rel.startswith("05 时间日志/"):
        return "log"
    if rel.startswith("01 项目/") or rel.startswith("04 已完成与复盘/"):
        return "project"
    return "other"


def walk_md(vault: Path):
    """(absolute path, vault-relative posix path) as plain strings: no per-file pathlib work."""
    base = str(vault).rstrip("/")
    cut = len(base) + 1
    for root, dirs, files in os.walk(base, followlinks=True):
        dirs[:] = [d for d in dirs if d not in SKIP_PARTS and not d.startswith(".")]
        # 库内相对路径一律用 `/`：Windows 上 os.walk 给的是 `\`，分级、区名映射、卡片、别名表都按 `/` 比对
        reldir = root[cut:].replace(os.sep, "/")
        for name in files:
            if name.endswith(".md"):
                yield f"{root}/{name}", (f"{reldir}/{name}" if reldir else name)


def iter_markdown(vault: Path):
    for full, rel in walk_md(vault):
        yield Path(full), rel


def connect(db: Path) -> sqlite3.Connection:
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db, timeout=60)  # 另一个进程在重建索引时等它（五万页全量约 25 秒）
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("CREATE TABLE IF NOT EXISTS meta(k TEXT PRIMARY KEY, v TEXT)")
    row = con.execute("SELECT v FROM meta WHERE k='schema'").fetchone()
    if not row or row[0] != SCHEMA_VERSION:
        con.executescript(
            """
            DROP TABLE IF EXISTS vcol; DROP TABLE IF EXISTS vinst; DROP TABLE IF EXISTS vrow; DROP TABLE IF EXISTS docs; DROP TABLE IF EXISTS files; DROP TABLE IF EXISTS fm;
            CREATE VIRTUAL TABLE docs USING fts5(
                rel UNINDEXED, title, triggers, body, uni, tier UNINDEXED, status UNINDEXED, how UNINDEXED, name UNINDEXED,
                tokenize='unicode61');
            CREATE VIRTUAL TABLE vrow USING fts5vocab(docs, 'row');
            CREATE VIRTUAL TABLE vinst USING fts5vocab(docs, 'instance');
            CREATE VIRTUAL TABLE vcol USING fts5vocab(docs, 'col');
            CREATE TABLE files(rel TEXT PRIMARY KEY, mtime_ns INTEGER, size INTEGER, rid INTEGER);
            -- 每页 frontmatter 的原文（已脱敏、小写），只给字面检索预筛用：frontmatter 不进全文索引
            CREATE TABLE fm(rel TEXT PRIMARY KEY, text TEXT);
            """
            + associate.DROP + associate.SCHEMA + evidence.DROP + evidence.SCHEMA + kb.ORIGIN_DROP + kb.ORIGIN_SCHEMA
        )
        con.execute("INSERT OR REPLACE INTO meta VALUES('schema', ?)", (SCHEMA_VERSION,))
        con.commit()
        con.execute("VACUUM")  # 旧表的页还留在文件里（旧版本存的是未脱敏的原文），一并清掉
    return con


def _only_rels(vault: Path, paths) -> list[str]:
    """Vault-relative posix paths of the Markdown files among `paths` (absolute) that a full walk would index."""
    base = os.path.abspath(str(vault))
    key = os.path.normcase(base) + os.sep
    out = []
    for full in paths:
        full = os.path.abspath(str(full))
        if not os.path.normcase(full).startswith(key) or not full.endswith(".md"):
            continue
        rel = full[len(base) + 1:].replace(os.sep, "/")
        if any(part in SKIP_PARTS or part.startswith(".") for part in rel.split("/")[:-1]):
            continue
        out.append(rel)
    return out


def refresh(vault: Path, con: sqlite3.Connection, only=None) -> dict[str, int]:
    """Bring the index up to the vault's files. `only` (absolute paths a writer just changed): re-check just those,
    with no walk over the vault; the next full refresh still catches anything else (a git pull)."""
    secret_how = "(secret page: path only, never quoted)" if zones.lang(vault) == "en" else "（机密页：只给路径，不引用原文）"
    seen: dict[str, tuple[int, int, Path]] = {}
    rels = None if only is None else _only_rels(vault, only)
    base = str(vault).rstrip("/")
    for full, rel in (walk_md(vault) if rels is None else ((f"{base}/{r}", r) for r in rels)):
        try:
            st = os.stat(full)
        except OSError:
            continue
        seen[rel] = (st.st_mtime_ns, st.st_size, full)

    def indexed() -> tuple[dict, str]:
        if rels is None:
            rows = {rel: (m, s, rid) for rel, m, s, rid in con.execute("SELECT rel, mtime_ns, size, rid FROM files")}
        else:
            marks = ",".join("?" * len(rels))
            rows = {rel: (m, s, rid) for rel, m, s, rid in
                    con.execute(f"SELECT rel, mtime_ns, size, rid FROM files WHERE rel IN ({marks})", rels)} if rels else {}
        return rows, (con.execute("SELECT v FROM meta WHERE k='map_sha'").fetchone() or [""])[0]

    known, old_sha = indexed()
    aliases, map_sha = alias_map(vault)
    if rels is not None and map_sha != old_sha:
        return refresh(vault, con)  # 别名变了要全部重建：交给整库的那条路
    if rels is not None and known.keys() == seen.keys() and all(known[r][:2] == seen[r][:2] for r in seen):
        return {"added": 0, "changed": 0, "removed": 0, "docs": -1}
    if rels is None and map_sha == old_sha and known.keys() == seen.keys() and all(known[r][:2] == seen[r][:2] for r in seen):
        if associate.cocite_changed(con, vault):  # 只有"一起被引用"的记录变了：只重读它
            con.execute("BEGIN IMMEDIATE")
            associate.load_cocite(con, vault)
            con.commit()
        return {"added": 0, "changed": 0, "removed": 0, "docs": len(seen)}  # 没变：不加锁、不写
    # 有变化：先拿写锁再重读一遍。几个进程（服务的常驻查询进程、同时跑的几次查询）同时发现同一批改动时，
    # 后拿到锁的看到的是前一个已经写好的索引，不会把同一页再索引一遍、留下两条
    con.execute("BEGIN IMMEDIATE")
    known, old_sha = indexed()
    cards = card_triggers(vault)
    if map_sha != old_sha:
        # 别名或触发词变了：全部重建（一次约 1–2 秒），避免被删掉的触发词残留
        known = {rel: (-1, s, rid) for rel, (_m, s, rid) in known.items()}
        con.execute("INSERT OR REPLACE INTO meta VALUES('map_sha', ?)", (map_sha,))
    changed = added = removed = 0
    vault_lang = zones.lang(vault)
    for rel, (_m, _s, rid) in known.items():
        if rel not in seen:
            con.execute("DELETE FROM docs WHERE rowid=?", (rid,))
            con.execute("DELETE FROM files WHERE rel=?", (rel,))
            con.execute("DELETE FROM fm WHERE rel=?", (rel,))
            associate.forget(con, rel, rid)
            evidence.forget(con, rid)
            con.execute("DELETE FROM origin WHERE rel=?", (rel,))
            removed += 1
    for rel, (mtime, size, path) in seen.items():
        old = known.get(rel)
        if old and old[0] == mtime and old[1] == size:
            continue
        path = Path(path)
        try:
            raw_bytes = path.read_bytes()
        except OSError:
            continue
        # 索引、how、问答卡核对用的都是脱敏后的文字：密钥值不进缓存，也不会从这里被打印或外发
        text = redact(raw_bytes.decode("utf-8", errors="replace"))
        meta, body = split_frontmatter(text)
        page_hash = card_hashes(raw_bytes)
        title = meta.get("title") or path.stem
        status = (meta.get("status") or "").lower()
        # 卡片问题只在卡片还对得上这一页当前内容、且核对得过时才算触发词：页面一改旧卡不再影响排序，
        # 答案对不上原文或问题跟这页无关的卡也不能把这页顶上来
        mine = [c for c in cards.get(rel, []) if c.get("sha") in page_hash]
        terms = set(tokens(text)) if mine else set()
        live_cards = [c["q"] for c in mine if grounded(c, text, terms)]
        trig = " ".join([meta.get("triggers") or meta.get("aliases") or ""] + aliases.get(rel, []) + live_cards)
        secret = is_secret_page(zones.canon(vault, rel), meta)
        how = secret_how if secret else (meta.get("how") or first_rule_line(body))
        dirs = " ".join(rel.split("/")[:-1])
        if old:
            con.execute("DELETE FROM docs WHERE rowid=?", (old[2],))
            associate.forget(con, rel, old[2])
            evidence.forget(con, old[2])
            changed += 1
        else:
            added += 1
        cur = con.execute(
            "INSERT INTO docs(rel, title, triggers, body, uni, tier, status, how, name) VALUES(?,?,?,?,?,?,?,?,?)",
            (
                rel,
                " ".join(tokens(title + " " + path.stem + " " + meta.get("topic_terms", ""))),
                " ".join(tokens(trig)),
                " ".join(tokens(dirs + "\n" + body)),
                " ".join(unigrams(title + " " + trig + " " + body)),
                tier_of(zones.canon(vault, rel), status, str(meta.get("type") or "")),
                status,
                how,
                compact(title + "|" + path.stem + "|" + meta.get("topic_terms", "")),
            ),
        )
        con.execute("INSERT OR REPLACE INTO files VALUES(?,?,?,?)", (rel, mtime, size, cur.lastrowid))
        associate.index_page(con, sys.modules[__name__], rel, cur.lastrowid, text.replace("\r\n", "\n"), meta, body)
        evidence.index_page(con, tokens, cur.lastrowid, rel, text.replace("\r\n", "\n"), meta, body,
                            title + " " + path.stem + " " + meta.get("topic_terms", "") + " " + trig)
        kb.index_origin(con, rel, zones.canon(vault, rel), text.replace("\r\n", "\n"), vault_lang, False)
        head = text.replace("\r\n", "\n")
        end = head.find("\n---", 4) if head.startswith("---\n") else -1
        con.execute("INSERT OR REPLACE INTO fm VALUES(?,?)", (rel, head[:end + 4].lower() if end >= 0 else ""))
    if changed or added or removed:
        con.execute("INSERT OR REPLACE INTO meta VALUES('built_at', ?)", (time.strftime("%Y-%m-%dT%H:%M:%S"),))
    if rels is None:
        associate.load_cocite(con, vault)
    con.commit()
    return {"added": added, "changed": changed, "removed": removed, "docs": len(seen) if rels is None else -1}


TIER_BOOST = {"rule": 1.6, "topic": 1.4, "project": 1.0, "other": 0.9, "log": 0.8, "dead": 0.25}
# 主题档案只在问题点到这个主题时才相关；没点名就大幅降权，免得大页靠泛词抢第一
TOPIC_UNNAMED = 0.35
TOPIC_NAMED = 1.25
TITLE_HIT = 2.0
CARD_MIN = 0.5  # 问答卡至少覆盖问题一半的实词分量才输出
ANSWER_SUPPORT_MIN = 0.3  # 答案用词至少这么多在原页出现
ALIEN_MIN = 2  # 库里从没出现过的汉字达到这么多、且只对上一个实词：判为库外
# 整句问题只对上一个实词也作答时（分数够、又没有库外证据），首条页可能是对的，也可能只是借了一个词。
# 开发集上这种情况对错各半，分数分不开，所以不改答不答，只把话说清楚
PARTIAL_NOTE = ("recall_note: only one word of the question matched these pages; they may be about something else. "
                "Say what they say and that the vault may not cover the question; do not give it as the answer.")


UNSEEN_MAX = 6
# 口语里的虚词：不是「问的东西」，不拿来说「这一页没提到」
UNSEEN_SKIP = set("going wanted wants think thinking today tomorrow yesterday now maybe really actually".split())
UNSEEN_NOTE = {
    "en": ("recall_note: the top page does not mention {words}. Unless that page states the answer outright, "
           "treat the question as not covered by the memory."),
    "zh": "recall_note: 排在第一的这一页没有提到{words}。除非页面明确写了答案，否则按库里没有处理。",
}


def unseen_words(vault: Path, res: dict, query: str) -> list[str]:
    """Content words of the question that the top page never uses, when the confidence is not `high`. Only a hint
    for the receipt: it changes no ranking, no confidence and no refusal. Latin words of 3+ letters (not function
    words) count as seen when the page has the word, its plural / singular, or a word that starts the same way
    (`move` ~ `moved`); Chinese words are the two-character words the lookup itself kept (`query_tokens`)."""
    if res.get("confidence") in (None, "none", "high") or not res.get("hits"):
        return []
    try:
        body = (vault / res["hits"][0]["rel"]).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    page = set(tokens(body))
    page_latin = [w for w in page if not is_cjk_bigram(w)]
    kept = set(res.get("query_tokens") or [])
    out: list[str] = []
    for t in tokens(query):
        if t in out:
            continue
        if is_cjk_bigram(t):
            if t in kept and t not in page:
                out.append(t)
            continue
        if len(t) < 3 or t in EN_FUNCTION or t in UNSEEN_SKIP or t.isdigit():
            continue
        stem = t[: max(4, len(t) - 2)]
        if t in page or any(f in page for f in latin_forms(t)) or any(w.startswith(stem) for w in page_latin):
            continue
        out.append(t)
    return out[:UNSEEN_MAX]


def _note_lang(vault: Path, query: str) -> str:
    """The vault's own language when its zones file says (`@lang|en` / `@lang|zh`); otherwise the question's: Chinese
    characters in it mean `zh`, else `en`."""
    try:
        declared = "@lang|" in zones._file(vault).read_text(encoding="utf-8", errors="replace")
    except OSError:
        declared = False
    if declared:
        return zones.lang(vault)
    return "zh" if CJK_RE.search(query or "") else "en"


def unseen_note(vault: Path, res: dict, query: str) -> str:
    """The receipt line for `unseen_words`, in the vault's language; empty when there is nothing to say."""
    words = unseen_words(vault, res, query)
    if not words:
        return ""
    lang = _note_lang(vault, query)
    joined = "".join(f"「{w}」" for w in words) if lang == "zh" else ", ".join(f"`{w}`" for w in words)
    return UNSEEN_NOTE[lang].format(words=joined)


_REFRESHED: dict[str, float] = {}


def refresh_due(vault: Path) -> bool:
    """Whether this lookup should re-check the vault's files first. Always, unless `KROUTER_REFRESH_EVERY` (seconds)
    is set, as a long-running server's workers set it: then at most once in that window per process, so a lookup on a
    50,000-page vault does not stat every file each time. A page changed inside the window shows up when it ends."""
    try:
        every = float(os.environ.get("KROUTER_REFRESH_EVERY") or 0)
    except ValueError:
        every = 0.0
    if every <= 0:
        return True
    import time

    last = _REFRESHED.get(str(vault))
    return last is None or time.monotonic() - last >= every


def mark_refreshed(vault: Path) -> None:
    import time

    _REFRESHED[str(vault)] = time.monotonic()


def forget_refresh() -> None:
    """The next lookup re-checks every vault (a write just happened)."""
    _REFRESHED.clear()


_TOUCHED: set[str] = set()


def note_touched(paths) -> None:
    """A writer changed exactly these files (absolute paths): the next lookup re-reads them, without walking the vault."""
    _TOUCHED.update(str(p) for p in paths)


PAGES = 5         # 一次查询交给 agent 的页数：前 3 页是直接命中，后 2 页留给联想（没有就给后面的直接命中）
DIRECT_FIRST = 3
AGG_PAGES = 8     # 加总题、列举题（evidence.aggregate）交这么多页（第 39 套开发部分定）
# 第 61 套：语义召回和重排之后，字面排序的前 LEX_ANCHOR 页仍留在前 DIRECT_FIRST 位（0 = 不锚定）；
# 字面门拒答、而重排给前 DIRECT_FIRST 页里最好一段的分数不低于 RESCUE_RR 时，改为低置信作答（None = 不救回）。
# 开发半选出 K = 1、救回不开（每个起作用的阈值都超出拒答预算）；LoCoMo 留出验收证据交付 +69/1540，拒答不变
LEX_ANCHOR = 1
RESCUE_RR: float | None = None


def recall(vault: Path, query: str, scope: str = "", limit: int = PAGES, refresh_first: bool = True,
           gate: bool = True, assoc: bool = True, conflict: bool | None = None) -> dict:
    """Ranked pages for `query`, at most `limit` of them. `hits` are the direct hits (the question's own words); the
    first `DIRECT_FIRST` places are always theirs. The places after those go to associated pages (`assoc`, each with
    the edges it came along), and to further direct hits when there are not enough; with fewer direct hits than
    `DIRECT_FIRST`, associated pages may fill those places too. A refusal stays a refusal. `assoc=False` gives the
    direct ranking alone (the nightly tools use it). `conflict` (on unless `KROUTER_CONFLICT=0`): when two of the top
    pages say the same thing at different dates and the newer one says it was changed, the newer one goes first."""
    con = connect(cache_path(vault))
    try:
        return _recall(con, vault, query, scope, limit, refresh_first, gate, assoc,
                       associate.conflict_enabled() if conflict is None else conflict)
    finally:
        con.close()  # 常驻的查询进程里不关就攒着：连接挂在引用环上，要等垃圾回收才放，每个约 2.7 MB


def _recall(con: sqlite3.Connection, vault: Path, query: str, scope: str, limit: int, refresh_first: bool,
            gate: bool, assoc: bool = False, conflict: bool = True) -> dict:
    stats = {}
    if refresh_first and refresh_due(vault):
        stats = refresh(vault, con)
        mark_refreshed(vault)
        _TOUCHED.clear()
    elif refresh_first and _TOUCHED:
        only = sorted(_TOUCHED)
        _TOUCHED.clear()
        stats = refresh(vault, con, only=only)
    raw: list[str] = []
    for t in tokens(query):
        if len(t) == 1 and CJK_RE.fullmatch(t):
            continue  # 单个汉字（`的`）不是词
        if t not in QUERY_STOP and t not in raw:
            raw.append(t)
    # 英文功能词（what / is / the / do）不参与排序和拒答判断：小库里它们只会把「Error messages」这种
    # 恰好写了 what 和 do 的页顶上来。全是功能词的问句照旧用原词
    raw = [t for t in raw if t not in EN_FUNCTION] or raw
    if not raw:
        return {"hits": [], "stats": stats, "query_tokens": [], "confidence": "none", "margin": 0.0}
    df = term_df(con, raw + [c for t in raw if is_cjk_bigram(t) for c in t]
                 + [f for t in raw if not is_cjk_bigram(t) for f in latin_forms(t)])
    present = [t for t in raw if df.get(t, 0) > 0]
    bigrams = [t for t in present if is_cjk_bigram(t)]
    named = phrase_terms(con, bigrams)
    titled = phrase_terms(con, bigrams, ("title",))
    qtok = [t for t in present if not is_cjk_bigram(t) or t in named or wordness(t, df) >= WORDNESS_MIN] or present
    if qtok:
        match = "{title triggers body} : (" + " OR ".join('"' + t.replace('"', "") + '"' for t in qtok) + ")"
        rows = con.execute(
            "SELECT rowid, rel, tier, status, how, title, name, bm25(docs, 0, 4.0, 4.0, 1.0, 0, 0, 0, 0, 0) AS s "
            "FROM docs WHERE docs MATCH ? ORDER BY s LIMIT 80",
            (match,),
        ).fetchall()
    else:
        rows = []
    # 全库语义召回（semantic.py，照 Hindsight 的语义一路）：换了说法、一个词都不沾的页也能进候选。
    # 即使字面无命中（qtok 为空），只要本地语义可用也照样召回，供 host_judge / Decision Gate 复核；
    # 这些页按 0 分加进来：词法拒答门槛和置信度仍只看字面，语义只参与候选顺序（下面和字面排序做 RRF）
    sem = semantic.search(vault, query, con, cache_path(vault))
    sem_rank: list[str] = []
    if sem:
        sem_rank = [r for r, _ in sem]
        have = {row[1] for row in rows}
        extra = [r for r in sem_rank if r not in have]
        if extra:
            marks = ",".join("?" * len(extra))
            rows = list(rows) + [(*row, 0.0) for row in con.execute(
                "SELECT d.rowid, d.rel, d.tier, d.status, d.how, d.title, d.name FROM files f JOIN docs d "
                f"ON d.rowid = f.rid WHERE f.rel IN ({marks})", extra)]
    if not rows:
        return {"hits": [], "stats": stats, "query_tokens": qtok, "confidence": "none", "margin": 0.0}
    scope = scope.strip("/")
    hits = []
    qset = set(raw)
    qname = compact(query)
    single = is_single_concept(query)
    cards_dir = zones.real(vault, EXPERIENCE_DIR) + "/"
    skills_dir = skills_rel(vault) + "/"
    own_cards = bool(scope) and (scope + "/").startswith((cards_dir, skills_dir))
    for rid, rel, tier, status, how, title, name, s in rows:
        if scope and not (rel == scope or rel.startswith(scope + "/")):
            continue
        if not own_cards and rel.startswith((cards_dir, skills_dir)):
            continue  # 经验卡只走建议通路（experience.py），不当事实出现在召回里
        boost = TIER_BOOST.get(tier, 1.0)
        if tier == "topic":
            # 点名的主题档案是这个主题的总入口，排在同名的零散规则页前面；没点名就大幅降权
            boost *= TOPIC_NAMED if set(title.split()) & qset else TOPIC_UNNAMED
        if qname and len(qname) >= 2 and qname in (name or ""):
            boost *= TITLE_HIT  # 问的就是这页的名字（`DSH`、`SyGJ`、`封账`）
        hits.append({"rid": rid, "rel": rel, "tier": tier, "status": status, "how": how,
                     "score": round(-s * boost, 3)})
    hits.sort(key=lambda h: -h["score"])
    n_docs_all = con.execute("SELECT count(*) FROM files").fetchone()[0] or 1
    ent_terms = explicit_entity_terms(query, df, n_docs_all)
    if ent_terms:
        _apply_entity_alignment(con, query, hits, ent_terms)
    # 知识库（kb.py）：参考资料单独排、单独过门槛，不算「你定过什么」的证据，也不影响记忆这一块的置信度。
    # 没有知识库的页时，下面和以前一模一样
    lib_map = kb.classify(con, vault, [h["rel"] for h in hits]) if hits else {}
    lib = [h for h in hits if h["rel"] in lib_map]
    if lib:
        hits = [h for h in hits if h["rel"] not in lib_map]
    study = None
    ev_on = evidence.enabled(vault)
    if hits:
        n_all = con.execute("SELECT count(*) FROM files").fetchone()[0] or 1
        plan = evidence.question_plan(con, sys.modules[__name__], query, n_all, qtok)
        # 重排和拒答关着时，段落证据只给交出去的那几页（回执里标段落行号用），不必看满 20 页
        n_ev = EVIDENCE_PAGES if ev_on or os.environ.get("KROUTER_EVIDENCE_STUDY") else max(limit, AGG_PAGES)
        if plan:
            evs = evidence.page_evidence(con, plan, [h["rid"] for h in hits[:n_ev]])
            for h in hits[:n_ev]:
                h["ev"] = evs.get(h["rid"])
        if os.environ.get("KROUTER_EVIDENCE_STUDY"):
            study = {"plan": {k: plan[k] for k in ("type", "names", "first", "nums")} if plan else None,
                     "cands": [{"rel": h["rel"], "score": h["score"], "tier": h["tier"], "ev": h.get("ev")}
                               for h in hits[:EVIDENCE_PAGES]]}
    args = (con, vault, query, limit, stats, qtok, raw, df, present, named, titled, single, gate, scope, own_cards,
            cards_dir, skills_dir)
    # 资料页不算证据，但也不能因为把它们拿走，记忆的首条就显得领先更多：差距照旧和排在旁边的资料页比；
    # 前三名全是资料页时，沿用 2.0 对剪藏的封顶（最多 low，问题里还有整库没有的词就是库里没有）
    rival = lib[0]["score"] if lib else None
    crowded = bool(lib) and len(lib) >= min(DIRECT_FIRST, len(lib) + len(hits)) and all(
        h["rel"] in lib_map for h in sorted(lib + hits, key=lambda h: -h["score"])[:DIRECT_FIRST])
    order = evidence.rerank(hits, EVIDENCE_PAGES, evidence.time_window(query, evidence.today()) if ev_on else None,
                            ev_on) if hits and any(h.get("ev") for h in hits[:EVIDENCE_PAGES]) else None
    cap = None
    if limit == PAGES and order is not None and evidence.aggregate(query):
        args = args[:3] + (AGG_PAGES,) + args[4:]  # 加总题、列举题：答案散在好几页里，多交几页直接命中
        cap = PAGES - DIRECT_FIRST  # 联想的位置照旧两个，多出来的都给直接命中
    # 可选的段落重排（rerank.py，照 Hindsight 的交叉编码器）：装了模型才跑，前 20 页按最好一段的得分重排；
    # 门槛和置信度照旧按整页排序算，只换交出去的顺序。没装、关掉或出错时 order 不变
    if hits and sem_rank:
        fused = fuse(order if order is not None else hits, sem_rank)
        if fused is not None:
            order = fused
    rr = rerank.order(vault, query, order if order is not None else hits, tokens) if hits else None
    if rr is not None:
        order = rr
    if order is not None and LEX_ANCHOR and any(h["score"] > 0 for h in hits):
        order = anchored(order, hits, LEX_ANCHOR)
    if rr is not None and order is not None:
        # Apply after anchoring so a lexical anchor cannot re-promote a stale passage.
        order = demote_dead_after_rerank(query, order)
    out = _decide(*args, hits, assoc, conflict, rival=rival, crowded=crowded, order=order, assoc_cap=cap,
                  ev_gate=ev_on)
    if lib:
        ref = _decide(*args[:3], KB_PAGES, *args[4:], lib, False, False, library=True)
        if ref["hits"] and ref["confidence"] != "none":
            out["kb"] = [kb_entry(vault, h, lib_map[h["rel"]], con) for h in ref["hits"]]
            out["kb_confidence"] = ref["confidence"]
    if study is not None:
        out["study"] = study
    return out


_ZH_ENTITY_RE = re.compile(
    r"([\u4e00-\u9fff]{2,6}?)(?:项目|系统|服务|模块|团队|小组|部门|平台|仓库|集群|产品|客户|账号|频道|应用|插件|基地|分部|方案|工具|接口|环境|数据库|分支|策略|版本|计划|任务|活动|门店|园区|模型|引擎|工作流|渠道)"
    r"|([\u4e00-\u9fff]{2,4}?)(?:组|队|馆|室|站|仓|厂|店|院|所|科|厅|楼|库)(?=[^\u4e00-\u9fff]|的|在|和|与|及|内|里|上|下|中|出|入|用|要|每|有|没|是|为|按|从|到|把|被|向|对|将|可|须|应|禁|$)"
)
_ZH_QUOTED_ENTITY_RE = re.compile(r"(?:「([\u4e00-\u9fffA-Za-z0-9_-]{2,12})」|《([\u4e00-\u9fffA-Za-z0-9_-]{2,12})》|『([\u4e00-\u9fffA-Za-z0-9_-]{2,12})』)")
_ZH_ENTITY_STOP_PREFIX = frozenset({
    "这个", "那个", "某个", "哪个", "哪些", "所有", "全部", "每个", "当前", "现在", "最新", "原有", "原来",
    "以前", "之前", "旧版", "新版", "线上", "线下", "本地", "云端", "默认", "我们", "你们", "他们", "自己",
    "公司", "个人", "用户", "内部", "外部", "相关", "其他", "不同", "同类", "具体", "整个", "一般", "如果",
    "关于", "需要", "可以", "应该", "还是", "或者", "以及", "一个", "两个", "几个", "多少", "什么", "怎么",
})


def is_history_query(query: str) -> bool:
    """Whether the user explicitly asks about superseded/prior/historical decisions."""
    return bool(_HISTORY_INTENT_RE.search(query or ""))


def include_history() -> bool:
    """Whether `KROUTER_INCLUDE_HISTORY=1` explicitly requests full superseded bodies."""
    return os.environ.get("KROUTER_INCLUDE_HISTORY", "").strip().lower() in ("1", "true", "on", "yes")


def explicit_entity_terms(query: str, df: dict[str, int], n_docs: int) -> list[str]:
    """Distinctive named entity terms explicitly referenced in `query` that exist in the vault (`df > 0`)
    and are selective enough to identify one specific project/service/entity rather than the whole vault."""
    max_df = max(4, int(n_docs * 0.25))
    out: list[str] = []
    # 1. Explicit Chinese entity heads before generic entity-type nouns or inside CJK quotes
    norm_q = unicodedata.normalize("NFKC", query or "")
    zh_heads = [m.group(1) or m.group(2) for m in _ZH_ENTITY_RE.finditer(norm_q)]
    zh_heads += [next(g for g in m.groups() if g) for m in _ZH_QUOTED_ENTITY_RE.finditer(norm_q)]
    for head in zh_heads:
        if not head or head in _ZH_ENTITY_STOP_PREFIX or any(c in FUNCTION_CHARS for c in head):
            continue
        bgs = [head[i : i + 2] for i in range(len(head) - 1)]
        cands = [b for b in bgs if b not in _ZH_ENTITY_STOP_PREFIX and 0 < df.get(b, 0) <= max_df]
        if cands:
            rarest = min(cands, key=lambda b: (df.get(b, 10**9), b))
            if rarest not in out:
                out.append(rarest)
    # 2. Explicit non-sentence-initial capitalized Latin entity names present in the vault
    for nm in named_words(query):
        if 0 < df.get(nm, 0) <= max_df and nm not in out:
            out.append(nm)
    return out


def _apply_entity_alignment(con: sqlite3.Connection, query: str, hits: list[dict], entity_terms: list[str]) -> None:
    """Boost live candidates that contain the explicitly named entity (guarding against small-vault BM25 0-IDF
    collapse) and demote cross-entity hits missing it."""
    if not hits or not entity_terms:
        return
    check = hits[:40]
    rids = [h["rid"] for h in check if "rid" in h]
    if not rids:
        return
    t_marks = ",".join("?" * len(entity_terms))
    r_marks = ",".join("?" * len(rids))
    matched: dict[int, set[str]] = {}
    for rid, term in con.execute(
        f"SELECT doc, term FROM vinst WHERE term IN ({t_marks}) AND doc IN ({r_marks}) "
        "AND col IN ('title','triggers','body')",
        entity_terms + rids,
    ):
        matched.setdefault(rid, set()).add(term)
    if not matched:
        return
    n_ent = len(entity_terms)
    hist_q = is_history_query(query)
    ref_score = max((h["score"] for h in check if h["score"] > 0), default=1.0)
    for h in check:
        got = len(matched.get(h["rid"], ()))
        is_dead = h.get("tier") == "dead" or str(h.get("status") or "").lower() in DEAD_STATUS
        if got == n_ent:
            if is_dead and not hist_q:
                h["score"] = round(h["score"] * 0.5, 3)
            else:
                base = max(h["score"], ref_score * 0.85)
                h["score"] = round(base * 1.35, 3)
            h["entity_match"] = True
        elif got == 0:
            h["score"] = round(h["score"] * 0.45, 3)
            h["entity_miss"] = True
    hits.sort(key=lambda h: -h["score"])


def _entity_attribute_mismatch(con: sqlite3.Connection, rid: int, query: str, raw: list[str],
                               df: dict[str, int], entity_terms: list[str]) -> bool:
    """Detect cross-entity substitution or entity-only non-answer when a query names a specific entity:
    1) Top page does not mention the named entity at all (`青鹭项目用什么数据库` -> `白鹭项目数据库`), OR
    2) Top page mentions the named entity, yet matches zero non-entity content/attribute terms of the question
       (`青鹭项目用什么数据库` -> `青鹭项目发布时间`, which never mentions `数据库`)."""
    if not entity_terms:
        return False
    ent_marks = ",".join("?" * len(entity_terms))
    ent_hit = {t for (t,) in con.execute(
        f"SELECT DISTINCT term FROM vinst WHERE term IN ({ent_marks}) AND doc = ? "
        "AND col IN ('title','triggers','body')",
        entity_terms + [rid],
    )}
    if not ent_hit:
        return True
    ent_chars = {c for t in entity_terms if is_cjk_bigram(t) for c in t}
    generic_noun_bgs = {
        "项目", "系统", "服务", "模块", "团队", "小组", "部门", "平台", "仓库", "集群", "产品", "客户",
        "账号", "频道", "应用", "插件", "基地", "分部", "每周", "每天", "时候", "时间", "如何", "怎么",
    }
    content, generic = lexicon()
    valid_zh = content | generic
    attr_terms: list[str] = []
    for t in dict.fromkeys(raw):
        if t in entity_terms or t in generic_noun_bgs or t in QUERY_STOP or t.isdigit():
            continue
        if is_cjk_bigram(t):
            if any(c in ent_chars or c in FUNCTION_CHARS for c in t) or t[0] in COUNT_CHARS:
                continue
            if t in valid_zh and df.get(t, 0) > 0:
                attr_terms.append(t)
        else:
            if len(t) >= 3 and t not in EN_FUNCTION and _known_latin(t, df):
                attr_terms.append(t)
    if not attr_terms:
        return False
    check_terms: list[str] = []
    for t in attr_terms:
        check_terms.append(t)
        if not is_cjk_bigram(t):
            check_terms.extend(latin_forms(t))
    a_marks = ",".join("?" * len(check_terms))
    attr_hit = con.execute(
        f"SELECT 1 FROM vinst WHERE term IN ({a_marks}) AND doc = ? "
        "AND col IN ('title','triggers','body') LIMIT 1",
        check_terms + [rid],
    ).fetchone()
    if attr_hit is not None:
        return False
    # Only treat missing attribute as a cross-entity mismatch when another page in the vault actually holds
    # that attribute term (avoiding false refusals on legitimate synonym paraphrases of a rule update).
    other_has_attr = con.execute(
        f"SELECT 1 FROM vinst WHERE term IN ({a_marks}) AND doc != ? "
        "AND col IN ('title','triggers','body') LIMIT 1",
        check_terms + [rid],
    ).fetchone()
    return other_has_attr is not None


_HISTORY_INTENT_RE = re.compile(
    r"\b(?:"
    r"previous(?:ly)?|former(?:ly)?|retired|superseded|deprecated|archived|"
    r"rejected|history|historical|originally|used to|at that time|back then|"
    r"(?:old|older|past|original|prior)\s+(?:rules?|decisions?|polic(?:y|ies)|versions?|settings?|configs?|defaults?|setup|approach|workflow|way|plan|design|stack|provider|tool|model|endpoint|port|limit|schedule|fee|price|rate|name|address|process|convention|standard|choice|option|method|behavior|behaviour|scheme|format|db|database|server|host|branch|channel|quota|budget|guideline|practice)s?|"
    r"(?:what|which)\s+(?:was|were)\s+(?:the\s+)?(?:old|previous|prior|original|former)\b|"
    r"(?:was|were|did\s+\w+|used\s+to)[^?.!]{0,40}\bbefore\b|"
    r"(?:before|prior\s+to)\s+(?:the\s+)?(?:change|update|switch|migration|upgrade|rewrite|cutover|refactor|revision|replacement|v\d|20\d\d|we\s+(?:switched|changed|moved|migrated|upgraded|updated|replaced))"
    r")\b"
    r"|以前|原来|原先|原定|曾经|当时|那时|那时候|那会儿|那阵子|当年|早先|早些时候|先前|旧版|旧规|历史|取代前|废弃前|改规前|切换前|迁移前|升级前|更改前|最早|最初|旧政策|旧方案|旧约定|已废弃|已替代|已停用"
    r"|之前(?:用的是|用的啥|用的什么|定的是|规定的是|采用的是|选的是|走的是|叫什么)"
    r"|(?:^|[，。？！、,\s]|我们|团队|公司|项目|系统|这里|改[成规版]?|换[成了]?|切换|更新|20\d{2}年\d{1,2}月?)之前(?!\s*(?:要|需|需要|得|应该|应|必须|务必|先|记得|注意|检查|确认|核对|准备|不能|不要|严禁|禁止|怎么验证|怎么做|做什么|看什么|跑什么))"
    r"(?:的[\u4e00-\u9fffA-Za-z0-9]{0,6}?(?:规则|规定|政策|版本|方案|决定|约定|做法|配置|设置|安排|方式|标准|名称|名字|地址|工具|模型|渠道|流程|默认|旧|清单|策略|口径|价格|费率)|是|曾|一直|都|用|定|规定|采用|选|走|跑|写|叫|说|怎么定|怎么算|是什么|啥|哪)"
    r"|过去(?:的[\u4e00-\u9fffA-Za-z0-9]{0,6}?(?:规则|规定|政策|版本|方案|决定|约定|做法|配置|安排|方式|标准|策略|流程)|曾|一直|是|用|定|规定)",
    re.IGNORECASE,
)
# "What superseded the previous policy?" asks for the successor, not the historical page.
_SUCCESSOR_QUERY_RE = re.compile(
    r"\b(?:what|which)(?:\s+[\w-]+){0,3}\s+(?:policy|rule|decision|version)\s+(?:superseded|replaced)\b"
    r"|\b(?:what|which)\s+(?:superseded|replaced)\b|(?<!被)(?:取代了|替代了)",
    re.IGNORECASE,
)
_CURRENT_INTENT_RE = re.compile(
    r"\b(?:now|currently|current|still|today|latest|active|instead)\b"
    r"|现在|目前|如今|现行|当前|还在|还是|改成了|换成|最新|如今",
    re.IGNORECASE,
)


_EN_MONTHS = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_QUERY_YM_ZH_RE = re.compile(r"(?<!\d)(20\d{2})\s*年\s*(\d{1,2})\s*月")
_QUERY_YM_ISO_RE = re.compile(r"(?<!\d)(20\d{2})-(\d{2})(?:-\d{2})?(?!\d)")
_QUERY_YM_EN_RE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+(20\d{2})\b",
    re.IGNORECASE,
)


def extract_query_ym(query: str) -> tuple[int, int] | None:
    """Extract an explicit (year, month) date mentioned in `query`, if any."""
    q = query or ""
    for pat in (_QUERY_YM_ZH_RE, _QUERY_YM_ISO_RE):
        m = pat.search(q)
        if m:
            y, mo = int(m.group(1)), int(m.group(2))
            if 1 <= mo <= 12:
                return (y, mo)
    m = _QUERY_YM_EN_RE.search(q)
    if m:
        mo = _EN_MONTHS.get(m.group(1).lower()[:3])
        if mo:
            return (int(m.group(2)), mo)
    return None


def is_pure_history_query(query: str) -> bool:
    """Whether `query` asks strictly about a past/retired state (not a current rule or successor)."""
    q = query or ""
    if not _HISTORY_INTENT_RE.search(q):
        return False
    if _SUCCESSOR_QUERY_RE.search(q) or _CURRENT_INTENT_RE.search(q):
        return False
    return True


def is_current_or_successor_query(query: str) -> bool:
    """Whether `query` explicitly asks for the current rule or the successor of an old rule."""
    q = query or ""
    return bool(_SUCCESSOR_QUERY_RE.search(q) or _CURRENT_INTENT_RE.search(q))


def demote_dead_after_rerank(query: str, order: list[dict]) -> list[dict]:
    """Keep live decisions ahead of stale ones without moving unrelated or unscored hits."""
    query = query or ""
    if not order or (_HISTORY_INTENT_RE.search(query) and not _SUCCESSOR_QUERY_RE.search(query)):
        return order

    # Only the scored head has rr. Callers passing a bare ranking omit rr on every hit.
    has_scores = any("rr" in hit for hit in order)
    live, stale, slots = [], [], []
    for i, hit in enumerate(order):
        if has_scores and "rr" not in hit:
            continue
        status = str(hit.get("status") or "").lower()
        if hit.get("tier") == "dead" or status in DEAD_STATUS:
            stale.append(hit)
        elif status in {"active", "provisional"}:
            live.append(hit)
        else:
            continue
        slots.append(i)
    if not live or not stale:
        return order
    result = order.copy()
    for i, hit in zip(slots, live + stale):
        result[i] = hit
    return result


def anchored(order: list[dict], lexical: list[dict], k: int) -> list[dict]:
    """`order` with the first `k` pages of the lexical order among its first DIRECT_FIRST places (in `order`'s own
    order); the pages they displace move down, nothing is dropped."""
    top = {id(h) for h in lexical[:min(k, DIRECT_FIRST)]}
    first = {id(h) for h in order[:DIRECT_FIRST]}
    missing = {i for i in top if i not in first}
    if not missing:
        return order
    head = {id(h) for h in order[:DIRECT_FIRST - len(missing)]} | missing
    return [h for h in order if id(h) in head] + [h for h in order if id(h) not in head]


def fuse(lexical: list[dict], sem_rank: list[str], k: int = 60) -> list[dict] | None:
    """Reciprocal rank fusion of the lexical order and the semantic arm's (Hindsight's fusion, k=60): each page
    scores 1/(k + its rank) in each list it is in. Pages the semantic arm did not return keep their lexical order
    relative to one another. When every candidate has zero lexical score (zero-overlap paraphrase), rank purely by
    semantic order while keeping superseded/dead pages below live ones. None when the semantic arm adds nothing."""
    srank = {r: i + 1 for i, r in enumerate(sem_rank)}
    if not any(h["rel"] in srank for h in lexical):
        return None
    has_lex = any(h.get("score", 0) > 0 for h in lexical)
    if not has_lex:
        for h in lexical:
            if h["rel"] in srank:
                h["sem"] = srank[h["rel"]]
        return sorted(lexical, key=lambda h: (1 if h.get("tier") == "dead" else 0, srank.get(h["rel"], 10**9)))
    score = {
        id(h): (
            1.0 / (k + i + 1)
            + ((TIER_BOOST["dead"] if h.get("tier") == "dead" else 1.0) / (k + srank[h["rel"]]) if h["rel"] in srank else 0.0)
        )
        for i, h in enumerate(lexical)
    }
    for h in lexical:
        if h["rel"] in srank:
            h["sem"] = srank[h["rel"]]
    return sorted(lexical, key=lambda h: -score[id(h)])


KB_PAGES = 3  # 知识库那一块最多列几页
EVIDENCE_PAGES = 20  # 排在前面的这么多页看段落证据


def kb_entry(vault: Path, h: dict, why: str, con: sqlite3.Connection | None = None) -> dict:
    """One knowledge-base hit for the receipt: path, why it is reference material, score, its title and source; for a
    page recognised automatically (`auto`) also the signals behind it (`signals`, e.g. `source,long,other-language`)."""
    title, source = Path(h["rel"]).stem, ""
    try:
        meta, _body = split_frontmatter((vault / h["rel"]).read_text(encoding="utf-8", errors="replace")[:8000])
    except OSError:
        meta = {}
    title = meta.get("title") or title
    for key in ("source", "url", "source_url", "link", "original", "source_file", "来源", "原文"):
        if meta.get(key):
            source = redact(meta[key])
            break
    entry = {"rel": h["rel"], "kb": why, "tier": h["tier"], "status": h["status"], "score": h["score"],
             "title": redact(title), "source": source}
    if why == "auto" and con is not None:
        row = con.execute("SELECT why FROM origin WHERE rel=?", (h["rel"],)).fetchone()
        entry["signals"] = row[0] if row else ""
    return entry


def _decide(con: sqlite3.Connection, vault: Path, query: str, limit: int, stats: dict, qtok: list[str], raw: list[str],
            df: dict[str, int], present: list[str], named: set[str], titled: set[str], single: bool, gate: bool,
            scope: str, own_cards: bool, cards_dir: str, skills_dir: str, hits: list[dict], assoc: bool,
            conflict: bool, library: bool = False, rival: float | None = None, crowded: bool = False,
            order: list[dict] | None = None, assoc_cap: int | None = None, ev_gate: bool = False) -> dict:
    """The gate, the confidence and the pages for one ranked list: your memory's (`library=False`), or the knowledge
    base's (`library=True`: no answer cards, no associated pages, no conflict tie-break, no asked-before check)."""
    qset = set(raw)
    # 自己以前问过、那次没有记下答案的会话摘录：对上的只是你自己的提问，不是知识，不当证据（真实库里发现）
    asked = []
    for h in ([] if library else hits[:ASKED_CHECK]):
        if h["status"] == "imported" and asked_only(vault, h["rel"], qset):
            asked.append(h["rel"])
    if asked:
        hits = [h for h in hits if h["rel"] not in asked]
    ranked = hits
    hits = hits[:limit]
    if not hits:
        return {"hits": [], "stats": stats, "query_tokens": qtok, "confidence": "none", "margin": 0.0,
                **({"asked": asked} if asked else {})}
    n_docs = con.execute("SELECT count(*) FROM files").fetchone()[0] or 1
    strong = strong_matches(con, hits[0]["rid"], present, df, titled, small=n_docs < SMALL_VAULT, known=named)
    top = hits[0]["score"]
    second = hits[1]["score"] if len(hits) > 1 else 0.0
    if rival is not None:
        second = max(second, rival)  # 最接近的对手也可能是知识库的页
    margin = (top / second if second else 9.9) if top > 0 else 0.0
    # bm25 的量级随库大小变化：小库按文档数等比缩放下限，千篇以上用满额
    scale = min(1.0, n_docs / 1000)
    # 关键词式查询（`DSH`、`SyGJ`）本身只有一个实词，命中它就够；整句问题仍要求至少两个实词
    need = min(MIN_STRONG_MATCH, query_content_terms(raw, df, titled))
    # 问题的核心词库里一次都没出现（`Kubernetes`），只靠一两个边角词凑上的，判为库外
    unknown = unknown_content_terms(raw, df)
    # 问题里有库里一次都没出现过的汉字（`咖啡`、`除垢`），而首条只对上一个实词：问的是库外的事，
    # 只是借了库里的一个词（`定时`）。字比词稳：换个说法会产生库里没有的双字，但不会凭空多出库里没有的字
    alien = alien_chars(raw, df)
    # 问题里的真词有两个以上整库都没有，而且比首条页对上的真词还多：问的主要是库外的事（`纠错之后的房贷利率`）
    absent_words, top_words = outside_words(con, hits[0]["rid"], raw, df)
    off_vault = absent_words >= 2 and absent_words > top_words
    unnamed = absent_names(query, df)
    ent_terms = explicit_entity_terms(query, df, n_docs)
    ent_mismatch = (not library) and _entity_attribute_mismatch(con, hits[0]["rid"], query, raw, df, ent_terms)
    if single:
        # 一个概念的短查询：只有一个词可比，不按"至少两个实词"拦；但仍要过（减半的）分数下限
        refuse = top < SCORE_MIN * scale * 0.5 or (unknown and strong == 0) or bool(unnamed) or ent_mismatch
    else:
        refuse = (top < SCORE_MIN * scale or (strong < need and top < SINGLE_TERM_SCORE * scale) or strong == 0
                  or (unknown and strong <= 2) or (strong < need and alien >= ALIEN_MIN) or off_vault
                  or bool(unnamed) or ent_mismatch)
    partial = not single and strong < need
    if gate and refuse:
        conf = "none"
    elif partial:
        conf = "low"
    elif margin >= 1.5 and hits[0]["tier"] in ("rule", "topic"):
        conf = "high"
    elif margin >= 1.15:
        conf = "medium"
    else:
        conf = "low"
    # 前几条全是网页剪藏（别人写的参考材料，不是你的笔记）：最多 low；问题里还有整库都没有的词，就是库里没有
    clipped = conf != "none" and not library and all_clippings(con, hits[:DIRECT_FIRST])
    if clipped:
        conf = "none" if gate and absent_stems(con, raw, df) else "low"
    if crowded and conf != "none":
        conf = "none" if gate and absent_stems(con, raw, df) else "low"
    if asked and gate and conf == "low":
        conf = "none"  # 排在前面的只是你以前的提问，剩下的又只是弱匹配：库里没有
    # 段落证据（evidence.py）：门槛照旧按整页排序算；交出去的页按最好的一段重排，再看证据补拒或补答
    ev_none = rescued = ""
    if order is not None:
        first = hits[0]
        ranked = [h for h in order if h["rel"] not in asked]
        hits = ranked[:limit]
        top3 = ranked[:DIRECT_FIRST]
        if conf != "none" and gate and ev_gate:
            ev_none = evidence.veto(top3)
            if ev_none:
                conf = "none"
        elif gate and ev_gate and refuse and not clipped and not crowded and not asked and evidence.rescue(top3):
            conf, rescued = "low", "1"
        if (conf == "none" and gate and refuse and RESCUE_RR is not None and not library and not clipped
                and not crowded and not asked and max((h["rr"] for h in top3 if "rr" in h), default=-1.0) >= RESCUE_RR):
            conf, rescued = "low", "rerank"
        if conf == "high" and hits and hits[0] is not first:
            conf = "medium"  # 整页排第一的不是证据最好的那页：不说「直接」
    found = None
    picks: list[dict] = []
    if conf != "none":
        if conflict:
            # 没有模型、还没提炼时，同一件事的新旧两页：新页在前，并说明较早的一页说法不同（拿不准只标不排）
            found = associate.conflicts(sys.modules[__name__], con, vault, ranked, qtok)
            if found:
                associate.apply_conflict(ranked, found)
        # 前 DIRECT_FIRST 个位置永远是直接命中；联想只填后面的位置（直接命中不够时可以往前补），
        # 用不完的位置再给后面的直接命中。拒答时（conf == none）不走这里：联想不会把"库里没有"变成"有"
        keep = min(DIRECT_FIRST, len(ranked))
        n = max(0, limit - keep) if assoc and not partial else 0
        if assoc_cap is not None:
            n = min(n, assoc_cap)
        if n:
            spread = associate.spread(con, ranked, {h["rel"] for h in ranked[:keep]}, scope)
            # 联想也不带出经验卡和技能；也不从记忆扩散到知识库的页，占掉记忆的位置
            away = kb.classify(con, vault, [p["rel"] for p in spread]) if spread else {}
            picks = [p for p in spread if (own_cards or not p["rel"].startswith((cards_dir, skills_dir)))
                     and p["rel"] not in away][:n]
        taken = {p["rel"] for p in picks}
        hits = ranked[:keep] + [h for h in ranked[keep:] if h["rel"] not in taken][: limit - keep - len(picks)]
    for h in ranked:
        h.pop("rid", None)
    if hits and conf != "none" and not partial and not library:
        attach_answers(vault, hits, raw, df)  # 只对上一个词时不给生成的答案：那一行读起来像定论
    out = {"hits": hits, "stats": stats, "query_tokens": qtok, "margin": round(margin, 2),
           "strong": strong, "confidence": conf, "partial": partial and conf != "none"}
    if clipped and conf != "none":
        out["clipped"] = True
    if assoc_cap is not None and len(hits) + len(picks) > PAGES:
        # 加总题多交的直接命中排在联想页后面：前 PAGES 页和平常一模一样，多出来的单列在 `more`
        cut = max(DIRECT_FIRST, PAGES - len(picks))
        out["hits"], out["more"] = hits[:cut], hits[cut:]
    if ev_none:
        out["evidence_none"] = ev_none
    if rescued == "rerank":
        out["rerank_rescued"] = True
    elif rescued:
        out["evidence_rescued"] = True
    if picks:
        out["assoc"] = picks
    if found:
        out["conflict"] = found
    if asked:
        out["asked"] = asked
    return out


# ---------- 只对上了你自己以前的提问 ----------

ASKED_CHECK = 10  # 只看排在前面的这么多页（读文件的只有还没提炼的会话摘录）
UNDISTILLED = re.compile(r"还没提炼|not distilled yet")
ASK_LINE = re.compile(r"^- \*\*(?:问|Q)\*\*[^：:]*[：:]\s?(.*)$")
ANSWER_LINE = re.compile(r"^\s+\*\*(?:答|A)\*\*[：:]\s?(.*)$")
QUESTION_CUE = re.compile(r"[?？]|^\s*(what|which|how|when|where|who|why|whose|is|are|do|does|did|can|could|should|"
                          r"would|will)\b|吗|什么|怎么|怎样|哪|是否|多少|有没有|几|为何|为什么|查一下|查查|look (it )?up", re.I)
REFUSED = re.compile(r"recall:\s*none|not in (the |your |this )?(vault|memory|notes)|no record|nothing (about|on) (it|this|that)|"
                     r"does(n't| not) (have|cover|say|know)|库里没有|没有(这方面的)?记录|没有记下|查不到|没找到|没有找到|找不到|不知道", re.I)
ASKED_NOTE = ("recall_note: you asked this before ({pages}), but no answer was recorded then; that page holds only your "
              "question, so it is not evidence. The vault does not know: say so.")


def asked_only(vault: Path, rel: str, qset: set[str]) -> bool:
    """An undistilled session excerpt where the question's words match only your own questions, and no answer
    shares them (or every answer that does says the vault has nothing). A line where you stated something (no
    question) counts as evidence, as does any answer with the question's words in it."""
    try:
        body = (vault / rel).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    head = body.split("\n---", 1)[0] if body.startswith("---") else ""
    if "type: session-excerpt" not in head or not UNDISTILLED.search(head):
        return False  # 只看还没提炼的会话摘录；提炼过的、别的页都不管（机密页的 how 被换掉了，所以读页头）
    turns: list[list[str]] = []
    for line in body.splitlines():
        m = ASK_LINE.match(line)
        if m:
            turns.append([m.group(1), ""])
            continue
        a = ANSWER_LINE.match(line)
        if a and turns:
            turns[-1][1] = a.group(1)
        elif turns and line.startswith("  ") and line.strip():
            turns[-1][1 if turns[-1][1] else 0] += " " + line.strip()
    seen = False
    for ask, answer in turns:
        if qset & set(tokens(answer)) and not REFUSED.search(answer):
            return False  # 回答里有这件事：是知识
        if qset & set(tokens(ask)):
            if not QUESTION_CUE.search(ask):
                return False  # 你自己说的一句话（"以后都用 SQLite"）：是知识
            seen = True
    return seen


CLIP_PATH = kb.CLIP_PATH  # 剪藏识别挪到 kb.py：剪藏自动算知识库
CLIP_FM = kb.CLIP_FM
CLIP_NOTE = ("recall_note: every page found is a clipped web page (reference someone else wrote, not your own notes). "
             "Say what it says and where it came from, not as something decided; if it does not answer the question, "
             "say the vault does not cover it.")


def absent_stems(con: sqlite3.Connection, raw: list[str], df: dict[str, int]) -> list[str]:
    """Latin question words of 4+ letters that no word in the vault even starts like (`password` when the vault has
    no `passw…`; `move` is there when the vault has `moved`): the question asks about something the vault never
    mentions in any form."""
    out = []
    for t in raw:
        if is_cjk_bigram(t) or len(t) < 4 or t.isdigit() or t in EN_FUNCTION or _known_latin(t, df):
            continue
        stem = t[: max(4, len(t) - 2)]
        hit = con.execute("SELECT 1 FROM vrow WHERE term >= ? AND term < ? LIMIT 1", (stem, stem + "\uffff")).fetchone()
        if not hit:
            out.append(t)
    return out


def all_clippings(con: sqlite3.Connection, hits: list[dict]) -> bool:
    """Whether every one of these pages is a web clipping: under a folder named for clippings (`剪藏`, `Clippings`,
    `Web clips`), or with clipper frontmatter (a `source:` URL, a `clippings` tag, `type: clipping`)."""
    if not hits:
        return False
    for h in hits:
        if CLIP_PATH.search(h["rel"]):
            continue
        row = con.execute("SELECT text FROM fm WHERE rel=?", (h["rel"],)).fetchone()
        if not (row and CLIP_FM.search(row[0] or "")):
            return False
    return True


def page_list(res: dict, k: int = PAGES) -> list[str]:
    """The pages a reader is given, in the receipt's order: the direct hits (the first `DIRECT_FIRST` of them always
    there, then any the associative path left room for), then the associated pages; at most `k`."""
    return ([h["rel"] for h in res.get("hits", [])] + [a["rel"] for a in res.get("assoc", [])]
            + [h["rel"] for h in res.get("more", [])])[:k]


VIA_LABEL = {"words": "shares words with", "link": "linked with", "supersedes": "replaces or is replaced by",
             "session": "same session as", "day": "same day as", "cocite": "cited together with"}


def via_text(steps: list[dict]) -> str:
    parts = []
    for v in steps:
        words = f" ({', '.join(v['words'])})" if v.get("words") else ""
        parts.append(f"{VIA_LABEL.get(v['kind'], v['kind'])} {v['from']}{words}")
    return "; ".join(parts)


ASSOC_HEAD = ("associated: pages connected to the hits above that the question did not name; read one only if the "
              "hits leave part of the question open")


def print_extras(res: dict, kind: str) -> None:
    """The conflict note (before the hits) or the associated block (after them), as `recall_index` and
    `route_knowledge` print them."""
    if kind == "conflict" and res.get("clipped"):
        print(CLIP_NOTE)
    if kind == "conflict" and res.get("conflict"):
        print(associate.conflict_note(res["conflict"]))
    if kind == "assoc" and res.get("assoc"):
        print(ASSOC_HEAD)
        for a in res["assoc"]:
            flag = f" status={a['status']}" if a["status"] else ""
            print(f"- {a['rel']} tier={a['tier']}{flag} assoc={a['score']}")
            print(f"  via: {via_text(a['via'])}")
            if a["how"]:
                print(f"  how: {a['how']}")


# 知识库那一块的回执（kb.py）。只有知识库对得上、记忆里没有时，回执第一行先说「你的记忆里没有这件事」
KB_HEAD = {
    "en": ("knowledge_base: reference material in your knowledge base (articles, clippings, documents: someone else's "
           "writing, not something you decided). Cite it as a source with its path; never give it as your decision"),
    "zh": "knowledge_base: 你知识库里的参考资料（文章、剪藏、文档，是别人写的，不是你定过的事）。作为资料引用、给出处；不要说成你的决定",
}
MEMORY_NONE = {
    "en": ("memory: none (your memory has nothing on this; only reference material in your knowledge base matched, "
           "listed under knowledge_base)"),
    "zh": "memory: none（你的记忆里没有这件事；只有知识库里的参考资料对得上，列在 knowledge_base 下面）",
}


# ---------- 三态回执：记忆里有直接依据 / 只有相关的页 / 没有 ----------
# 只是把置信度说成一句话放在回执第一行，不改排序、不改交哪些页、不改置信度怎么算。
# direct：别名锁命中，或置信度 high；related：medium 或 low；none：拒答。
SETTINGS_FILE = "krouter-settings.psv"  # 记忆文件夹根目录，一行一个 `key|value`；目前只有 `strict|on`
RELATED_USE = {
    "en": ("Answer only if one of the pages below has a sentence that answers the question outright: quote that sentence "
           "and its page. If none does, tell the user the memory does not have it."),
    "zh": "只有当下面某一页里有一句话直接回答了问题时才作答，并引出那一句和出处；引不出这样一句，就告诉用户记忆里没有。",
}
STATE_LINE = {
    "en": {
        "direct": "memory: direct (your memory states this: answer from the page below and cite it)",
        "related": "memory: related (your memory has no direct answer to this, only related pages. " + RELATED_USE["en"] + ")",
        "host_review": ("memory: related (wording gate found no direct match; check host_judge below. "
                        + RELATED_USE["en"] + ")"),
        "none": "memory: none (your memory has nothing on this: say so instead of guessing)",
        "strict": ("memory: none (strict mode: your memory has no direct answer to this; the related pages are named on "
                   "one line below, not as evidence)"),
    },
    "zh": {
        "direct": "memory: direct（你的记忆里有直接依据：按下面这一页回答，并注明出处）",
        "related": "memory: related（你的记忆里没有这件事的直接答案，只有相关的页。" + RELATED_USE["zh"] + "）",
        "host_review": ("memory: related（字面门槛未直接对上，请按下面的 host_judge 段落判断。"
                        + RELATED_USE["zh"] + "）"),
        "none": "memory: none（你的记忆里没有这件事：直说，不要猜）",
        "strict": "memory: none（严格模式：你的记忆里没有这件事的直接答案；相关的页在下面一行点名，不作为依据）",
    },
}
RELATED_PAGES = {"en": "related_pages: {pages} (strict mode: not evidence; say the memory does not have it)",
                 "zh": "related_pages: {pages}（严格模式：不作为依据；告诉用户记忆里没有）"}


def answer_state(res: dict | None, locked: bool = False) -> str:
    """`direct` (an alias lock, or confidence `high`), `related` (`medium` or `low`) or `none` (refused)."""
    if locked:
        return "direct"
    if not res or not res.get("hits") or res.get("confidence") in (None, "none"):
        return "none"
    return "direct" if res.get("confidence") == "high" else "related"


def strict_on(vault: Path | None) -> bool:
    """Strict mode: only a direct answer counts; `related` goes to the host as `none`. `KROUTER_STRICT` (1/on/true or
    0/off/false) wins; else a `strict|on` line in the memory folder's `krouter-settings.psv`; else off."""
    env = (os.environ.get("KROUTER_STRICT") or "").strip().lower()
    if env in ("1", "on", "true", "yes"):
        return True
    if env in ("0", "off", "false", "no"):
        return False
    if vault is None:
        return False
    try:
        text = (Path(vault) / SETTINGS_FILE).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return False
    for line in text.splitlines():
        key, _, val = line.partition("|")
        if key.strip().lower() == "strict" and not line.lstrip().startswith("#"):
            return val.strip().lower() in ("on", "1", "true", "yes")
    return False


def state_line(vault: Path, res: dict | None, query: str, locked: bool = False, strict: bool = False,
               host_review: bool = False) -> str:
    """The receipt's first line: what the memory has on the question, in the vault's language."""
    lang = _note_lang(vault, query)
    state = answer_state(res, locked)
    if state == "none":
        if kb_only(res):
            return MEMORY_NONE[lang]
        if host_review and not strict:
            return STATE_LINE[lang]["host_review"]
        return STATE_LINE[lang]["none"]
    if state == "related" and strict:
        return STATE_LINE[lang]["strict"]
    return STATE_LINE[lang][state]


def kb_only(res: dict | None) -> bool:
    """Your memory refused, and the knowledge base has pages for the question."""
    return bool(res and res.get("kb") and (not res.get("hits") or res.get("confidence") == "none"))


def print_kb(vault: Path, res: dict, query: str, lines: int = 1) -> None:
    """The knowledge-base block: each page with why it is reference material, its title, source and best lines."""
    if not res.get("kb"):
        return
    print(KB_HEAD[_note_lang(vault, query)])
    for h in res["kb"]:
        print(f"- {h['rel']} kb={h['kb']} score={h['score']}")
        print(f"  title: {h['title']}")
        if h.get("source"):
            print(f"  source: {h['source']}")
        for ln, text in best_lines(vault / h["rel"], res.get("query_tokens") or [], max(1, lines)):
            print(f"  L{ln}: {text}")


def strong_matches(con: sqlite3.Connection, rid: int, terms: list[str], df: dict[str, int],
                   named: set[str] = frozenset(), small: bool = False, known: set[str] = frozenset()) -> int:
    """首条命中页里出现了几个"像词"的查询词。只碰上一个泛词的，多半是巧合。"""
    if not terms:
        return 0
    marks = ",".join("?" * len(terms))
    hit = {t for (t,) in con.execute(
        f"SELECT DISTINCT term FROM vinst WHERE term IN ({marks}) AND doc = ? AND col IN ('title','triggers','body')",
        terms + [rid],
    )}
    # 纯数字（年份、日期、序号）到处都有，只参与排序，不算实词
    content, generic = lexicon() if small else (set(), set())

    def wordlike(t: str) -> bool:
        # 小库里 `天会` 这种跨词碎片看起来也"像词"；只认通用词表里的词和标题、触发词里出现过的词
        return not small or not is_cjk_bigram(t) or t in named or t in known or t in content or t in generic

    return sum(1 for t in hit if (soft_weight(t, df) >= STRONG_W or t in named) and not t.isdigit()
               and not set(t) & FUNCTION_CHARS and wordlike(t))


# 通用汉字频率前 1500（由 jieba 0.42.1 自带词典 dict.txt 的词频累加得出，MIT）。小库里没有「知道」「已经」
# 不说明问的是库外；没有「咖啡」「除垢」才说明。只有不在这张表里、库里也没出现过的字，才算库外证据
COMMON_CHARS = frozenset(
    "一是人了不在有大中国和为这上他个地年来我会以到时要出的生学说道民家子也成行下们于后就发自之对得主长可过天作分方用多你着部能市等业全里工公经本都而高政法面门动日进区事代那去心小同北定开产前其军还然起种所"
    "如现理机体表力好外与文当两实重新三么只山水关明从化平建又制南内西没此将员名手最东头者月间无安看见各城十相但已些正口通想度加第她合院物性战由位常点海意场武使次二向治因立数样身情入原问把路被并利石老教万知"
    "级量任江及应省资委务元美特期世湖回系比气汉总展电科金先声提品设或义王社很统处四首共马形己儿司太目基领队直计别女权话少流命至报米给打变果书清活几州华解议更称程今决张导术府才保交放管结师便走达族反再题色五"
    "京河接条规式县白它改风光运信受什组听布百济党指论强做取技黄神选记斯真却职号界件花类何眼兵传带空干农边据集联古广完质阳难增历史专官每住商即步认车台林必死游举线言皇土团收考求德叫近备研争非具李众连调感转笑"
    "革该持始英克士尔让拉思根格造较际亲单朝红型价校约器字段周亚深候则功属积快图火千准究往极育装许参半令吃观鱼精办像帝八复影告远群包整构料随划算象容示投势热值夫网望源息语股铁断派速怎需片爱律纪支早况病境证编"
    "越局推满且列觉服双未居除乐企引标确织初青志率项飞球节察龙响药站施均消客失轻存低甚般击曾防请离落显罗营足素视护副食创余照兴占巴虽洲村费易试星木黑左宝置跟央识维采六底宫房音环案批切斗富乡另倒若按查故突责严"
    "桥模仅胜杀围席态破承招杨负层须父供续状域似依银范修找九致密终血旅钱赛独细效玉冲获习医演毛尽脸弹楼艺航陆右协七攻镇检写苏宗章注阿抗弟坐验封紧劳户优财养适陈喜卫排射哥油刻留急降念云微伤例景拿绝阶座刘刚害印"
    "亿沙母酒助闻超审待压升送监策略限竟香配藏敌呢差仍兰温园树征善波哪词岛止预怕继皮执味份角草男普答益谁船惊核街夏宣掌田久著画辑奇尼剑吧谈背免孩礼材愿洋春架筑括晚乱乎讲尚良友临激刀夜室既敢邦挥昌板胡欧福港叶"
    "简苦担句岁荆贵娘守辖威宜衣帮块堂额错剧充欢够孙班呼阵销坚练脚退读测吴希宁换版异某顾曲楚典朱毒菜判救宋茶洪含顺啊鲜败货矿端兄归冷忙买险康评肉吗厂永哈沉散遗停笔假输牛洞松渐顶训录否述毕督控丰献姑忽爷互亮纳"
    "襄登咱钟伯臣雄季脑介鄂召饭暗扩祖齐短烈赶牌恩诉移诗础露届蒙静喝盘卖植授伊湾博痛减穿逐秘庭陵固禁票灵杂姓泽吸侧庆妈遇追甲馆补唐炮沿殿刺怪彩俄旧警索岸轮妇载靠附毫怀软骨探雷旁罪枪牙迎序慢盛雨墙恶谷顿危稳熟"
    "概酸操诸绿佛荣针托宽折野付午肯库厚缺罢耳屋嘴末谢巨培页瓦款犯困店智拥雪翻圣戏旗吉婚奖岩疑币圆歌廷健卡烧析讨跑烟误仙疗舞亡闭汽伸脱秋姐繁侵川莫麻秀借寻私岗卷跳丽横驻套兼您君丁束纸夺袁灯坏坦丝径购阴床瞧择"
    "墓宪峰遍鲁庙掉丹桃御舰避售怒课播拔奥延虚隐粮络遭摇潜庄混厅婆奴鼓赵访睡震予童徐韦殖抓拜吨扬址洛休纵逃染纷贸透汇灭蛋森仪塔距狐融郡缓聚盖拍迹忠释润粉涓孔岭搜紫虑促抵钢塞寺津液码虎坛珍硬梁奔累役偏迫锛凡损"
    "壁哭替税综伦冰盟挂韩竞乌尤弱铺妹秦尊竹珠迅脉泥鬼纯睛刑途隆潮幅杯握谋剂幸奉乘抱朋谓频崇壮骑紝恐享鸡虫绍铜呈泛械摆欲奶敬措爆暴签猛郭嘉障缩亦废搞胞埃曰撤暖寒订俗绩阻盐萨勒忘奏孝贴灰梅触玩默醒胸莲篇柱裁啦"
    "淡抢捕闹纺截讯朗誉雅忍梦伙勇峡徒丈尾迷唱泉泰佳残闪伍呀疾署剩贼冠倾豆申贫诺麦泪羊尖辈镜涉贡爹缘摩妻殊贝零映甘骂糖岳饮奋棉雕跃汗冒渡努赞启阁斤裂患伏池鹿洗劲晋倍圈媒箭沟锋胆凭挑抬闯隔弄曹汤苗迁叹唯振储贯"
    "彻桌祭符僧衡炸旋喊凤黎郎援肥磁忌赏辽祥董仁辛瑞询敏浪貌毁昨巧腿抽荷陷焦净腹弃乃湘亩滑狗冬宏皆番尸伟桂览恢龄绕趣晶坡魏摸伴墨浓绪舍蓝荡阅井鸿旦惯症鸟窗扎辞聘穷堰宇键荒递恨隶厉杜闲腰袭侍灾涨叔湿寨幕豪郑磨"
)


LEXICON_FILE = Path(__file__).resolve().parent / "lexicon_zh2.txt"
COUNT_CHARS = set("一二两三四五六七八九十百千几每这那哪某各")
SMALL_VAULT = 300  # 页数少于这个，库内统计判断不了一个双字是不是词，改用通用词表和标题
GENERIC_WORDS = 1000  # 词表前 1000 个（之后、以后、正常、项目……）太常见，不作库外证据
_LEX: dict[str, set[str]] = {}


def lexicon() -> tuple[set[str], set[str]]:
    """(content words, generic words) from the bundled general-Chinese two-character word list."""
    if not _LEX:
        words = []
        if LEXICON_FILE.is_file():
            words = [w for w in LEXICON_FILE.read_text(encoding="utf-8").splitlines() if w and not w.startswith("#")]
        _LEX["generic"] = set(words[:GENERIC_WORDS])
        _LEX["content"] = set(words[GENERIC_WORDS:])
    return _LEX["content"], _LEX["generic"]


def outside_words(con: sqlite3.Connection, rid: int, raw: list[str], df: dict[str, int]) -> tuple[int, int]:
    """(真词里整库都没有的个数, 真词里首条页有的个数)。真词按通用词表判断，不靠库内统计——小库的统计判断不了
    `天会` 是不是词，也说明不了 `房贷`、`报销` 不在库里意味着什么；通用词表都能。"""
    content, _generic = lexicon()
    # 「两条」「这次」「每天」是数量和指代，不是在问什么东西
    words = [t for t in dict.fromkeys(raw) if is_cjk_bigram(t) and t in content and t[0] not in COUNT_CHARS]
    if not words:
        return 0, 0
    absent = sum(1 for t in words if not df.get(t, 0))
    marks = ",".join("?" * len(words))
    on_top = {t for (t,) in con.execute(
        f"SELECT DISTINCT term FROM vinst WHERE term IN ({marks}) AND doc = ?", words + [rid])}
    return absent, len(on_top)


def alien_chars(raw: list[str], df: dict[str, int]) -> int:
    """问题里有几个汉字在整个库里一次都没出现过、且不是通用常用字（虚字不算）。"""
    chars = {c for t in raw if is_cjk_bigram(t) for c in t if c not in FUNCTION_CHARS and c not in COMMON_CHARS}
    return sum(1 for c in chars if not df.get(c, 0))


def latin_forms(t: str) -> list[str]:
    """`services` 和库里的 `service` 是同一个词：复数 / 单数互认。"""
    forms = [t + "s", t + "es"]
    if t.endswith("ies"):
        forms.append(t[:-3] + "y")
    if t.endswith("es"):
        forms.append(t[:-2])
    if t.endswith("s"):
        forms.append(t[:-1])
    return forms


def _known_latin(t: str, df: dict[str, int]) -> bool:
    return any(df.get(f, 0) for f in [t, *latin_forms(t)])


CALENDAR = set("""january february march april may june july august september october november december jan feb mar apr
jun jul aug sep sept oct nov dec monday tuesday wednesday thursday friday saturday sunday""".split())


def absent_names(query: str, df: dict[str, int]) -> list[str]:
    """问题点名、整库一次都没出现过的专名：不在句首却带大写的拉丁词（`Peter`、`Seattle`、`iPad`）。

    问的是一个库里从没提过的人、地方或东西，库就答不了；借来的其他词（`museum`、`visit`）再多也一样。
    月份和星期不算：日期多半记在页面的日期里，不写成单词。句首的大写只是句首。"""
    text = unicodedata.normalize("NFKC", query or "")
    out = []
    for m in re.finditer(r"[A-Za-z][A-Za-z0-9]*", text):
        word = m.group(0)
        if not any(c.isupper() for c in word) or (word.isupper() and len(word) <= 2):  # `OK`、`AI` 不是在点名
            continue
        before = text[: m.start()].rstrip()
        if not before or before[-1] in ".?!。？！:：":
            continue
        t = word.lower()
        if len(t) < 2 or t in EN_FUNCTION or t in CALENDAR or _known_latin(t, df):
            continue
        out.append(t)
    return out


# ---------- 「记忆里没有」的近似题：确定性的覆盖信号（第 37 套研究用；规则见 near_miss_refuse） ----------

NAME_RE = re.compile(r"[A-Za-z][A-Za-z0-9]*")


def question_raw(query: str) -> list[str]:
    """The question's words as recall ranks with them (`raw` in `_recall`): no single Chinese character, no stop pair,
    English function words dropped unless nothing else is left."""
    raw: list[str] = []
    for t in tokens(query):
        if len(t) == 1 and CJK_RE.fullmatch(t):
            continue
        if t not in QUERY_STOP and t not in raw:
            raw.append(t)
    return [t for t in raw if t not in EN_FUNCTION] or raw


def _on(t: str, page: set[str], page_latin: list[str]) -> bool:
    """Whether a page (its token set) holds question word `t`: the word, a plural / singular, or for Latin words of 5+
    letters a word that starts the same way (`migrate` ~ `migration`), as `unseen_words` counts it."""
    if t in page:
        return True
    if is_cjk_bigram(t):
        return False
    if any(f in page for f in latin_forms(t)):
        return True
    if len(t) < 5:
        return False
    stem = t[: max(4, len(t) - 2)]
    return any(w.startswith(stem) for w in page_latin)


def named_words(query: str) -> list[str]:
    """Capitalised Latin words not at the start of a sentence (`Caroline`, `Seattle`), lowercased."""
    text = unicodedata.normalize("NFKC", query or "")
    out = []
    for m in NAME_RE.finditer(text):
        word = m.group(0)
        if not word[0].isupper() or (word.isupper() and len(word) <= 2):
            continue
        before = text[: m.start()].rstrip()
        if not before or before[-1] in ".?!。？！:：":
            continue
        t = word.lower()
        if t not in EN_FUNCTION and t not in CALENDAR and t not in out:
            out.append(t)
    return out


def coverage_signals(con: sqlite3.Connection, vault: Path, query: str, rels: list[str]) -> dict:
    """How much of the question the given pages (your memory's top hits, best first) hold. Deterministic, no model:

    - `cov1` / `cov3`: the share of the question's idf weight on the first page / on the first three together;
    - `rare_miss1` / `rare_miss3`: the question's rarest word that the memory holds at all is not on the first page /
      on none of the first three (the word that tells this question from its neighbours);
    - `line_cov`: the best single line's share of the idf weight (a near miss holds the words on different lines);
    - `bind_fail`: the question names someone or something (`named_words`) the memory knows, and no line of the first
      three pages holds that name together with one of the question's two rarest other words;
    - `nterms`, `nabsent`: the question's content words, and how many of them the memory never holds in any form."""
    raw = [t for t in question_raw(query) if not t.isdigit()]
    if not raw or not rels:
        return {}
    forms = {t: [t] + ([] if is_cjk_bigram(t) else latin_forms(t)) for t in raw}
    df = term_df(con, [f for fs in forms.values() for f in fs])
    n_docs = con.execute("SELECT count(*) FROM files").fetchone()[0] or 1

    def dfx(t: str) -> int:
        return max(df.get(f, 0) for f in forms[t])

    kept = [t for t in raw if dfx(t) > 0 and (not is_cjk_bigram(t) or not set(t) & FUNCTION_CHARS)]
    absent = [t for t in raw if dfx(t) == 0]
    out = {"nterms": len(raw), "nabsent": len(absent)}
    if not kept:
        return {**out, "cov1": 0.0, "cov3": 0.0, "line_cov": 0.0, "rare_miss1": False, "rare_miss3": False,
                "bind_fail": False}
    idf = {t: math.log((n_docs - dfx(t) + 0.5) / (dfx(t) + 0.5) + 1) for t in kept}
    total = sum(idf.values()) or 1.0
    pages, lines = [], []
    for rel in rels[:3]:
        try:
            text = (vault / rel).read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        _meta, body = split_frontmatter(text)
        toks = set(tokens(body)) | set(tokens(Path(rel).stem))
        pages.append((toks, [w for w in toks if not is_cjk_bigram(w)]))
        for line in body.splitlines():
            lt = set(tokens(line))
            if lt:
                lines.append((lt, [w for w in lt if not is_cjk_bigram(w)]))
    on = [{t for t in kept if _on(t, pt, pl)} for pt, pl in pages]
    union = set().union(*on) if on else set()
    rarest = max(kept, key=lambda t: (idf[t], t))
    best_line = 0.0
    for lt, ll in lines:
        best_line = max(best_line, sum(idf[t] for t in kept if _on(t, lt, ll)) / total)
    names = [t for t in named_words(query) if t in idf]
    others = sorted((t for t in kept if t not in names), key=lambda t: (-idf[t], t))[:2]
    bind_fail = bool(names) and bool(others) and not any(
        _on(nm, lt, ll) and any(_on(o, lt, ll) for o in others) for nm in names for lt, ll in lines)
    out.update({"cov1": round(sum(idf[t] for t in on[0]) / total, 4) if on else 0.0,
                "cov3": round(sum(idf[t] for t in union) / total, 4), "line_cov": round(best_line, 4),
                "rare_miss1": bool(on) and rarest not in on[0], "rare_miss3": rarest not in union,
                "bind_fail": bind_fail, "rarest": rarest})
    return out


def unknown_content_terms(raw: list[str], df: dict[str, int]) -> int:
    n = 0
    for t in raw:
        if df.get(t, 0) or t in EN_FUNCTION or (not is_cjk_bigram(t) and _known_latin(t, df)):
            continue
        # 只看拉丁专名（`Kubernetes`）。中文词库里没有多半只是换了说法（`讲究`），不代表问的是库外
        if not is_cjk_bigram(t):
            n += len(t) >= 4 and not t.isdigit()
    return n


def query_content_terms(raw: list[str], df: dict[str, int], named: set[str] = frozenset()) -> int:
    """问题里有几个实词：拉丁词、像词的双字；库里没有但由少见字组成的双字也算（说明问的是库外的东西）。"""
    n = 0
    for t in raw:
        if not is_cjk_bigram(t):
            n += len(t) >= 2 and not t.isdigit()
        elif set(t) & FUNCTION_CHARS:
            continue
        elif df.get(t, 0) > 0:
            n += soft_weight(t, df) >= STRONG_W or t in named
        else:
            n += min(df.get(t[0], 0), df.get(t[1], 0)) < 30
    return n


def broad_question(con: sqlite3.Connection, question: str) -> bool:
    """A card question with fewer than 2 content words (`logo 底用什么？`): it would pull unrelated asks onto its page.
    The same test the checkup page counts, so a card the generator keeps is never listed there as too broad."""
    raw = [t for t in tokens(question) if not (len(t) == 1 and CJK_RE.fullmatch(t))]
    df = term_df(con, raw + [c for t in raw if is_cjk_bigram(t) for c in t])
    titled = phrase_terms(con, [t for t in raw if is_cjk_bigram(t)], ("title",))
    return query_content_terms(raw, df, titled) < 2


def soft_weight(t: str, df: dict[str, int]) -> float:
    """跨词拼接的双字降权而不删除，真词（含由常用字组成的少见词）保留部分分量。"""
    if not is_cjk_bigram(t):
        return 1.0
    return max(0.2, min(1.0, wordness(t, df) / 0.3))


def phrase_terms(con: sqlite3.Connection, terms: list[str], cols: tuple[str, ...] = ("title", "triggers")) -> set[str]:
    """出现在任意标题（或触发词）里的双字：这些是完整写出来的短语，跨词拼接的垃圾双字基本不会出现。

    排序用标题+触发词；拒答只用标题——模型生成的口语触发词里有泛词（`帮我`），不能拿来撑"像词"。
    """
    if not terms:
        return set()
    marks = ",".join("?" * len(terms))
    return {t for (t,) in con.execute(
        f"SELECT DISTINCT term FROM vcol WHERE term IN ({marks}) AND col IN ({','.join('?' * len(cols))})",
        terms + list(cols))}


def compact(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    return re.sub(r"[\s\W_]+", "", text)


def is_single_concept(query: str) -> bool:
    """`DSH`、`发版`、`自动化`：一个英文词，或不超过 4 个汉字、没有空格。"""
    q = (query or "").strip()
    if not q or re.search(r"\s", q) or q.isdigit():
        return False  # 纯数字（年份、序号）不是一个概念
    if re.fullmatch(r"[A-Za-z0-9._+-]+", q):
        return True
    return bool(CJK_RE.fullmatch(q)) and len(q) <= 4


def load_cards(vault: Path) -> dict[str, list[dict]]:
    by: dict[str, list[dict]] = {}
    base = zones.path(vault, "90 系统文件")
    for path in sorted(base.rglob(CARD_GLOB)) if base.is_dir() else []:
        for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                card = json.loads(line)
            except json.JSONDecodeError:
                continue
            if card.get("rel") and card.get("q") and card.get("a"):
                by.setdefault(card["rel"], []).append(card)
    return by


SPECIFIC_BACKTICK = re.compile(r"`([^`]+)`")
# 结尾的 `_` 算标识符的一部分：`session_item_` 是控件名前缀，截成 `session_item` 就在原文里找不到整词了
SPECIFIC_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_./:~+#-]*[A-Za-z0-9_]|\d")
# 原文排版留的空格：`1 : 3.3`、`6230 / N70 / N73`、`1.2MB / 498 行`。答案照抄时去掉空格（`1:3.3`）不算改写
SPACED_JOINER = re.compile(r"[ \t]*([/:])[ \t]*")


def card_specifics(answer: str) -> list[str]:
    """What a card claims verbatim: backticked spans, numbers, paths / versions / commands, latin words ≥ 3."""
    # 全角冒号是中文标点，不是标识符的一部分（`Opus 5.5：/opt/…` 是两个片段）
    text = unicodedata.normalize("NFKC", (answer or "").replace("：", " "))
    found = [m.strip() for m in SPECIFIC_BACKTICK.findall(text) if m.strip()]
    for tok in SPECIFIC_TOKEN.findall(SPECIFIC_BACKTICK.sub(" ", text)):
        if any(c.isdigit() for c in tok) or any(c in tok for c in "./_:~#") or len(tok) >= 3:
            found.append(tok)
    return found


def occurs(spec: str, page: str) -> bool:
    """`spec` appears in `page` as a whole token: `3` is not in `30`, `80` is not in `8080`, `3` is not in `1.3`."""
    left = right = ""
    if spec[:1].isdigit():
        left = r"(?<![0-9_])(?<![0-9]\.)"  # `v0.9.2` 前面的字母可以有
    elif spec[:1].isalpha() and spec[:1].isascii():
        left = r"(?<![a-z0-9_])"
    if spec[-1:].isascii() and spec[-1:].isalnum():
        right = r"(?![a-z0-9_])(?!\.[0-9])"
    return re.search(left + re.escape(spec) + right, page) is not None


def faithful(answer: str, page_text: str) -> bool:
    """Every specific in the answer appears verbatim in the page, as a whole token.

    This checks specifics only. An answer with no numbers / paths / latin words has nothing to check,
    and a reworded sentence that flips the page's meaning still passes; checkup counts those cards.
    """
    page = unicodedata.normalize("NFKC", page_text or "").lower()
    page = page + "\n" + SPACED_JOINER.sub(r"\1", page)  # 两种写法都留着：原样的整词边界不受影响

    def present(spec: str) -> bool:
        spec = spec.lower()
        if occurs(spec, page):
            return True
        # `utun1/utun7`、`push/release`、`llm+DeepSeek`：答案把原文里分开写的词连在一起了，逐段核对。
        # 只拆带字母的词；纯数字组合（`1:3.3`、`8/16`）常是模型自己算出来的，必须整串在原文出现
        parts = [x for x in re.split(r"[/+]", spec) if x]
        words = len(parts) > 1 and all(len(x) >= 2 and re.search(r"[a-z]", x) for x in parts)
        return bool(words) and all(occurs(x, page) for x in parts)

    return all(present(spec) for spec in card_specifics(answer))


def question_terms(question: str) -> list[str]:
    """The card question's content words: no question words (`多少`), no function-char bigrams (`了吗`)."""
    return [t for t in dict.fromkeys(tokens(question))
            if len(t) > 1 and t not in QUERY_STOP and not (is_cjk_bigram(t) and set(t) & FUNCTION_CHARS)]


def grounded(card: dict, page_text: str, page_terms: set[str] | None = None) -> bool:
    """A card may rank its page or answer only if its answer is faithful and its question is about the page.

    Real cards always share at least one content word with their page (447/447 on the reference vault);
    a card asking about something the page never mentions (`咖啡机除垢周期是多少`) shares none.
    """
    if not faithful(card.get("a", ""), page_text):
        return False
    if page_terms is None:
        page_terms = set(tokens(page_text))
    if not any(t in page_terms for t in question_terms(card.get("q", ""))):
        return False
    # 答案应当取自这一页：用词大多在原页。真卡最低 0.38（447 张），编出来的整句答案远低于此
    words = [t for t in tokens(card.get("a", "")) if len(t) > 1 and not (is_cjk_bigram(t) and set(t) & FUNCTION_CHARS)]
    return not words or sum(t in page_terms for t in words) / len(words) >= ANSWER_SUPPORT_MIN


def attach_answers(vault: Path, hits: list[dict], raw: list[str], df: dict[str, int]) -> None:
    """Pick the card on each hit page whose question/answer share most of the query's content words."""
    cards = load_cards(vault)
    if not cards:
        return
    weights = {t: (0.0 if is_cjk_bigram(t) and set(t) & FUNCTION_CHARS else soft_weight(t, df)) for t in raw}
    total = sum(weights.values()) or 1.0
    for h in hits:
        page = vault / h["rel"]
        options = cards.get(h["rel"])
        if not options or not page.is_file():
            continue
        page_bytes = page.read_bytes()
        current = card_hashes(page_bytes)
        page_text = page_bytes.decode("utf-8", errors="replace")
        if is_secret_page(zones.canon(vault, h["rel"]), split_frontmatter(page_text)[0]):
            continue  # 机密页不附答案（旧卡要到下次夜间才会被清掉）
        best, best_cov = None, 0.0
        page_terms: set[str] | None = None
        for card in options:
            if card.get("sha") not in current:
                continue  # 页面正文改过，旧卡作废，等夜间重写
            if page_terms is None:
                page_terms = set(tokens(page_text))
            if not grounded(card, page_text, page_terms):
                continue  # 答案里的数字/路径/命令在原文里找不到，或问题跟这页无关，不给
            have = set(tokens(card["q"] + " " + card["a"]))
            cov = sum(w for t, w in weights.items() if t in have) / total
            strong = any(t in have and w >= STRONG_W for t, w in weights.items())
            if strong and cov > best_cov:
                best, best_cov = card, cov
        if best and best_cov >= CARD_MIN:
            h["answer"] = best["a"]
            h["answer_q"] = best["q"]


def is_cjk_bigram(t: str) -> bool:
    return len(t) == 2 and all(CJK_RE.fullmatch(c) for c in t)


def term_df(con: sqlite3.Connection, terms: list[str]) -> dict[str, int]:
    uniq = sorted(set(terms))
    if not uniq:
        return {}
    marks = ",".join("?" * len(uniq))
    return dict(con.execute(f"SELECT term, doc FROM vrow WHERE term IN ({marks})", uniq).fetchall())


def wordness(bigram: str, df: dict[str, int]) -> float:
    pair = df.get(bigram, 0)
    base = min(df.get(bigram[0], 0), df.get(bigram[1], 0))
    return pair / base if base else 0.0


def best_lines(path: Path, qtok: list[str], k: int = 1, span: tuple[int, int] | None = None) -> list[tuple[int, str]]:
    """The `k` lines of a page that hold the most question words, in file order. `span` (first, last line, from 1):
    the best paragraph found by recall (`evidence.page_evidence`); lines are taken from it first."""
    if span and span[0] > 0:
        got = best_lines(path, qtok, k)
        inside = [x for x in (_scored_lines(path, qtok) or []) if span[0] <= x[1] <= span[1]]
        if inside:
            inside.sort(key=lambda x: (-x[0], x[1]))
            return sorted((i, text) for _n, i, text in inside[:k])
        return got
    scored = _scored_lines(path, qtok)
    if scored is None:
        return []
    scored.sort(key=lambda x: (-x[0], x[1]))
    return sorted((i, text) for _n, i, text in scored[:k])


def _scored_lines(path: Path, qtok: list[str]) -> list[tuple[int, int, str]] | None:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    if is_secret_page(path.name, split_frontmatter(text)[0]):
        return None  # 机密页只给路径
    lines = text.splitlines()
    scored = []
    for i, line in enumerate(lines, 1):
        lt = set(tokens(line))
        n = sum(1 for t in qtok if t in lt)
        if n:
            scored.append((n, i, redact(line.strip())[:160]))
    return scored


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", default=os.environ.get("OBSIDIAN_VAULT", ""))
    ap.add_argument("--query", default="")
    ap.add_argument("--scope", default="", help="vault-relative dir or file to restrict to")
    ap.add_argument("--limit", type=int, default=PAGES)
    ap.add_argument("--lines", type=int, default=1, help="best matching lines to show per hit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--stats", action="store_true")
    args = ap.parse_args()
    if not args.vault:
        print("set KROUTER_VAULT (or OBSIDIAN_VAULT) to your memory folder, or pass --vault", file=sys.stderr)
        return 2
    vault = Path(args.vault)
    db = cache_path(vault)
    if args.rebuild and db.exists():
        db.unlink()
    if args.stats or not args.query:
        con = connect(db)
        st = refresh(vault, con)
        tiers = dict(con.execute("SELECT tier, count(*) FROM docs GROUP BY tier").fetchall())
        built = (con.execute("SELECT v FROM meta WHERE k='built_at'").fetchone() or [""])[0]
        print(json.dumps({"cache": str(db), "built_at": built, "tiers": tiers, **st}, ensure_ascii=False))
        return 0
    res = recall(vault, args.query, args.scope, args.limit)
    if args.json:
        print(json.dumps(res, ensure_ascii=False))
        return 0
    strict = strict_on(vault)
    folded = strict and answer_state(res) == "related"
    print(state_line(vault, res, args.query, strict=strict))
    print(f"recall_confidence: {res.get('confidence', 'none')}")
    print(f"recall_margin: {res.get('margin', 0)}")
    print(f"recall_strong_terms: {res.get('strong', 0)}")
    if res.get("partial"):
        print(PARTIAL_NOTE)
    if res["hits"] and (note := unseen_note(vault, res, args.query)):
        print(note)
    if folded:
        print("recall: none (no page covers enough of the question; do not guess)")
        print(RELATED_PAGES[_note_lang(vault, args.query)].format(pages="; ".join(page_list(res))))
        print_kb(vault, res, args.query, 2)
        return 0
    if not res["hits"] or res.get("confidence") == "none":
        if res.get("asked"):
            print(ASKED_NOTE.format(pages=", ".join(res["asked"][:2])))
        print("recall: none (no page covers enough of the question; do not guess)")
        print_kb(vault, res, args.query, 2)
        return 0
    print_extras(res, "conflict")
    print("recall:")
    for h in res["hits"]:
        flag = f" status={h['status']}" if h["status"] else ""
        flag += f" conflict={h['conflict']}" if h.get("conflict") else ""
        print(f"- {h['rel']} tier={h['tier']}{flag} score={h['score']}")
        if h.get("answer"):
            print(f"  answer (generated): {redact(h['answer'])}")
        if h["how"]:
            print(f"  how: {h['how']}")
        for ln, text in best_lines(vault / h["rel"], res["query_tokens"], args.lines):
            print(f"  L{ln}: {text}")
    print_extras(res, "assoc")
    print_kb(vault, res, args.query)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
