#!/usr/bin/env python3
"""Read-time zero-LLM Two-Hop Entity Bridge & Chronological Timeline Expansion (`multihop.py`).

Targets multi-hop causal chains (`Session A -> bridging entity B -> Session C`) and chronological
event ordering without spending write-time LLM tokens or touching short-rule refusal precision:

- Zero overhead on short-rule vaults (`< 1,200` bytes) and confident single-hop hits (`heldout3`,
  `entity_isolation` remain 100% untouched).
- Triggered only on long-session / multi-page vaults when either:
  1. `KRouter-Gate-2B` soft-downgraded to `related` (no single-snippet answer), OR
  2. The query explicitly asks for multi-hop, causal, preference/generalization, or timeline ordering.
- Extracts high-IDF bridging entities from query-focused windows of Hop-1 top pages (entities absent
  from the original query), runs one sub-10ms local FTS5 hop, and merges unique active bridge pages.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from pathlib import Path

_MULTIHOP_QUERY_RE = re.compile(
    r"(?:\b(?:affect|affected|influence|influenced|impact|led to|lead to|because|why did|how did|"
    r"both|between|compare|compared|based on|recommend|suggest|advice|prefer|preference|would .* enjoy|"
    r"might .* (?:like|enjoy|try|explore)|order|chronological|timeline|sequence|"
    r"evolved|evolution|changed over time|all the|every .* mentioned|list all)\b|"
    r"(?:如何影响|为什么会|导致|同时|比较|对比|基于|推荐|建议|偏好|时间线|顺序|先后|演变|列出所有))",
    re.I,
)

_TIMELINE_QUERY_RE = re.compile(
    r"(?:\b(?:order|chronological|timeline|sequence|evolved|evolution|progression)\b|"
    r"(?:时间线|顺序|先后|演变|过程))",
    re.I,
)

_PREF_QUERY_RE = re.compile(
    r"(?:\b(?:recommend|suggest|advice|prefer|preference|favorite|favourite|allergy|diet|hobby|hobbies|"
    r"would .* (?:like|enjoy|choose|pick|prefer)|might .* (?:like|enjoy|try|explore)|suit|suitable)\b|"
    r"(?:推荐|建议|偏好|喜欢|不喜欢|忌口|过敏|习惯|适合))",
    re.I,
)

# Multi-word capitalized proper phrases (e.g. "Huaxin Consulting", "Golden Retriever", "Albi B&B")
_EN_PROPER_PHRASE = re.compile(r"\b([A-Z][a-zA-Z0-9&'\-]{1,22}(?:\s+[A-Z][a-zA-Z0-9&'\-]{1,22}){1,3})\b")
# Single distinctive capitalized proper noun (inside sentence, len >= 4)
_EN_PROPER_SINGLE = re.compile(r"(?<=[a-z,;:\s])([A-Z][a-z]{3,20})\b")
# Chinese quoted/bracketed entities or wikilinks
_ZH_QUOTED = re.compile(r"(?:《([^》]{2,16})》|「([^」]{2,16})」|『([^』]{2,16})』|\[\[([^\]|#]{2,24})\]\])")

_EN_STOP_PROPER = frozenset({
    "User", "Assistant", "Human", "System", "Session", "Date", "Memory", "Notes", "Note",
    "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday",
    "January", "February", "March", "April", "May", "June", "July", "August",
    "September", "October", "November", "December", "Today", "Tomorrow", "Yesterday",
    "Sure", "Yes", "No", "Okay", "Well", "Great", "Thanks", "Thank", "Hello", "Hey",
    "What", "When", "Where", "Which", "Who", "Why", "How", "That", "This", "There",
    "Here", "Also", "Just", "Really", "Very", "Maybe", "Perhaps", "Actually", "However",
    "Summary", "Overview", "Context", "Question", "Answer", "Details", "Update", "Active",
})


def enabled() -> bool:
    return os.environ.get("KROUTER_MULTIHOP", "1").strip().lower() not in ("0", "off", "false", "no")


def is_multihop_query(query: str) -> bool:
    return bool(_MULTIHOP_QUERY_RE.search(query or ""))


def is_timeline_query(query: str) -> bool:
    return bool(_TIMELINE_QUERY_RE.search(query or ""))


def is_preference_query(query: str) -> bool:
    return bool(_PREF_QUERY_RE.search(query or ""))


def extract_bridge_entities(
    passages: list[str],
    query: str,
    *,
    max_entities: int = 5,
) -> list[str]:
    """Extract high-salience bridging entities present in Hop-1 passages but absent from `query`."""
    q_low = (query or "").lower()
    q_words = set(re.findall(r"[a-z0-9]{3,}|[\u4e00-\u9fff]{2,}", q_low))
    counts: Counter[str] = Counter()

    for text in passages:
        if not text:
            continue
        # 1. Multi-word English proper phrases (highest precision)
        for m in _EN_PROPER_PHRASE.finditer(text):
            phrase = m.group(1).strip()
            parts = phrase.split()
            if all(p in _EN_STOP_PROPER for p in parts):
                continue
            low = phrase.lower()
            if low in q_low:
                continue
            if all(p.lower() in q_words for p in parts if len(p) >= 3):
                continue
            counts[phrase] += 3

        # 2. Mid-sentence single capitalized proper nouns
        for m in _EN_PROPER_SINGLE.finditer(text):
            w = m.group(1)
            if w in _EN_STOP_PROPER or w.lower() in q_words:
                continue
            counts[w] += 1

        # 3. Bracketed / wikilinked entities (zh or en)
        for m in _ZH_QUOTED.finditer(text):
            ent = next((g for g in m.groups() if g), "").strip()
            if ent and ent.lower() not in q_low and len(ent) >= 2:
                counts[ent] += 4

    # Deduplicate substrings (prefer longer phrase over single word contained in it)
    ranked = [ent for ent, _ in counts.most_common(max_entities * 4)]
    selected: list[str] = []
    for ent in ranked:
        el = ent.lower()
        if any(el in s.lower() or s.lower() in el for s in selected):
            continue
        selected.append(ent)
        if len(selected) >= max_entities:
            break
    return selected


def _window_around_query(body: str, query: str, window_chars: int = 1600) -> str:
    """Return top-2 query-relevant windows of a long session page for entity extraction."""
    if len(body) <= window_chars:
        return body
    terms = [t.lower() for t in re.findall(r"[A-Za-z0-9]{3,}|[\u4e00-\u9fff]{2,}", query or "")]
    if not terms:
        return body[:window_chars]
    low = body.lower()
    step = 400
    scored: list[tuple[float, int]] = []
    for pos in range(0, max(1, len(body) - window_chars + 1), step):
        seg = low[pos:pos + window_chars]
        uniq = sum(1 for t in set(terms) if t in seg)
        if uniq:
            scored.append((uniq * 3.0 + sum(min(3, seg.count(t)) for t in set(terms)) * 0.5, pos))
    if not scored:
        return body[:window_chars]
    scored.sort(reverse=True)
    p1 = scored[0][1]
    out = [body[p1:p1 + window_chars]]
    for _, p2 in scored[1:]:
        if abs(p2 - p1) >= window_chars:
            out.append(body[p2:p2 + window_chars])
            break
    return "\n".join(out)


def expand_two_hop(
    vault: Path,
    query: str,
    seed_hits: list[dict],
    *,
    scope: str = "",
    max_extra: int = 3,
    max_seeds: int = 3,
) -> list[dict]:
    """Run one sub-10ms local FTS5 second hop using bridging entities from `seed_hits`.

    Returns up to `max_extra` new active candidate hit dicts not already in `seed_hits`.
    """
    if not enabled() or not seed_hits or max_extra <= 0:
        return []
    import local_gate as lg
    import recall_index as ri
    import rerank

    seen = {h.get("rel") for h in seed_hits if h.get("rel")}
    windows: list[str] = []
    for h in seed_hits[:max_seeds]:
        rel = h.get("rel") or ""
        target = lg._safe_vault_file(vault, rel)
        if target is None:
            continue
        try:
            raw = target.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        _, body = ri.split_frontmatter(raw)
        windows.append(_window_around_query(body, query))

    entities = extract_bridge_entities(windows, query, max_entities=5)
    if not entities:
        return []

    # Query top bridging entities together (and top-2 individually if needed) via fast local FTS5
    extra_scores: dict[str, tuple[float, dict]] = {}
    hop_queries = [" ".join(entities[:4])] + entities[:2]
    with rerank.limits(off=True):
        for hq in hop_queries:
            try:
                r2 = ri.recall(vault, hq, scope, limit=6, refresh_first=False, gate=False, assoc=False)
            except Exception:  # noqa: BLE001
                continue
            for item in (r2.get("hits") or ()):
                rel = item.get("rel")
                if not rel or rel in seen:
                    continue
                if str(item.get("status") or "").lower() in ("superseded", "dead", "archived", "deprecated"):
                    continue
                if lg._safe_vault_file(vault, rel) is None:
                    continue
                sc = float(item.get("score") or 0.0)
                prev = extra_scores.get(rel)
                if prev is None or sc > prev[0]:
                    extra_scores[rel] = (sc, {**item, "via_multihop": True})

    ranked = [h for _, h in sorted(extra_scores.values(), key=lambda x: -x[0])]
    return ranked[:max_extra]


def sort_chronologically(vault: Path, hits: list[dict]) -> list[dict]:
    """Order session pages chronologically when a query asks for timeline/event order."""
    import local_gate as lg
    import rerank

    def _key(item: dict) -> tuple[str, str]:
        rel = item.get("rel") or ""
        target = lg._safe_vault_file(vault, rel)
        pdate = ""
        if target is not None:
            try:
                raw = target.read_text(encoding="utf-8", errors="replace")[:1500]
                pdate = rerank.page_date(rel, raw) or ""
            except OSError:
                pdate = ""
        return (pdate or "9999-99-99", rel)

    return sorted(hits, key=_key)
