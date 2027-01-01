#!/usr/bin/env python3
"""Windows-safe twin of route_knowledge.sh. Same routes, same receipt keys."""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import zones
from krouter_home import vault_path
from krouter_redact import redact
from canonical_lookup import (
    map_for,
    load_rows,
    lookup,
    parse_frontmatter,
    query_conflict,
    suggestions,
)

HERE = Path(__file__).resolve().parent
ALLOWED = {
    "status",
    "preference",
    "correction",
    "memory",
    "project",
    "search",
    "suggest",
}
STATUS_FIELDS = (
    "snapshot_at",
    "verified_at",
    "routing_correction_recorded_at",
    "runtime_observed_at",
    "task_runtime_permission_status",
    "daily_automation_cron_status",
    "daily_automation_document_sync_status",
    "daily_automation_sync_reproducibility_status",
    "semantic_retrieval_status",
    "semantic_answers",
    "historical_canonical_source_precision",
    "current_canonical_routing_status",
    "canonical_routing_map_status",
    "canonical_routing_baseline_cases",
    "canonical_routing_baseline_aliases",
    "canonical_routing_increment_cases",
    "canonical_routing_increment_aliases",
    "canonical_routing_cases",
    "canonical_routing_aliases",
    "canonical_routing_verified_at",
    "semantic_retrieval_rerun_status",
    "knowledge_route_receipt_status",
    "obsidian_app_version",
    "unresolved_links_status",
    "overall_execution_gate",
    "status",
    "updated",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def emit_receipt(source: Path, retrieval_status: str, route: str, query: str, vault: Path, map_path: Path) -> None:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print("receipt_version: knowledge-route-v2")
    print(f"observed_at: {now}")
    print(f"requested_route: {route}")
    print(f"query: {query}")
    print(f"retrieval_status: {retrieval_status}")
    print(f"source: {source}")
    if source.is_file():
        meta = parse_frontmatter(source)
        if meta.get("status"):
            print(f"source_status: {meta['status']}")
        if meta.get("verified_at"):
            print(f"source_verified_at: {meta['verified_at']}")
        print(f"source_sha256: {sha256_file(source)}")
    if map_path.is_file():
        print(f"canonical_map: {map_path}")
        print(f"canonical_map_sha256: {sha256_file(map_path)}")
    l0 = zones.path(vault, "90 系统文件/自动化/下意识.md")
    if l0.is_file():
        print(f"subconscious: {l0}")
        print(f"subconscious_sha256: {sha256_file(l0)}")
        rows = sum(1 for line in l0.read_text(encoding="utf-8", errors="replace").splitlines() if line.startswith("Q") and line[1:2].isdigit())
        print(f"subconscious_rows: {rows}")
    else:
        print("subconscious: missing")


def emit_daily_seal(health: Path) -> None:
    """Seal date lives only on the health page. Do not copy it onto Agent第二大脑."""
    if not health.is_file():
        print("daily_seal: missing")
        return
    sealed = "missing"
    pending = ""
    through = ""
    for raw in health.read_text(encoding="utf-8", errors="replace").splitlines():
        if raw.startswith("- 最近已封："):
            mark = raw.split("`", 2)
            sealed = mark[1] if len(mark) >= 2 else "none"
        elif raw.startswith("- 待总结"):
            parts = raw.split("`")
            if len(parts) >= 2:
                pending = parts[1]
            found = re.search(r"\d{4}-\d{2}-\d{2}", raw)
            if found:
                through = found.group(0)
    print(f"daily_seal_source: {health}")
    print(f"daily_seal: {sealed}")
    if through:
        print(f"daily_seal_through: {through}")
    if pending:
        print(f"daily_seal_pending: {pending}")


def emit_backup() -> None:
    """One line on the off-machine backup; a host_action when one is set up but not working (or the passphrase lives
    only on this machine). Nothing at all when no backup folder is set."""
    try:
        from backup import status as backup_status

        st = backup_status()
    except Exception:  # noqa: BLE001 - 备份状态读不到不影响查询
        return
    if st.get("backup") != "on":
        return
    print(f"backup: last good {st.get('last_good') or 'never'}; {st.get('archives', 0)} archives in {st.get('dir')}")
    if st.get("host_action"):
        print(f"host_action: Backup: {st['host_action']}.")


def emit_host_action(health: Path, vault: Path | None = None) -> None:
    if not health.is_file():
        return
    key_page = zones.real(vault, "90 系统文件/自动化/自进化钥匙.md")
    report = zones.real(vault, "90 系统文件/自动化/夜间维护.md")
    meta = parse_frontmatter(health)
    lamp = meta.get("lamp") or "unset"
    key = meta.get("self_evolution_key") or "missing"
    writer = meta.get("krouter_writer") or "missing"
    print(f"health: {health}")
    print(f"lamp: {lamp}")
    print(f"self_evolution_key: {key}")
    print(f"krouter_writer: {writer}")
    if key != "present" or writer != "present":
        print(
            "host_action: Distill needs a callable model. Paste *_API_KEY on "
            f"{key_page} (flagship is auto-locked), or log in "
            "grok / claude (your subscription; Codex reads the whole account, so it needs KROUTER_ALLOW_CODEX=1); "
            "other CLIs (opencode, kimi, …) run unconfined and are used only with KROUTER_ALLOW_UNCONFINED=1 in the "
            "keys file. " + ("Timer already on. " if lamp == "running" else "No nightly job is installed. ") +
            "Do not print secrets."
        )
    nightly = meta.get("nightly") or ""
    if nightly:
        at = meta.get("nightly_at") or ""
        print(f"nightly: {nightly}")
        print(f"nightly_at: {at}")
        stale = False
        try:
            stale = lamp == "running" and (datetime.now() - datetime.fromisoformat(at)).days >= 3
        except ValueError:
            pass
        if nightly in {"skipped", "failed"} or stale:
            why = "has not run for 3+ days" if stale and nightly not in {"skipped", "failed"} else nightly
            print(f"host_action: Nightly upkeep {why}; see {report} for each step's reason. "
                  "Model steps need the writer's lane (a *_API_KEY, or a logged-in grok / Codex / claude / …).")


def emit_suggestions(query: str, vault: Path, map_path: Path) -> None:
    if not query or not map_path.is_file():
        return
    rows = load_rows(map_path)
    conflict = query_conflict(query, rows, vault=vault)
    if conflict:
        left_id, left_alias, left_source, left_score = conflict["left"]
        right_id, right_alias, right_source, right_score = conflict["right"]
        print("conflict: yes")
        print(f"conflict_kind: {conflict['kind']}")
        print(f"conflict_left: {left_id}|{left_alias}|{left_source}|{left_score}")
        print(f"conflict_right: {right_id}|{right_alias}|{right_source}|{right_score}")
        print(f"host_prompt: {conflict['host_prompt']}")
    else:
        print("conflict: no")
    hits = suggestions(query, rows, 5, vault=vault)
    if not hits:
        return
    print("canonical_match: false")
    print("suggestions:")
    for score, case_id, alias, source in hits:
        if (vault / source).is_file():
            print(f"- {case_id} alias={alias} source={source} score={score}")


def how_for(vault: Path, case_id: str, anchor: str) -> tuple[str, bool]:
    l0 = zones.path(vault, "90 系统文件/自动化/下意识.md")
    if not l0.is_file():
        return anchor, False
    for line in l0.read_text(encoding="utf-8", errors="replace").splitlines():
        parts = line.split("|")
        if parts and parts[0] == case_id and len(parts) >= 4:
            flag = parts[4].strip() if len(parts) > 4 else ""
            return parts[3], flag == "yes"
    return anchor, False



def log_query(route: str, query: str, status: str, top: str = "", confidence: str = "",
              pages: list[str] | None = None) -> None:
    """One JSONL line per routed query, outside the vault. Feeds nightly trigger learning and, with `pages` (the
    direct hits shown, never the associated ones), the nightly co-citation step. Never fails the route."""
    if not query or os.environ.get("KROUTER_NO_QUERY_LOG") == "1":
        return
    try:
        import json

        base = Path(os.environ.get("KROUTER_STATE_DIR") or Path.home() / ".local" / "state" / "krouter")
        base.mkdir(parents=True, exist_ok=True)
        row = {"ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "route": route, "q": redact(query),
               "status": status, "top": top, "confidence": confidence}
        if pages:
            row["pages"] = pages
        with (base / "queries.jsonl").open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    except OSError:
        pass

def canonical_lookup(query: str, vault: Path, map_path: Path, route: str) -> bool:
    if not query or not map_path.is_file():
        return False
    rows = load_rows(map_path)
    hit = lookup(query, rows, vault=vault)
    if hit is None:
        return False
    case_id, relative, anchor = hit
    source = vault / relative
    if not source.is_file():
        print(f"Canonical source missing: {source}", file=sys.stderr)
        return False
    try:
        import recall_index as _ri

        print(_ri.state_line(vault, None, query, locked=True))  # 别名锁命中：记忆里有直接依据
    except Exception:  # noqa: BLE001
        pass
    emit_receipt(source, "canonical-match", route, query, vault, map_path)
    log_query(route, query, "canonical-match", relative, "lock")
    print("route: canonical")
    print(f"canonical_id: {case_id}")
    print(f"canonical_source: {source}")
    print("canonical_match: true")
    how, correction_first = how_for(vault, case_id, anchor)
    if correction_first:
        print("correction_first: yes")
    print(f"how: {how}")
    print("open_page: only if how does not close the question")
    return True


LITERAL_FULL_SCAN = 400  # 候选页比这还多：直接扫整个范围，比把几百个路径交给 rg 省事


def literal_candidates(needle: str, scope: Path, vault: Path) -> list[str] | None:
    """The pages that can hold `needle` word for word, read from the full-text index instead of every file: a page
    holds the needle only if its title or body holds every word strictly inside it (Chinese two-character pairs, and
    Latin words other than a first or last one the page may continue, `ploy` in `deploy`), or its frontmatter holds
    the needle as written.
    The index covers what ranked recall covers (no `Clippings`, `迁移备份`, `node_modules` or dot folders).
    None: nothing to narrow by (a single word, a single file) or no index: read every file in scope as before."""
    if not scope.is_dir():
        return None
    try:
        import sqlite3
        import unicodedata

        import recall_index as ri
    except Exception:  # noqa: BLE001
        return None
    norm = unicodedata.normalize("NFKC", needle).lower().strip()
    words = [m.group(0) for m in ri.LATIN_RE.finditer(norm) if m.start() > 0 and m.end() < len(norm)
             and len(m.group(0)) >= 2]
    pairs = [run[i:i + 2] for run in ri.CJK_RE.findall(norm) if len(run) >= 2 for i in range(len(run) - 1)]
    inner = list(dict.fromkeys(words + pairs))
    db = ri.cache_path(vault)
    if not inner or not db.is_file():
        return None
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True, timeout=60)
        match = "{title triggers body} : (" + " AND ".join('"' + t.replace('"', "") + '"' for t in inner) + ")"
        rels = {r[0] for r in con.execute("SELECT rel FROM docs WHERE docs MATCH ?", (match,))}
        # frontmatter 不进全文索引：另存的原文里按子串找（和 rg -i 一样不分大小写）
        rels |= {r[0] for r in con.execute("SELECT rel FROM fm WHERE instr(text, ?) > 0", (needle.strip().lower(),))}
        con.close()
    except sqlite3.Error:
        return None
    base = "" if scope == vault else scope.relative_to(vault).as_posix().rstrip("/") + "/"
    return sorted(str(vault / rel) for rel in rels if rel.startswith(base))


_KB_SEEN: dict[str, bool] = {}


def _in_kb(vault: Path, line: str, hit) -> bool:
    """Whether a literal-search output line comes from a knowledge-base page (kb.py)."""
    m = hit.match(line)
    if not m:
        return False
    full = m.group(1)
    if full not in _KB_SEEN:
        import kb

        base = str(vault).rstrip("/\\") + os.sep
        rel = full[len(base):].replace(os.sep, "/") if full.startswith(base) else ""
        _KB_SEEN[full] = bool(rel) and bool(kb.reason(vault, rel))
    return _KB_SEEN[full]


def md_search(needle: str, scope: Path, max_per_file: int = 4, max_lines: int = 24, vault: Path | None = None,
              skip: list[str] | tuple = ()) -> None:
    rg = shutil.which("rg")
    # 先用索引挑出可能原样含这句话的页，只读这几页：五万页的库里，答不上来的问题不再把每个文件读一遍
    cand = literal_candidates(needle, scope, vault) if vault is not None else None
    if cand is not None and len(cand) > LITERAL_FULL_SCAN:
        cand = None
    if cand == []:
        lines: list[str] = []
    elif rg:
        proc = subprocess.run(
            [
                rg,
                "-H",  # 只交一个候选文件时 rg 默认不打文件名；输出要和扫整个目录时一样
                "-L",
                "-F",
                "-n",
                "-i",
                "-C",
                "1",
                "-m",
                str(max_per_file),
                "--glob",
                "*.md",
                "--glob",
                "!Clippings/**",
                "--",
                needle,
                *(cand if cand is not None else [str(scope)]),
            ],
            capture_output=True,
            text=True,
            stdin=subprocess.DEVNULL,  # 常驻进程里 stdin 是请求通道，不能让 rg 接过去
        )
        lines = (proc.stdout or "").splitlines()
    else:
        lines = []
        needle_l = needle.lower()
        paths = [Path(c) for c in cand] if cand is not None else [scope] if scope.is_file() else list(scope.rglob("*.md"))
        for path in paths:
            if "Clippings" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            hits = 0
            body = text.splitlines()
            for idx, line in enumerate(body):
                if needle_l not in line.lower():
                    continue
                hits += 1
                start = max(0, idx - 1)
                end = min(len(body), idx + 2)
                for j in range(start, end):
                    lines.append(f"{path}:{j + 1}:{body[j]}")
                if hits >= max_per_file:
                    break
    from krouter_redact import is_secret_page

    hit = re.compile(r"^(.*?\.md)[:-]\d+[:-]")
    lines = [ln for ln in lines if not ((m := hit.match(ln)) and is_secret_page(m.group(1).rsplit("/", 1)[-1]))]
    if vault is not None:  # 经验卡只走建议通路，字面搜索也不把它当事实打出来
        cards = str(zones.path(vault, "02 经验与方法/经验卡")) + os.sep
        import recall_index

        skills = str(vault / recall_index.skills_rel(vault)) + os.sep  # 技能同理（skills.py）
        lines = [ln for ln in lines if not ln.startswith((cards, skills))]
        if skip:  # 召回判成「只对上你以前的提问」的会话摘录：字面搜索也不再把那句提问当结果打出来
            drop = tuple(str(vault / r) for r in skip)
            lines = [ln for ln in lines if not ln.startswith(drop)]
        lines = [ln for ln in lines if not _in_kb(vault, ln, hit)]  # 知识库的页只在 knowledge_base 那一块里出现
    for i, line in enumerate(lines):
        if i >= max_lines:
            print("[truncated after 24 lines]")
            return
        print(redact(line))  # 字面搜索打出来的原文行也不能带出密钥；机密页的行整行不出


def print_recall(res: dict, vault: Path, lines: int, query: str = "") -> None:
    from recall_index import PARTIAL_NOTE, print_extras, print_kb, unseen_note

    print(f"recall_confidence: {res.get('confidence', 'none')}")
    print(f"recall_margin: {res.get('margin', 0)}")
    print(f"recall_strong_terms: {res.get('strong', 0)}")
    if res.get("partial"):
        print(PARTIAL_NOTE)
    if query and (note := unseen_note(vault, res, query)):
        print(note)
    print_extras(res, "conflict")
    print("recall:")
    _print_hits(res["hits"], res, vault, lines, query)
    print_extras(res, "assoc")
    if res.get("more"):
        print("more: further direct hits for a question that adds up or lists (after the pages above)")
        _print_hits(res["more"], res, vault, lines, query)
    print_kb(vault, res, query)


def _print_hits(hits: list[dict], res: dict, vault: Path, lines: int, query: str = "") -> None:
    from recall_index import DEAD_STATUS, best_lines, include_history, is_history_query

    show_history = is_history_query(query) or include_history()
    for h in hits:
        flag = f" status={h['status']}" if h["status"] else ""
        flag += f" conflict={h['conflict']}" if h.get("conflict") else ""
        print(f"- {h['rel']} tier={h['tier']}{flag} score={h['score']}")
        is_dead = h.get("tier") == "dead" or str(h.get("status") or "").lower() in DEAD_STATUS
        if is_dead and not show_history:
            print("  [superseded — body hidden; ask about history or set KROUTER_INCLUDE_HISTORY=1 to inspect]")
            continue
        if h.get("answer"):
            print(f"  answer (generated): {redact(h['answer'])}")
        if h["how"]:
            print(f"  how: {h['how']}")
        ev = h.get("ev") or {}
        span = (ev["l0"], ev["l1"]) if ev.get("l0") and ev.get("pc", 0) > 0 else None
        for i, (ln, text) in enumerate(best_lines(vault / h["rel"], res["query_tokens"], lines, span)):
            # 段落证据：最好的那一段是哪几行（只标在第一行上，回执不加行）
            where = f" (passage L{span[0]}-L{span[1]})" if i == 0 and span and span[1] > span[0] else ""
            print(f"  L{ln}{where}: {text}")


def bounded_search(scope: Path, vault: Path, map_path: Path, route: str, query: str) -> None:
    rel = "" if scope == vault else scope.relative_to(vault).as_posix()
    res = None
    judged = None
    # v4.0 single-tier offline architecture: when `KRouter-Gate-2B` is online, run it directly
    # (1 recall + 1 semantic + 1 Gate-2B pass instead of calling recall() twice).
    try:
        import local_gate

        if local_gate.gate_2b_available():
            judged = local_gate.decide(vault, query, rel)
    except Exception:  # noqa: BLE001
        judged = None

    if judged is None:
        try:
            from recall_index import recall

            res = recall(vault, query, rel)
        except Exception:  # 召回缓存不可用时退回字面检索
            res = None
        try:  # 显式开启 KROUTER_ASK_JUDGE=1 时兼容旧单测/自定义裁判
            import ask_reader

            judged = ask_reader.decide(vault, query)
        except Exception:  # noqa: BLE001
            judged = None
        if judged is None and os.environ.get("KROUTER_LEGACY_CLOUD_GATE", "").strip().lower() in ("1", "true", "on"):
            try:  # v4.0 已移除云端第三档默认接入，仅显式 KROUTER_LEGACY_CLOUD_GATE=1 时兼容历史基准脚本
                import decision_gate

                judged = decision_gate.decide(vault, query)
            except Exception:  # noqa: BLE001
                judged = None
        if judged is None:
            try:  # 本地离线门控（KRouter-Gate-2B / 兼容旧 ONNX）
                import local_gate

                judged = local_gate.decide(vault, query, rel, precomputed_res=res)
            except Exception:  # noqa: BLE001
                judged = None

    widened = False
    wide = None
    if judged is not None:
        res = judged
    if judged is None and (res is None or not res["hits"] or res.get("confidence") == "none") and scope != vault:
        # 路由范围（单个偏好/纠错页、01 项目）里没有答案：扩到全库，规则页优先，并如实标出
        try:
            from recall_index import recall

            wide = recall(vault, query, "")
            if wide["hits"] and wide.get("confidence") != "none":
                res, widened = wide, True
        except Exception:
            pass
    if res is not None and not res.get("kb") and wide and wide.get("kb"):
        res = {**res, "kb": wide["kb"], "kb_confidence": wide.get("kb_confidence")}  # 记忆里没有：资料从全库找
    try:
        import recall_index as _ri
    except Exception:  # noqa: BLE001 - 召回不可用：照老办法只做字面检索
        _ri = None
    strict = _ri is not None and _ri.strict_on(vault)
    # 严格模式：只有直接依据算答案；「只有相关的页」按记忆里没有交给宿主，相关页折成一行
    folded = strict and _ri.answer_state(res) == "related"
    if res and res["hits"] and res.get("confidence") != "none" and not folded:
        print(_ri.state_line(vault, res, query))
        if res.get("judge_note"):
            print(res["judge_note"])
        emit_receipt(scope, "ranked-recall-complete", route, query, vault, map_path)
        log_query(route, query, "ranked-recall-complete" + ("+widened" if widened else ""), res["hits"][0]["rel"],
                  res.get("confidence", ""), [h["rel"] for h in res["hits"][:3]])
        emit_suggestions(query, vault, map_path)
        print(f"route: {route}")
        print(f"scope: {scope}")
        if widened:
            print("scope_widened: vault (the route scope had no page covering this question)")
        print_recall(res, vault, 4 if (scope.is_file() and not widened) else 1, query)
        print("open_page: only the top recall hit, and only if its how does not close the question")
        _host_block(vault, query, res)
        return
    host_lines = _host_block_lines(vault, query, res, strict=strict, kb_only=(_ri is not None and _ri.kb_only(res)))
    host_review = bool(host_lines) and not folded
    if _ri is not None:
        # 记忆里没有（只有知识库对得上时这一行这样说）；严格模式下「只有相关的页」也走这里；
        # 非严格且词法门槛交由下方 host_judge 复核时，首行用 related 避免「上面喊 none、下面贴段落」的自相矛盾
        print(_ri.state_line(vault, res, query, strict=strict, host_review=host_review))
        if res and res.get("judge_note"):
            print(res["judge_note"])
    emit_receipt(scope, "bounded-literal-search-complete", route, query, vault, map_path)
    log_query(route, query, "bounded-literal-search-complete")
    emit_suggestions(query, vault, map_path)
    print(f"route: {route}")
    print(f"scope: {scope}")
    if res is not None:
        if res.get("asked"):
            print(_ri.ASKED_NOTE.format(pages=", ".join(res["asked"][:2])))
        if host_review:
            print("recall: none (lexical gate deferred to host_judge below; follow host_judge instead of refusing outright)")
        else:
            print("recall: none (no page covers enough of the question; do not guess)")
        if os.environ.get("KROUTER_NEAREST") == "1" and not folded:
            print_nearest(vault, query)
        if folded:
            print(_ri.RELATED_PAGES[_ri._note_lang(vault, query)].format(pages="; ".join(_ri.page_list(res))))
        _ri.print_kb(vault, res, query, 2)
    if folded:
        return  # 相关页已经点名，不再把字面检索的原文行或 host_judge 段落打出来
    for line in host_lines:
        print(line)
    # 索引这次没用上（recall 抛了错）就别拿它挑候选页：它可能缺页或过期，整个范围照老办法扫
    md_search(query, scope, vault=vault if res is not None else None, skip=(res or {}).get("asked") or [])


def _host_block_lines(vault: Path, query: str, res: dict | None, strict: bool = False,
                      kb_only: bool = False) -> list[str]:
    """`KROUTER_ASK_HOST` (on by default): the first pages with their closest passages, for the host to decide from;
    omitted in strict mode, for knowledge-base-only hits, or when `KROUTER_ASK_JUDGE`/Decision Gate already decided."""
    if strict or kb_only or (res and res.get("judged") in ("picked", "none")):
        return []
    try:
        import ask_reader

        return list(ask_reader.host_block(vault, query))
    except Exception:  # noqa: BLE001
        return []


def _host_block(vault: Path, query: str, res: dict | None) -> None:
    for line in _host_block_lines(vault, query, res):
        print(line)


NEAREST_MAX = 5
NEAREST_HEAD = {
    "en": "nearest_pages: (the memory did not match this wording; these are only the nearest titles, not answers. Read "
          "one only if its title fits what was asked; otherwise tell the user the memory does not have it)",
    "zh": "nearest_pages:（记忆里没有对上这句话的说法；下面只是最接近的几页的标题，不是答案。标题和问的事对得上才去读那一页，"
          "否则告诉用户记忆里没有）",
}


def print_nearest(vault: Path, query: str) -> None:
    """`KROUTER_NEAREST=1` (set 48): after a refusal, up to NEAREST_MAX page titles from the same ranking with the gate
    off, for a host model to choose from. Pages in force only (a replaced page stands for its successor), no log pages,
    no knowledge-base pages; titles and paths, no content. The refusal itself is unchanged."""
    try:
        from datetime import date

        import recall_index as ri
        import recollect

        res = ri.recall(vault, query, refresh_first=False, gate=False, assoc=False, conflict=False, limit=20)
        today, rows = date.today(), []
        for h in (res or {}).get("hits") or []:
            if h.get("tier") == "log":
                continue
            cur = recollect.current(vault, zones.real(vault, h["rel"]), today)
            if cur is None or cur[0] in [r[1] for r in rows]:
                continue
            fm = (recollect.page(vault, cur[0]) or ({}, ""))[0]
            if (fm.get("type") or "").lower() in recollect.LOG_TYPES:
                continue
            rows.append((fm.get("title") or Path(cur[0]).stem, cur[0]))
            if len(rows) == NEAREST_MAX:
                break
        if rows:
            print(NEAREST_HEAD[ri._note_lang(vault, query)])
            for title, rel in rows:
                print(redact(f"- {title} [{rel}]"))
    except Exception:  # noqa: BLE001 - 附加信息：出错就不附，拒答照旧
        return


TOPICS_FLAT = 80     # 主题不超过这么多就整份列出
TOPICS_GROUP = 1000  # 一组最多列这么多个主题（一行一个：名字和页）


def topics(vault: Path, group: str) -> int:
    """`KROUTER_TOPICS=1` (set 48): what the alias table names, by folder, for a host whose session-start index could
    not hold them all. No argument: the groups and their counts (every topic when there are few). A group: its topics,
    name and page."""
    import compile_subconscious

    ts = compile_subconscious.index_topics(vault)
    groups: dict[str, list[dict]] = {}
    for t in ts:
        page = zones.real(vault, t["rel"])
        groups.setdefault(page.rsplit("/", 1)[0] if "/" in page else ".", []).append({**t, "page": page})
    group = group.strip().strip("/").strip()
    print(f"topics: {len(ts)} in {len(groups)} groups")
    if not ts:
        return 0
    if group:
        if group not in groups:
            print(f"no such group: {group}; groups: " + "; ".join(sorted(groups)))
            return 0
        rows = groups[group]
    elif len(ts) <= TOPICS_FLAT:
        rows = [t for g in sorted(groups) for t in groups[g]]
    else:
        for g in sorted(groups):
            names = "; ".join(t["name"] for t in groups[g][:3])
            print(redact(f"- {g}/ ({len(groups[g])} topics, e.g. {names})"))
        print("list a group's topics by passing its name")
        return 0
    for t in rows[:TOPICS_GROUP]:
        print(redact(f"- {t['name']} [{t['page']}]"))
    if len(rows) > TOPICS_GROUP:
        print(f"{len(rows) - TOPICS_GROUP} more in this group are not listed")
    print("ask for a topic by its name, or read its page")
    return 0


def main() -> int:
    if len(sys.argv) < 2:
        print(
            "usage: route_knowledge.py {status|preference|correction|memory|project|search|suggest} [literal query]",
            file=sys.stderr,
        )
        return 2
    route = sys.argv[1]
    query = sys.argv[2] if len(sys.argv) > 2 else ""
    vault_raw = vault_path()
    if not vault_raw:
        print("set KROUTER_VAULT to your memory folder (OBSIDIAN_VAULT also works), or run the one-line install, which "
              "records it", file=sys.stderr)
        return 2
    vault = Path(vault_raw)
    if not vault.is_dir():
        print(f"Vault not found: {vault}", file=sys.stderr)
        return 1
    if route == "topics" and os.environ.get("KROUTER_TOPICS") == "1":
        return topics(vault, query)
    if route not in ALLOWED:
        print(
            "usage: route_knowledge.py {status|preference|correction|memory|project|search|suggest} [literal query]",
            file=sys.stderr,
        )
        return 2
    map_path = map_for(vault)
    canonical = zones.path(vault, "Agent第二大脑.md")
    health = zones.path(vault, "90 系统文件/自动化/日更健康.md")
    scopes = {
        "preference": zones.path(vault, "02 经验与方法/Agent/用户偏好与工作约束.md"),
        "correction": zones.path(vault, "90 系统文件/Agent记忆/纠错与取代记录.md"),
        "memory": zones.path(vault, "90 系统文件/Agent记忆/可靠记忆索引.md"),
        "project": zones.path(vault, "01 项目"),
        "search": vault,
    }
    if route in scopes and query and canonical_lookup(query, vault, map_path, route):
        return 0
    if route == "status":
        emit_receipt(canonical, "requested-fields-returned", route, query, vault, map_path)
        print("route: status")
        print("evidence_scope: selected-frontmatter-fields")
        print(f"l0: how is on the lock receipt; do not ingest {Path(zones.real(vault, '90 系统文件/自动化/下意识.md')).name}")
        if canonical.is_file():
            meta = parse_frontmatter(canonical)
            for field in STATUS_FIELDS:
                if field in meta:
                    print(f"{field}: {meta[field]}")
        emit_daily_seal(health)
        emit_host_action(health, vault)
        emit_backup()
        return 0
    if route == "suggest":
        if not query:
            print(
                "usage: route_knowledge.py {status|preference|correction|memory|project|search|suggest} [literal query]",
                file=sys.stderr,
            )
            return 2
        emit_receipt(map_path, "alias-suggestions", route, query, vault, map_path)
        emit_suggestions(query, vault, map_path)
        return 0
    if route in scopes:
        if not query:
            print(
                "usage: route_knowledge.py {status|preference|correction|memory|project|search|suggest} [literal query]",
                file=sys.stderr,
            )
            return 2
        bounded_search(scopes[route], vault, map_path, route, query)
        return 0
    return 2


if __name__ == "__main__":
    import krouter_home

    krouter_home.reexec_with_extras(str(Path(__file__).resolve()), sys.argv[1:])
    sys.exit(main())
