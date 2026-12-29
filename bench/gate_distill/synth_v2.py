#!/usr/bin/env python3
"""v2 targeted hard-negative & multi-format dataset synthesizer for `krouter-gate-m3`.

Directly addresses every failure mode observed in v1's `dev3` and `paraphrase` diagnostics
(without ever touching `heldout3`):
  1. Cross-lingual hard negatives (`cross_neg_trap`, y=0): breaks the v1 shortcut where
     query-lang != passage-lang caused false positives.
  2. Near-entity swap hard negatives (`entity_swap_neg`, y=0): distinguishes valid synonym
     paraphrases (y=1) from sibling-entity swaps (e.g. Public API vs Internal Admin API,
     Backend rollout vs DB migration rollout, 3rd-party deps vs OS patches).
  3. Multi-paragraph technical/ops/office/research notes (200-550 chars, Markdown headings &
     bullets, ~40% without `[Date: ...]`) to close domain & format shift.
  4. Paraphrase + `[superseded]` negatives (`stale_para_neg`, y=0): ensures `[superseded]`
     pages are refused even under zero-overlap oral rephrasing and without `[Date:]`.

Each scenario yields 8 paired rows (3 positives + 5 hard negatives) sharing one `group_id`.
Resumable, concurrent, field-validated, and strictly gated afterwards by `leakage_guard.py`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

V2_DOMAINS = [
    # Technical / Engineering / Ops (distinct from heldout3/dev3 handbook topics)
    "Kubernetes 集群监控与告警静默规范",
    "CDN 缓存失效与静态资源回源策略",
    "iOS 与 Android 应用商店发版提审流程",
    "Figma 设计系统组件命名与发版规范",
    "数据仓库数仓分层与 ETL 调度命名",
    "GPU 训练集群作业排队与 Checkpoint 清理",
    "开源项目安全漏洞披露与 CVE 响应流程",
    "Redis 缓存键命名与热点 Key 保护规范",
    "CI 镜像仓库清理与多架构构建缓存规则",
    "实验室服务器 SSH 堡垒机与端口转发规范",
    # Office / Research / Creative / Domain-specific SOPs (long-form notes)
    "电商大促退换货与售后赔付分级规则",
    "临床/生物实验室试剂入库与温控台账",
    "播客与短视频多机位剪辑交付标准",
    "法务合同用印审批与电子签归档流程",
    "冷链仓库温湿度巡检与断电应急预案",
    "企业差旅机票舱位与涉外签证报销标准",
    # English Technical / Ops / Office / Research
    "Kubernetes cluster observability & alert silencing",
    "CDN cache invalidation & origin shield routing",
    "Mobile App Store & Play Console release tracks",
    "Design system Figma tokens & icon handoff",
    "Data warehouse ETL partitioning & backfill rules",
    "GPU training cluster quotas & checkpoint retention",
    "Open-source security advisories & disclosure SLA",
    "Redis keyspace naming & eviction tier policies",
    "E-commerce returns & damaged-parcel refund tiers",
    "Biotech wet-lab reagent storage & freezer logs",
    "Legal contract redlining & signature archival",
    "Cold-chain warehouse telemetry & generator drills",
    "Video studio color pipeline & LUT delivery specs",
    "Academic lab IRB compliance & dataset anonymization",
]

REQUIRED_KEYS = (
    "title", "active", "old",
    "direct_q", "paraphrase_q", "cross_q",
    "entity_swap_q", "cross_trap_q", "missing_dim_q",
)


def _load_gemini_key() -> str:
    for env_name in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        val = os.environ.get(env_name, "").strip()
        if val:
            return val
    kf = Path.home() / ".dsh-krouter-keys.env"
    if kf.is_file():
        for line in kf.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY") and v.strip():
                return v.strip().strip('"').strip("'")
    return ""


def fmt_passage(status: str, date: str, title: str, body: str, include_date: bool = True) -> str:
    if include_date and date:
        return f"[{status}] [Date: {date}] {title}: {body}"
    return f"[{status}] {title}: {body}"


def _existing_batches(path: Path) -> tuple[set[str], set[int]]:
    ids: set[str] = set()
    batches: set[int] = set()
    if not path.is_file():
        return ids, batches
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        rid = str(row.get("id", ""))
        if rid:
            ids.add(rid)
        gid = str(row.get("group_id", ""))
        if gid.startswith("V2-"):
            parts = gid.split("-")
            if len(parts) >= 2 and parts[1].isdigit():
                batches.add(int(parts[1]))
    return ids, batches


def synthesize_v2(
    target_scenarios: int,
    out_path: Path,
    model: str = "gemini-2.5-flash",
    concurrency: int = 8,
    per_call: int = 8,
) -> int:
    key = _load_gemini_key()
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY (env or ~/.dsh-krouter-keys.env)")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    existing_ids, done_batches = _existing_batches(out_path)
    n_calls = (target_scenarios + per_call - 1) // per_call
    pending = [b for b in range(n_calls) if b not in done_batches]
    if not pending:
        print(f"All {n_calls} V2 batches already present in {out_path}", flush=True)
        return 0

    lock = threading.Lock()
    stop_event = threading.Event()
    stats = {"added": 0, "done": 0, "failed": 0}
    t0 = time.monotonic()

    def run_batch(batch_i: int) -> None:
        if stop_event.is_set():
            return
        domain = V2_DOMAINS[batch_i % len(V2_DOMAINS)]
        sub_angle = batch_i // len(V2_DOMAINS) + 1
        is_zh = any("\u4e00" <= c <= "\u9fff" for c in domain)
        lang = "zh" if is_zh else "en"
        other_lang = "English" if is_zh else "Simplified Chinese"

        prompt = (
            f"Generate {per_call} realistic, distinct operational/technical/knowledge-base note scenarios "
            f"in the domain: '{domain}' (variation wave #{sub_angle} — invent completely unique concrete policies, "
            "component names, numbers, teams, and scenarios).\n"
            f"Primary language: {'Simplified Chinese' if is_zh else 'English'}.\n"
            "CRITICAL REQUIREMENTS:\n"
            "- Make `active` look like a real Markdown knowledge note (2 to 4 sentences or '# Title' + bullet points, "
            "concrete numbers/thresholds/rationale, ~120-350 chars — NOT a 1-line stub).\n"
            "- NEVER use these reserved benchmark topics: BigQuery analytics queries, read replica, Sentry P0/P1/P2 paging, "
            "WCAG screen reader, Public API rate limits, pnpm frozen lockfile, database restore drill every quarter, "
            "canary 5% backend rollout, SQLite WAL vs Postgres 16.\n"
            "- For each scenario return a JSON object with EXACT keys:\n"
            "  1. `title`: concise note title\n"
            "  2. `date`: YYYY-MM-DD in 2026\n"
            "  3. `active`: rich realistic active policy/note with specific facts and rationale\n"
            "  4. `old`: a clearly superseded older version of the same policy\n"
            "  5. `direct_q`: natural direct question clearly answered by `active`\n"
            "  6. `paraphrase_q`: natural everyday colloquial paraphrase using different wording (minimal keyword overlap) "
            "yet UNAMBIGUOUSLY answered by `active`\n"
            f"  7. `cross_q`: question written in {other_lang} that IS clearly answered by `active`\n"
            "  8. `entity_swap_q`: HARD UNANSWERABLE TRAP in the primary language that swaps the main subject/component to "
            "a closely related SIBLING entity NOT covered by `active` (e.g., if `active` covers CDN static assets, ask about "
            "WebSocket API proxy; if `active` covers iOS TestFlight, ask about Android APK signing; if `active` covers cold "
            "storage -20C freezer, ask about room-temp dry cabinet) — MUST NOT be answerable from `active`!\n"
            f"  9. `cross_trap_q`: HARD UNANSWERABLE TRAP written in {other_lang} that either swaps to a sibling entity or "
            "asks a specific fee/SLA/tool/contact NOT stated anywhere in `active`!\n"
            " 10. `missing_dim_q`: HARD UNANSWERABLE TRAP in the primary language about the SAME entity as `active`, asking "
            "a missing dimension (cost, owner, retention, escalation phone, hardware spec) NOT mentioned in `active`.\n"
            "Return ONLY a JSON array of objects."
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
        }).encode("utf-8")
        headers = {"Content-Type": "application/json", "x-goog-api-key": key}

        scenarios = None
        last_err: Exception | None = None
        for attempt in range(3):
            if stop_event.is_set():
                return
            try:
                req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=100) as r:
                    data = json.loads(r.read().decode("utf-8"))
                txt = data["candidates"][0]["content"]["parts"][0]["text"]
                parsed = json.loads(txt)
                if not isinstance(parsed, list) or not parsed:
                    raise ValueError("empty_or_non_list_json")
                scenarios = parsed
                break
            except urllib.error.HTTPError as exc:
                last_err = RuntimeError(f"HTTP_{exc.code}")
                if exc.code in (400, 401, 402, 403):
                    stop_event.set()
                    break
                time.sleep(min(10.0, 2.0 * (2 ** attempt)))
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                time.sleep(min(10.0, 1.5 * (2 ** attempt)))

        if scenarios is None:
            with lock:
                stats["failed"] += 1
                print(f"WARN batch {batch_i} ({domain}) failed: {last_err}", file=sys.stderr, flush=True)
            return

        valid: list[tuple[int, dict]] = []
        for j, sc in enumerate(scenarios):
            if isinstance(sc, dict) and all(isinstance(sc.get(k), str) and len(sc[k].strip()) >= 4 for k in REQUIRED_KEYS):
                valid.append((j, sc))

        batch_rows: list[dict] = []
        for pos, (j, sc) in enumerate(valid):
            gid = f"V2-{batch_i:03d}-{j:02d}"
            date = str(sc.get("date") or "2026-10-01").strip()[:10]
            # Mix ~60% with [Date:] and ~40% without [Date:] so model generalizes to undated vaults
            has_date = ((batch_i + j) % 5) < 3
            title = sc["title"].strip()
            act_p = fmt_passage("active", date, title, sc["active"].strip(), include_date=has_date)
            old_p = fmt_passage("superseded", "2025-11-01", title + " (old)", sc["old"].strip(), include_date=has_date)

            # Same-domain sibling note as realistic Top-5 neighbor distractor
            if len(valid) >= 3:
                _, sib = valid[(pos + 1) % len(valid)]
                sib_p = fmt_passage(
                    "active", str(sib.get("date") or "2026-09-15").strip()[:10],
                    sib["title"].strip(), sib["active"].strip(), include_date=has_date,
                )
            else:
                sib_p = old_p

            rows_j = [
                # 3 positives
                {"id": f"{gid}-direct", "group_id": gid, "category": "v2_direct_pos", "lang": lang,
                 "query": sc["direct_q"].strip(), "passage": act_p, "y_hard": 1},
                {"id": f"{gid}-para", "group_id": gid, "category": "v2_paraphrase_pos", "lang": lang,
                 "query": sc["paraphrase_q"].strip(), "passage": act_p, "y_hard": 1},
                {"id": f"{gid}-cross", "group_id": gid, "category": "v2_cross_pos", "lang": "cross",
                 "query": sc["cross_q"].strip(), "passage": act_p, "y_hard": 1},
                # 5 targeted hard negatives
                {"id": f"{gid}-swap", "group_id": gid, "category": "v2_entity_swap_neg", "lang": lang,
                 "query": sc["entity_swap_q"].strip(), "passage": act_p, "y_hard": 0},
                {"id": f"{gid}-xtrap", "group_id": gid, "category": "v2_cross_neg_trap", "lang": "cross",
                 "query": sc["cross_trap_q"].strip(), "passage": act_p, "y_hard": 0},
                {"id": f"{gid}-mdim", "group_id": gid, "category": "v2_missing_dim_neg", "lang": lang,
                 "query": sc["missing_dim_q"].strip(), "passage": act_p, "y_hard": 0},
                {"id": f"{gid}-stale", "group_id": gid, "category": "v2_stale_para_neg", "lang": lang,
                 "query": sc["paraphrase_q"].strip() if (batch_i + j) % 2 == 0 else sc["direct_q"].strip(),
                 "passage": old_p, "y_hard": 0},
                {"id": f"{gid}-neighbor", "group_id": gid, "category": "v2_same_domain_neighbor_neg", "lang": lang,
                 "query": sc["direct_q"].strip(), "passage": sib_p, "y_hard": 0},
            ]
            for r in rows_j:
                if r["id"] not in existing_ids:
                    batch_rows.append(r)

        with lock:
            if batch_rows:
                with out_path.open("a", encoding="utf-8") as fh:
                    for r in batch_rows:
                        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
                        existing_ids.add(r["id"])
                stats["added"] += len(batch_rows)
            stats["done"] += 1
            if stats["done"] % 5 == 0 or stats["done"] == len(pending):
                dt = time.monotonic() - t0
                print(
                    f"[V2 {stats['done']}/{len(pending)}] +{stats['added']} pairs "
                    f"(failed={stats['failed']}, {dt:.1f}s)",
                    flush=True,
                )

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, concurrency)) as ex:
        list(ex.map(run_batch, pending))

    if stop_event.is_set():
        raise RuntimeError("Aborted V2 synthesis due to auth/billing error (401/402/403)")
    return stats["added"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Synthesize v2 hard-negative & multi-domain pairs for krouter-gate-m3")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--scenarios", type=int, default=1000, help="Number of v2 scenarios (each yields 8 pairs)")
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--concurrency", type=int, default=8)
    args = ap.parse_args()

    synthesize_v2(args.scenarios, args.out, model=args.model, concurrency=args.concurrency)
    total = sum(1 for l in args.out.read_text(encoding="utf-8").splitlines() if l.strip())
    print(f"Total V2 pairs in {args.out}: {total}")


if __name__ == "__main__":
    main()
