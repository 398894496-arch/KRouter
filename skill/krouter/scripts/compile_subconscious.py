#!/usr/bin/env python3
"""Compile the L0 standing index (下意识) from the alias map + source frontmatter.

Read-only on sources. Writes one generated page. Expired / not-yet-valid rows stay out of L0.
Agents load that page; they open a vault page only after a lock hit.
"""

from __future__ import annotations

import argparse
import os
import json
import re
from datetime import date, datetime
from pathlib import Path

import sys

import zones
from canonical_lookup import in_force, load_rows, map_for, parse_frontmatter

REL = "90 系统文件/自动化/下意识.md"
HOW_MAX = 80
CLASSES = {"constraint", "result", "method", "evidence", "episodic"}


def kind_for(source: str, fm: dict[str, str]) -> str:
    tagged = (fm.get("memory_class") or "").strip()
    if tagged in CLASSES:
        return tagged
    if tagged in {"router", "preference", "correction"}:
        return "constraint"
    if "纠错" in source:
        return "constraint"
    if "偏好" in source or "约束" in source:
        return "constraint"
    if "准经验" in source:
        return "method"
    if source.startswith("02 "):
        return "method"
    if source.startswith("01 "):
        return "result"
    if source.startswith("04 "):
        return "result"
    if source.startswith("03 "):
        return "evidence"
    if source.startswith("05 "):
        return "episodic"
    return "constraint"


def pipe_safe(value: str) -> str:
    return re.sub(r"\s+", " ", (value or "").replace("|", "/")).strip()


def how_for(anchor: str, fm: dict[str, str]) -> str:
    # Map evidence anchor is the standing one-liner. Page title is just the file name.
    raw = fm.get("how") or anchor or fm.get("title") or ""
    text = pipe_safe(raw)
    if len(text) > HOW_MAX:
        text = text[: HOW_MAX - 1].rstrip() + "…"
    return text


def nonempty_meta(raw: str) -> bool:
    v = (raw or "").strip().lower()
    return v not in {"", "[]", "{}", "none", "null", "false", "no", "0", "-"}


def correction_flag(source: str, fm: dict[str, str], aliases: list[str]) -> str:
    if "纠错" in source:
        return "yes"
    if nonempty_meta(fm.get("correction", "")):
        return "yes"
    if nonempty_meta(fm.get("supersedes", "")):
        return "yes"
    joined = ";".join(aliases).lower()
    if "correction" in joined or "supersedes" in joined or "纠错" in joined:
        return "yes"
    return "no"


def compile_rows(
    vault: Path,
    map_path: Path,
    today: date | None = None,
) -> list[str]:
    today = today or date.today()
    lines: list[str] = []
    for case_id, aliases, source, anchor in load_rows(map_path):
        path = vault / source
        fm = parse_frontmatter(path)
        live, valid_from, invalid_at = in_force(fm, today)
        if not live:
            continue
        if not path.is_file():
            continue
        kind = kind_for(zones.canon(vault, source), fm)
        how = how_for(anchor, fm)
        flag = correction_flag(source, fm, aliases)
        alias_s = pipe_safe(";".join(aliases))
        lines.append(
            "|".join(
                [
                    case_id,
                    kind,
                    alias_s,
                    how,
                    flag,
                    valid_from,
                    invalid_at,
                    source,
                ]
            )
        )
    return lines


def render(lines: list[str], map_sha: str, generated_at: str) -> str:
    body = [
        "---",
        "title: 下意识",
        "status: generated",
        f"generated_at: {generated_at}",
        f"row_count: {len(lines)}",
        f"canonical_map_sha256: {map_sha}",
        "---",
        "",
        "# 下意识",
        "",
        "L0 standing index. Load this page. Open a vault page only after a lock hit.",
        "Do not dump the vault into context. `correction:yes` → run the correction route first.",
        "No lock → the router answers with L1 recall (ranked pages + one-line `how`, rule pages first).",
        "`recall: none` means no page covers the question: say so, do not guess.",
        "",
        "# id|kind|aliases|how|correction|valid_from|invalid_at|source",
        *lines,
        "",
    ]
    return "\n".join(body)


def file_sha256(path: Path) -> str:
    import hashlib

    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_vault(
    vault: Path,
    map_path: Path | None = None,
    out: Path | None = None,
    today: date | None = None,
) -> Path:
    vault = vault.resolve()
    map_path = (map_path or map_for(vault)).resolve()
    dest = out or zones.path(vault, REL)
    dest.parent.mkdir(parents=True, exist_ok=True)
    lines = compile_rows(vault, map_path, today=today)
    map_sha = file_sha256(map_path) if map_path.is_file() else ""
    generated_at = datetime.now().isoformat(timespec="seconds")
    dest.write_text(render(lines, map_sha, generated_at), encoding="utf-8")
    return dest


# ---------- the standing index handed to the host at session start (2.0) ----------
#
# The hook's lock catches a page by its name. People mostly mention a thing in other words (set 32: 7 of 24), and a
# lookup by words cannot see that; the host model can, when the list of things the vault knows is in front of it. So
# the session-start hook hands over this index: one line per topic (its name, other names, what was decided, the
# page), live pages only, a line budget, and one usage line that says how to fetch a page, with no tool assumed.

INDEX_LINES = 60          # 主题行数上限
INDEX_CHARS = 5400        # 索引正文的字数上限（Claude Code 单条 additionalContext 上限 10,000 字，会话开始还要带决定和经验）
INDEX_HOW = {"zh": 26, "en": 48}
INDEX_NAMES = 1           # 每行最多列几个别的叫法
INDEX_HEAD = {
    "zh": "KRouter 下意识索引（用户记忆库里定过的事，每行：名字／别的叫法：定了什么〔页〕；不是用户说的话）：",
    "en": "KRouter standing index (things the user's vault has settled; each line: name / other names: what was "
          "decided [page]; not something the user said):",
}
INDEX_TAIL = {
    "zh": ("用法：用户的话提到上面任何一件事，哪怕换了说法、没说名字，回答前先取那一页：调用 krouter_ask（MCP 服务 "
           "krouter，工具列表里没有就按名字找），问题写那件事的名字；没有这个工具就在终端运行 {cmd}，或直接读 {vault}/〔页〕。"
           "只取和这句话最相关的那一页，回答里注明出处页。用户粘贴的代码、日志、命令输出里碰巧出现的词不算提到。"
           "和用户的话无关就什么都不做，也不要提这份索引。{more}"),
    "en": ("How to use: when the user's message touches anything listed above, even in other words and without its "
           "name, fetch that page before answering: call krouter_ask (MCP server krouter; look it up by name if your "
           "tool list does not show it) with the thing's name; with no such tool, run {cmd} in a terminal, or read "
           "{vault}/[page]. Fetch only the one page that bears on the message most, and cite it in your answer. A "
           "word that merely appears inside code, a log or command output the user pasted is not a mention. If "
           "nothing listed bears on the message, do nothing and do not mention this index.{more}"),
}
INDEX_MORE = {"zh": "库里还有 {n} 件没列出，别的事也可以照样先查。", "en": " {n} more are not listed; the same applies to them."}
# KROUTER_TOPICS=1（第 48 套）：没列出的主题可以分组列出来，这句话告诉宿主怎么列
INDEX_MORE_TOPICS = {
    "zh": "上面只列了一部分，还有 {n} 件没列出。用户的话说的是某一组管的那类事、上面又没有对应的条目时，调用 krouter_topics 并传那一组的"
          "名字（没有这个工具就在终端运行 {tcmd}），在里面找到那件事的名字，再取那一页。",
    "en": " {n} more are not listed. When the user's message is about the kind of thing one of the groups holds and no "
          "line above covers it, call krouter_topics with that group's name (with no such tool, run {tcmd} in a terminal), find "
          "the topic's name there, then fetch its page.",
}
INDEX_GROUPS = 12         # 索引里最多列几个分组（按主题数从多到少）
INDEX_GROUPS_HEAD = {"zh": "库里定过的事按文件夹分组（含上面列出的）：", "en": "Everything settled, by folder (those above included): "}


def index_groups(vault: Path, topics: list[dict], lang: str) -> str:
    """One line for the standing index when topics do not fit (`KROUTER_TOPICS=1`, set 48 addendum): each folder with
    how many topics it holds and four of their names spread evenly over the group's order."""
    groups: dict[str, list[str]] = {}
    for t in topics:
        page = zones.real(vault, t["rel"])
        groups.setdefault(page.rsplit("/", 1)[0] if "/" in page else ".", []).append(t["name"])
    parts = []
    ordered = sorted(groups.items(), key=lambda kv: (-len(kv[1]), kv[0]))
    for g, names in ordered[:INDEX_GROUPS]:
        n = len(names)
        ex = [names[i] for i in sorted({0, n // 3, (2 * n) // 3, n - 1})]
        parts.append(f"{g}/（{n} 件，如 {'、'.join(ex)}）" if lang == "zh" else f"{g}/ ({n}, e.g. {'; '.join(ex)})")
    more = len(ordered) - INDEX_GROUPS
    tail = (f"；另有 {more} 组" if lang == "zh" else f"; {more} more groups") if more > 0 else ""
    return INDEX_GROUPS_HEAD[lang] + ("；" if lang == "zh" else "; ").join(parts) + tail
INDEX_FULL_MIN = 0.2      # 主题多时，整行至少占预算的这么多（排在最前的那些），其余的主题只列名字
INDEX_NAMES_HEAD = {"zh": "也记着（只列名字，提到了同样先取那一页）：", "en": "Also known (names only; the same applies): "}


def _tail_jsonl(path: Path, limit: int = 2_000_000) -> list[dict]:
    try:
        with path.open("rb") as fh:
            fh.seek(0, 2)
            size = fh.tell()
            fh.seek(max(0, size - limit))
            data = fh.read().decode("utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for line in data.splitlines()[1 if len(data) >= limit else 0:]:
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def last_used(vault: Path) -> dict[str, str]:
    """{page: newest time it was brought by the prompt hook or cited by a lookup}, from the state folder's logs."""
    import os

    base = Path(os.environ.get("KROUTER_STATE_DIR") or Path.home() / ".local/state/krouter")
    seen: dict[str, str] = {}
    for row in _tail_jsonl(base / "recalled.jsonl"):
        if row.get("page"):
            seen[row["page"]] = max(seen.get(row["page"], ""), str(row.get("ts", "")))
    for row in _tail_jsonl(base / "queries.jsonl"):
        for rel in ([row.get("top")] if row.get("top") else []) + list(row.get("pages") or []):
            if rel:
                seen[rel] = max(seen.get(rel, ""), str(row.get("ts", "")))
    return seen


# 模板自带的别名表（中文模板那份的指纹；英文的由样例表按英文名字换算，见 sample_table）：库里还是这份，说明里面只有
# 模板的示例页，会话开始不把它们当成用户定过的事列出来。改了中文模板的别名表，tests/test_session_start.py 会提醒更新这里
TEMPLATE_ZH_TABLE_SHA256 = "b29d30c975741f8390b55c8ab36a898e0c2c9db918020bf31b008ccf4b0be70c"


def _norm_sha(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.replace("\r\n", "\n").strip().encode("utf-8")).hexdigest()


def sample_path() -> Path:
    """The alias table next to this code: the shipped sample, unless a host replaced it with a link to its own table."""
    return Path(__file__).resolve().with_name("canonical_sources.psv")


def sample_table(vault: Path, mp: Path) -> bool:
    """The vault's alias table is still the one the install laid down from the template: the code's sample, the same
    with the English names (an English vault), or the Chinese template's. Then it names only the template's example
    pages."""
    sample = sample_path()
    try:
        mine = _norm_sha(mp.read_text(encoding="utf-8"))
        base = sample.read_text(encoding="utf-8")
    except OSError:
        return False
    if sample.is_symlink():
        # 代码目录里那份是指向库里别名表的软链（升级时保住用户的表）：它不是样例，拿它比只会把用户自己的表认成模板
        return mine == TEMPLATE_ZH_TABLE_SHA256
    known = {_norm_sha(base), TEMPLATE_ZH_TABLE_SHA256}
    try:
        known.add(_norm_sha(zones.map_aliases(base, zones._rows(zones.EN_TABLE))))
        known.add(_norm_sha(zones.map_aliases(base, zones.pairs(vault))))
    except Exception:  # noqa: BLE001
        pass
    return mine in known


def table_state(vault: Path) -> str:
    """`own`: the vault has an alias table of its own. `none`: it has none (the one next to the code is a sample, not
    this vault's knowledge). `sample`: just installed, the table still names only the template's example pages, which
    are not things the user settled."""
    import os

    mp = map_for(vault)
    sample = sample_path()
    if not mp.is_file() or (mp.resolve() == sample.resolve() and not sample.is_symlink() and not os.environ.get("KROUTER_MAP")):
        return "none"
    if sample_table(vault, mp) and not os.environ.get("KROUTER_MAP"):
        return "sample"
    return "own"


INDEX_PAGES_MIN = 10      # 第 49 套：现行的规则页和主题页不到这么多（库不是按模板摆的），其他页也按标题列
INDEX_PAGES_SCAN = 1500   # 每一层最多核对这么多页（按改动时间从新到旧），再多的不列
SYSTEM_DIR = "90 系统文件/"


def index_pages(vault: Path, skip: set[str], today: date | None = None) -> list[dict]:
    """`KROUTER_INDEX_PAGES` (set 49; on by default from set 51's h2, `0` turns it off): the pages in force that the alias table does not name, to be listed by title in
    the standing index: [{rel, name, when}]. In force as the prompt hook reads it (`recollect.current` gives the page
    itself: not replaced, not expired, not secret, not knowledge base), not a log type. Rule pages, then topic pages,
    the newest first; when the vault holds fewer than INDEX_PAGES_MIN of those, pages of the `other` tier outside
    the system folder after them. Project pages and logs are never listed. Reads the recall index, writes nothing; no
    index yet, or a vault still on the template's sample table: no pages."""
    import sqlite3

    import recollect
    import recall_index as ri

    if table_state(vault) == "sample":
        return []
    today = today or date.today()
    try:
        con = sqlite3.connect(f"file:{ri.cache_path(vault)}?mode=ro", uri=True, timeout=60)
        try:
            # 只读 `files` 这张小表，层从路径算：扫 `docs` 会把每一页的正文都从盘上读一遍（会话开始时是冷的）
            rows = [(rel, ri.tier_of(zones.canon(vault, rel), ""), mtime_ns) for rel, mtime_ns in
                    con.execute("SELECT rel, mtime_ns FROM files ORDER BY mtime_ns DESC, rel")]
        finally:
            con.close()
    except sqlite3.Error:
        return []
    used = last_used(vault)

    def live(tier: str) -> list[dict]:
        out = []
        for rel, _tier, mtime_ns in [r for r in rows if r[1] == tier][:INDEX_PAGES_SCAN]:
            canon = zones.canon(vault, rel)
            if tier == "other" and canon.startswith(SYSTEM_DIR):
                continue
            fm = (recollect.page(vault, rel) or ({}, ""))[0]
            if ri.tier_of(canon, (fm.get("status") or "").strip().lower()) != tier:
                continue  # 作废的、自动生成的：索引库里记在 dead 层
            cur = recollect.current(vault, rel, today)
            if cur is None or cur[0] != rel:
                continue
            if (fm.get("type") or "").lower() in recollect.LOG_TYPES:
                continue
            updated = str(fm.get("date") or fm.get("valid_from") or fm.get("verified_at") or "")[:10] \
                or date.fromtimestamp(mtime_ns / 1e9).isoformat()
            out.append({"rel": canon, "name": re.sub(r"\s+", " ", str(fm.get("title") or Path(rel).stem)).strip(),
                        "when": max(updated, used.get(canon, "")[:10])})
        out.sort(key=lambda x: ("".join(chr(0x10FFFF - ord(c)) for c in x["when"]), x["name"]))
        return out

    pages = live("rule") + live("topic")
    if len(pages) < INDEX_PAGES_MIN:
        pages += live("other")
    return [p for p in pages if p["rel"] not in skip and p["name"]]


def index_topics(vault: Path, today: date | None = None) -> list[dict]:
    """One topic per live page the alias table names: [{rel, name, others, how, rule, when}], best first (rule pages,
    then the newest of last used and last updated). A row on a replaced page counts for the page that replaced it."""
    import recollect
    import recall_index as ri

    today = today or date.today()
    mp = map_for(vault)
    if table_state(vault) != "own":
        return []
    try:
        rows = load_rows(mp)
    except ValueError:
        return []
    topics: dict[str, dict] = {}
    for case_id, aliases, source, anchor in rows:
        cur = recollect.current(vault, source, today)
        if cur is None:
            continue
        rel = cur[0]
        t = topics.setdefault(rel, {"rel": rel, "names": [], "anchor": "", "direct": False})
        direct = rel == source
        names = [a for a in aliases if a not in t["names"]]
        t["names"] = (names + t["names"]) if direct and not t["direct"] else (t["names"] + names)
        if direct and not t["direct"]:
            t["anchor"], t["direct"] = anchor, True
    used = last_used(vault)
    out = []
    for rel, t in topics.items():
        fm, body = recollect.page(vault, rel) or ({}, "")
        canon = zones.canon(vault, rel)
        how = fm.get("how") or t["anchor"] or recollect.gist(body) or fm.get("title") or Path(rel).stem
        updated = str(fm.get("date") or fm.get("valid_from") or fm.get("verified_at") or "")[:10]
        if not updated:
            try:
                updated = date.fromtimestamp((vault / rel).stat().st_mtime).isoformat()
            except OSError:
                updated = ""
        when = max(updated, used.get(canon, "")[:10])
        out.append({"rel": canon, "name": t["names"][0] if t["names"] else Path(rel).stem,
                    "others": t["names"][1:], "how": how, "rule": ri.tier_of(canon, fm.get("status", "")) == "rule",
                    "when": when})
    out.sort(key=lambda x: (not x["rule"], "".join(chr(0x10FFFF - ord(c)) for c in x["when"]), x["name"]))
    return out


def standing_index(vault: Path, today: date | None = None, lines: int = INDEX_LINES, chars: int = INDEX_CHARS) -> str:
    """The session-start index: at most `lines` topics within `chars` characters, then the usage line."""
    import shlex

    from krouter_redact import redact

    topics = index_topics(vault, today)
    # 第 49 套：别名表没点名的现行页，按标题排在「只列名字」那一段的后面，占同一份预算
    extra = index_pages(vault, {t["rel"] for t in topics}, today) if os.environ.get("KROUTER_INDEX_PAGES", "1").strip() != "0" else []
    if not topics and not extra:
        return ""
    lang = "en" if zones.lang(vault) == "en" else "zh"
    body, used = [], 0
    rows = []
    for t in topics:
        cjk = bool(re.search(r"[\u3400-\u9fff]", t["how"] + t["name"]))
        n = INDEX_HOW["zh" if cjk else "en"]
        how = re.sub(r"\s+", " ", t["how"]).strip()
        how = how if len(how) <= n else how[: n - 1].rstrip() + "…"
        names = "／".join([t["name"]] + t["others"][:INDEX_NAMES]) if cjk else " / ".join([t["name"]] + t["others"][:INDEX_NAMES])
        page = zones.real(vault, t["rel"])  # 库里真实的路径：宿主照着读 {vault}/[page]（英文库是 02 Methods/…）
        rows.append((t, redact(f"- {names}：{how}〔{page}〕" if cjk else f"- {names}: {how} [{page}]")))
    fits = sum(len(r) + 1 for _t, r in rows[:lines]) <= chars and len(rows) <= lines
    group_line = ""
    if not fits and os.environ.get("KROUTER_TOPICS") == "1":
        group_line = redact(index_groups(vault, topics, lang))  # 分组这一行也算在预算里，只列名字的部分让出位置
        chars = max(chars // 2, chars - len(group_line) - 1)
    # 放不下时：先给每个主题的名字留位置（一个几个字），剩下的预算再按排序给前面的主题整行
    names_len = len(INDEX_NAMES_HEAD[lang]) + sum(len(t["name"]) + 1 for t in topics)
    full_room = chars if fits else max(int(chars * INDEX_FULL_MIN), chars - names_len)
    rest = []
    for t, line in rows:
        if len(body) < lines and used + len(line) + 1 <= full_room and not rest:
            body.append(line)
            used += len(line) + 1
        else:
            rest.append(t)
    # 放不下整行的：只列名字（和页名），一个主题几个字，两三百个主题也装得下
    named, shown = [], 0
    head = INDEX_NAMES_HEAD[lang]
    room = chars - used - len(head)
    for t in rest + extra:
        # 名字就是别名：拿它去 krouter_ask 正好锁到那一页（按标题列的页：标题查回这一页，标题先脱敏）
        item = t["name"] if "others" in t else redact(t["name"])
        if room - (len(item) + 1) < 0:
            break
        named.append(item)
        room -= len(item) + 1
    if named:
        body.append(head + ("、" if lang == "zh" else "; ").join(named))
    shown = len(body) - (1 if named else 0) + len(named)
    more = len(topics) + len(extra) - shown
    if group_line:
        body.append(group_line)
    # 正斜杠：Windows 上宿主的终端是 Git Bash，`C:\…` 里的反斜杠在那里不是路径分隔（#103）
    script = Path(__file__).resolve().with_name("route_knowledge.sh").as_posix()
    cmd = f"sh {shlex.quote(script)} search '<{'名字' if lang == 'zh' else 'name'}>'"
    tcmd = f"sh {shlex.quote(script)} topics '<{'组名' if lang == 'zh' else 'group'}>'"
    more_tpl = (INDEX_MORE_TOPICS if os.environ.get("KROUTER_TOPICS") == "1" else INDEX_MORE)[lang]
    tail = INDEX_TAIL[lang].format(cmd=cmd, vault=str(vault), more=more_tpl.format(n=more, tcmd=tcmd) if more else "")
    return "\n".join([INDEX_HEAD[lang], *body, tail])


def est_tokens(text: str) -> int:
    """Upper-end estimate used by the benches (no tokenizer downloaded): one per CJK character, one per three others."""
    cjk = len(re.findall(r"[\u3400-\u9fff]", text))
    return cjk + (len(text) - cjk + 2) // 3


def main() -> int:
    parser = argparse.ArgumentParser(description="Compile KRouter L0 下意识 index")
    parser.add_argument("--vault", required=True)
    parser.add_argument("--map", default="")
    parser.add_argument("--out", default="")
    parser.add_argument("--today", default="")
    parser.add_argument("--index", action="store_true", help="print the session-start standing index instead")
    args = parser.parse_args()
    today = date.fromisoformat(args.today) if args.today else None
    if args.index:
        text = standing_index(Path(args.vault), today)
        print(text)
        print(f"({len(text)} characters, about {est_tokens(text)} tokens)", file=sys.stderr)
        return 0
    dest = compile_vault(
        Path(args.vault),
        Path(args.map) if args.map else None,
        Path(args.out) if args.out else None,
        today=today,
    )
    print(dest)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
