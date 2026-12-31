#!/usr/bin/env python3
"""Module C: Targeted high-difficulty domain synthesizer for Gemma 4 E2B Listwise 5-page gate.

Directly targets the exact 3 failure modes diagnosed on zero-shot Gemma 4 E2B (never touching heldout3):
  1. Negation-answer positives ("Can we do X?" -> note explicitly says "Do NOT do X / Forbidden" -> HIT, NOT 0!)
  2. Superseded-premise positives ("What config for legacy tool X?" -> active note says "X retired, replaced by Y"
     shown alongside [superseded] old note about X -> HIT the [active] note, NEVER old note, NEVER 0!)
  3. Range/threshold reasoning positives ("Who approves $800?" -> note says "> $1,000 VP, <= $1,000 manager" -> HIT!)
  4. Sibling-entity 5-page all-negative traps ("Internal admin rate limit?" -> 5 nearby active notes about Public API,
     OAuth, gateway timeout, circuit breaker, audit log -> MUST output 0!)

Generates structured JSON packs via Gemini Flash-Lite (`gemini-2.5-flash-lite`), yielding ~5,600 Listwise 5-page samples.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import random
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

DOMAINS_ZH = [
    "咖啡馆与烘焙坊原料损耗与设备保养制度",
    "SaaS 客户工单分级 SLA 与值班升级规则",
    "私有云对象存储生命周期与冷归档策略",
    "开源硬件 PCB 打样审批与 BOM 替代料规范",
    "无人机航拍空域报备与电池充放电安全规定",
    "跨境独立站支付风控与拒付申诉流程",
    "设计工作室字体商用授权与图库采购规定",
    "室内攀岩馆岩点清洗与主锁报废周期标准",
    "宠物医院疫苗冷链与麻醉术前禁食规范",
    "音乐录音棚母带响度与分轨交付验收标准",
    "企业内网 Zero-Trust VPN 与 MFA 硬件密钥策略",
    "数据库只读副本延迟告警与慢查询治理规则",
    "科研课题组经费报销额度与设备采购审批流",
    "在线教育直播课回放版权与助教排班规则",
    "精品民宿布草消杀与淡旺季退改签政策",
    "游戏服务器合服停机窗口与补偿发放标准",
    "新能源车队充电桩峰谷电价调度与保养规范",
    "自动化测试环境重置周期与测试账号脱敏规则",
    "法律合规数据跨境传输与用户注销删除 SLA",
    "内容创作者商单排期与竞品排他期约定",
]

DOMAINS_EN = [
    "Specialty coffee roastery green-bean storage & grinder maintenance",
    "SaaS support ticket severity SLA & on-call escalation policy",
    "Object storage lifecycle tiering & Glacier archive rules",
    "Hardware startup PCB prototype approval & BOM substitution SOP",
    "Commercial drone flight permits & LiPo battery storage safety",
    "Cross-border ecommerce chargeback & fraud-review thresholds",
    "Design agency font licensing & stock-asset procurement policy",
    "Climbing gym hold-washing schedule & carabiner retirement limits",
    "Veterinary clinic vaccine cold-chain & pre-surgery fasting rules",
    "Mastering studio loudness targets & stem delivery checklist",
    "Enterprise Zero-Trust VPN & hardware FIDO2 key enforcement",
    "Read-replica lag alerts & slow-query kill thresholds",
    "University research grant reimbursement & equipment sign-off",
    "Live cohort course replay rights & TA shift handoff rules",
    "Boutique hotel linen turnover & seasonal cancellation tiers",
    "Multiplayer game server maintenance window & downtime compensation",
    "EV delivery fleet off-peak charging & tire rotation schedule",
    "Staging environment nightly wipe & PII anonymization policy",
    "GDPR data-deletion SLA & cross-region backup residency rules",
    "Creator sponsorship exclusivity windows & usage-rights terms",
]

PROMPT_TEMPLATE = """You are creating synthetic personal/team memory vault notes for training a strict retrieval judge.
Domain: "{domain}"
Language: {lang_desc}
Batch index: {batch_idx} (make EVERY scenario completely distinct, realistic, concrete with specific numbers/names/dates).

Generate a JSON array of 4 DISTINCT scenario packs. Each scenario pack MUST contain these exact keys:
- "title": short specific note title
- "date": realistic YYYY-MM-DD date in 2026
- "active_body": 2-4 sentences (80-260 chars) stating concrete active rules, including: (a) a clear prohibition ("do not / forbidden / 不允许 / 禁止"), (b) a replacement of an older tool/process ("we retired X and now use Y / 已弃用 X 改用 Y"), and (c) a numeric threshold or range ("over N -> A, N or below -> B").
- "old_title": title of the superseded older note (e.g. "... (old)")
- "old_date": earlier YYYY-MM-DD date in 2025
- "old_body": 1-2 sentences describing the retired old rule X with specific old parameters.
- "sibling_notes": array of 4 objects [{{"title": "...", "body": "..."}}] on CLOSELY RELATED sibling subtopics in the same domain that DO NOT answer any of the questions below (used as realistic hard distractors!).
- "negation_q": a Yes/No question whose answer from active_body is NO / FORBIDDEN (e.g. "Can we ...?", "能把...吗？") — active_body directly answers it with "no/forbidden".
- "premise_superseded_q": a question asking about the OLD retired tool/method X (e.g. "What parameter do we use for X?", "X 的参数设多少？") — active_body answers it by stating X was retired and replaced by Y!
- "range_q": a question giving a SPECIFIC concrete number (different from the threshold number in active_body!) that requires comparing against the range rule in active_body to answer.
- "paraphrase_q": a colloquial/zero-keyword-overlap question answered by active_body (and if Language is Chinese, make half of batch_idx odd be an English cross-lingual question; if English, odd batch_idx be a Chinese cross-lingual question).
- "trap_q_1": a hard UNANSWERABLE question asking about a sibling entity/environment/role NOT covered by active_body or any sibling_notes (e.g. asking about internal vs public, weekend vs weekday, intern vs full-time, VIP vs standard).
- "trap_q_2": a second hard UNANSWERABLE question asking for a specific detail/metric/SLA that looks closely related to sibling_notes[0] or active_body, yet NONE of the notes actually state it.

Output ONLY valid JSON (an array of 4 objects), no markdown fences, no commentary."""


def load_gemini_key() -> str:
    for k in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY"):
        if os.environ.get(k, "").strip():
            return os.environ[k].strip()
    kf = Path.home() / ".dsh-krouter-keys.env"
    if kf.is_file():
        for line in kf.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                if k.strip() in ("KROUTER_GEMINI_API_KEY", "GEMINI_API_KEY") and v.strip():
                    return v.strip().strip('"').strip("'")
    raise RuntimeError("Missing GEMINI_API_KEY")


def call_gemini(api_key: str, model: str, prompt: str) -> list[dict]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.85,
            "responseMimeType": "application/json",
            "maxOutputTokens": 4096,
        },
    }
    data = json.dumps(payload).encode("utf-8")
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=90) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            txt = body["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(txt)
            if isinstance(parsed, list):
                return parsed
        except Exception as e:
            if attempt == 3:
                raise
            time.sleep(2.0 * (attempt + 1))
    return []


def validate_pack(p: dict) -> bool:
    req = ("title", "date", "active_body", "old_title", "old_date", "old_body",
           "sibling_notes", "negation_q", "premise_superseded_q", "range_q",
           "paraphrase_q", "trap_q_1", "trap_q_2")
    if not isinstance(p, dict):
        return False
    for k in req:
        if k not in p or not p[k]:
            return False
    if not isinstance(p["sibling_notes"], list) or len(p["sibling_notes"]) < 4:
        return False
    for sn in p["sibling_notes"][:4]:
        if not isinstance(sn, dict) or not sn.get("title") or not sn.get("body"):
            return False
    return True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--batches-per-domain", type=int, default=6)
    ap.add_argument("--model", default="gemini-2.5-flash-lite")
    ap.add_argument("--concurrency", type=int, default=8)
    args = ap.parse_args()

    api_key = load_gemini_key()
    args.out.parent.mkdir(parents=True, exist_ok=True)

    done_keys: set[str] = set()
    if args.out.is_file():
        for line in args.out.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    done_keys.add(json.loads(line)["batch_key"])
                except Exception:
                    pass

    jobs = []
    for lang, domains in (("zh", DOMAINS_ZH), ("en", DOMAINS_EN)):
        lang_desc = "Simplified Chinese (简体中文)" if lang == "zh" else "English"
        for di, dom in enumerate(domains):
            for bi in range(args.batches_per_domain):
                bkey = f"{lang}-d{di:02d}-b{bi:02d}"
                if bkey in done_keys:
                    continue
                jobs.append((bkey, lang, lang_desc, dom, bi))

    print(f"[synth_v3] total pending batches={len(jobs)} (already done={len(done_keys)})", flush=True)
    lock = threading.Lock()
    saved = 0
    errors = 0

    def worker(job):
        bkey, lang, lang_desc, dom, bi = job
        prompt = PROMPT_TEMPLATE.format(domain=dom, lang_desc=lang_desc, batch_idx=bi)
        packs = call_gemini(api_key, args.model, prompt)
        valid = [p for p in packs if validate_pack(p)]
        return bkey, lang, dom, valid

    t0 = time.time()
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.concurrency) as ex, \
            args.out.open("a", encoding="utf-8") as fh:
        futs = [ex.submit(worker, j) for j in jobs]
        for idx, fut in enumerate(concurrent.futures.as_completed(futs), 1):
            try:
                bkey, lang, dom, valid = fut.result()
                with lock:
                    for pi, p in enumerate(valid):
                        rec = {"batch_key": bkey, "pack_id": f"{bkey}-p{pi}", "lang": lang, "domain": dom, **p}
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        saved += 1
                    fh.flush()
            except Exception as e:
                errors += 1
            if idx % 20 == 0 or idx == len(jobs):
                print(f"[synth_v3] {idx}/{len(jobs)} batches | packs={saved} | err={errors} | {time.time()-t0:.1f}s", flush=True)

    print(f"[synth_v3] DONE packs={saved} errors={errors}", flush=True)


if __name__ == "__main__":
    main()
