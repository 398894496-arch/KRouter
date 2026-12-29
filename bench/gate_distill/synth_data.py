#!/usr/bin/env python3
"""Synthetic multi-domain training pair generator for `krouter-gate-m3`.

Generates clean, domain-diverse (query, passage, y_hard, category, lang, group_id) JSONL pairs
covering personal knowledge, creative production, home/travel, finance/admin, and non-overlapping
software workflows — completely independent of KRouter's `heldout3` / `dev3` / `paraphrase_probe` vaults.

Modes:
  --seed-only   : offline deterministic generation from curated multi-domain scenarios (0 API calls, fast smoke test)
  --expand-llm  : uses Gemini Flash via GEMINI_API_KEY (~$0.30 for 6,000+ diverse pairs) across 30+ domains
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

# Independent multi-domain scenarios (strictly disjoint from heldout3/vault3/dev3/paraphrase_probe)
# Each scenario produces 5 paired training rows (shared group_id for pairwise margin loss):
#   1. direct_pos      (y=1): natural direct question
#   2. paraphrase_pos  (y=1): zero-keyword-overlap oral/cross-lingual paraphrase
#   3. hard_neg_trap   (y=0): same-topic unanswerable question asking an unmentioned dimension
#   4. superseded_neg  (y=0): older [superseded] version of the rule (same question, stale note)
#   5. log_noise_neg   (y=0): unrelated daily log / cross-topic distractor
SEED_SCENARIOS = [
    # --- ZH Personal & Ops ---
    {
        "domain": "home_appliances", "lang": "zh", "date": "2026-09-12",
        "title": "净水器滤芯更换周期",
        "active": "厨房台下反渗透净水器的 PP 棉每 6 个月换一次，RO 膜每 24 个月换一次，型号统一买乐净 RJ-400G。",
        "old": "厨房净水器以前用的是超滤款，每 12 个月整体换芯，现已淘汰换装反渗透。",
        "direct_q": "厨房净水器的 RO 膜隔多久要换？",
        "paraphrase_q": "家里喝水那台过滤机器最核心的膜能撑几年才用买新的？",
        "cross_q": "How often should we replace the RO membrane in the kitchen water purifier?",
        "trap_q": "厨房净水器换一次 RO 膜上门安装费多少钱？",
    },
    {
        "domain": "video_workflow", "lang": "zh", "date": "2026-10-04",
        "title": "口播素材备份归档规则",
        "active": "单期成片导出验收通过后，原始 4K 绿幕素材只保留 30 天，超时自动清理；工程文件和字幕稿永久留在 NAS 的 Archive 目录。",
        "old": "早期规定所有 4K 原片全部永久刻录冷备，不再执行。",
        "direct_q": "口播成片验收完，原始 4K 绿幕素材要保留几天？",
        "paraphrase_q": "视频交完活以后，拍出来的超大原文件多久可以删掉省硬盘？",
        "cross_q": "How long do we keep raw 4K footage after a video is exported and approved?",
        "trap_q": "NAS 的 Archive 目录现在还剩多少 TB 可用空间？",
    },
    {
        "domain": "pet_care", "lang": "zh", "date": "2026-08-21",
        "title": "猫咪驱虫与疫苗时间表",
        "active": "家里英短猫每月 15 号做一次体外驱虫（大宠爱蓝盒），每年 9 月中旬打猫三联加强针，狂犬疫苗每三年补种一次。",
        "old": "去年给猫用过福来恩滴剂，因过敏反应已停用改为大宠爱。",
        "direct_q": "英短猫每个月几号做体外驱虫，用什么牌子？",
        "paraphrase_q": "主子定期防跳蚤滴药是哪天涂、买哪家盒装？",
        "cross_q": "Which brand and day of the month do we use for the cat's flea treatment?",
        "trap_q": "大宠爱蓝盒在宠物医院买一盒能用几个月、价格多少？",
    },
    {
        "domain": "travel_admin", "lang": "zh", "date": "2026-11-02",
        "title": "跨城高铁报销与座位偏好",
        "active": "4 小时以内的跨城差旅一律优先坐高铁二等座，靠窗座位优先选 F 座；只有单程超过 5 小时才订经济舱直飞。",
        "old": "之前无论距离远近只要有航班都优先飞，现已改为 4 小时内坐高铁。",
        "direct_q": "单程 3 小时的跨城出行优先选高铁还是飞机，座次选哪边？",
        "paraphrase_q": "出去办事路程不算太远的话，走铁路还是坐民航、靠玻璃挑哪个字母？",
        "cross_q": "When should we choose high-speed rail over flying for trips, and which window seat?",
        "trap_q": "高铁延误超过两小时的话，车票退改签手续费怎么算？",
    },
    {
        "domain": "health_habits", "lang": "zh", "date": "2026-07-18",
        "title": "咖啡因摄入截止时间",
        "active": "工作日最后一杯美式或浓缩必须在下午 14:30 之前喝完，下午三点后只能喝无因茶或苏打水，避免影响凌晨睡眠深度。",
        "old": "以前习惯下午四点半再补一杯冰拿铁，导致频繁失眠已改掉。",
        "direct_q": "下午几点之后不能再喝含咖啡因的饮料？",
        "paraphrase_q": "为了晚上睡得香，提神黑饮最晚几点钟得收口？",
        "cross_q": "What is the daily cutoff time for drinking caffeinated coffee?",
        "trap_q": "常买的那家手冲咖啡豆一袋 250 克售价是多少？",
    },
    {
        "domain": "hardware_lab", "lang": "zh", "date": "2026-10-19",
        "title": "剪辑机外接固态硬盘分工",
        "active": "三星 T7 2TB（银色标签）专放当前在剪的活跃工程缓存；闪迪 E61 4TB（橙色挂绳）专门存放配乐库、音效包和字体包。",
        "old": "以前把缓存和配乐全混放在一块机械移动硬盘里，读写太慢已废弃。",
        "direct_q": "音效包和配乐库存在哪块外接硬盘里？",
        "paraphrase_q": "找背景音乐和字体的时候，该插桌上哪个颜色标志的移动盘？",
        "cross_q": "Which external SSD stores our music library, sound effects, and fonts?",
        "trap_q": "三星 T7 2TB 这块硬盘的保修期到哪一年结束？",
    },
    {
        "domain": "finance_bills", "lang": "zh", "date": "2026-11-15",
        "title": "工作室月度固定订阅扣款日",
        "active": "云存储和图床服务统一绑在招商银行尾号 6821 的双币卡上，每月 8 号自动扣费并由邮件账单汇总。",
        "old": "原先订阅分散绑在个人借记卡里，对账混乱已全部迁出。",
        "direct_q": "工作室的云存储和图床绑在哪张卡上、每月几号扣费？",
        "paraphrase_q": "存图片和文件的月费走哪家银行的卡片自动刷走？",
        "cross_q": "Which bank card pays for cloud storage and image hosting subscriptions?",
        "trap_q": "招商银行尾号 6821 这张卡的年费减免条件是刷满几笔？",
    },
    {
        "domain": "writing_style", "lang": "zh", "date": "2026-09-29",
        "title": "公众号长文排版字号与配图规范",
        "active": "正文一律用 15px 浅灰黑（#333333），行距 1.75，段间距 16px；每超过 400 字必须插一张信息图或实测截图，禁止放无意义装饰图。",
        "old": "早期正文用 14px 纯黑且行距 1.5，手机端阅读偏挤已弃用。",
        "direct_q": "公众号文章正文字号和行距定的是多少？",
        "paraphrase_q": "发长篇图文排版时字大小、色值和行与行留白怎么设？",
        "cross_q": "What font size, color, and line height are required for long-form articles?",
        "trap_q": "公众号文章封面头图的最佳像素尺寸比例是多少？",
    },
    # --- EN Personal & Engineering (independent topics) ---
    {
        "domain": "photography", "lang": "en", "date": "2026-08-10",
        "title": "Studio Lighting Key-to-Fill Ratio",
        "active": "Set the main key softbox to 5600K at 45% output on camera-left and the bounce fill at 15% for a clean 3:1 contrast ratio on talking-head shoots.",
        "old": "Earlier shoots used warm 4200K LED panels at equal brightness on both sides, making faces look flat.",
        "direct_q": "What color temperature and output percentage do we set for the key light?",
        "paraphrase_q": "How bright and warm should the primary lamp be when filming a solo speaker?",
        "cross_q": "拍口播视频时主灯色温和亮度百分比怎么调？",
        "trap_q": "Which brand of C-stand and sandbags do we use for the studio softbox?",
    },
    {
        "domain": "gardening", "lang": "en", "date": "2026-06-14",
        "title": "Balcony Herb Watering Schedule",
        "active": "Water the rosemary and thyme only when the top 3 cm of potting mix feels bone dry (roughly every 5 days in summer); mist basil every morning before 9 AM.",
        "old": "Watered all balcony herbs daily in the evening, which caused root rot in the rosemary.",
        "direct_q": "How often should the rosemary and thyme on the balcony be watered?",
        "paraphrase_q": "When do the Mediterranean woody herbs outside need moisture without drowning their roots?",
        "cross_q": "阳台上的迷迭香和百里香隔几天浇一次水？",
        "trap_q": "What NPK ratio liquid fertilizer should be applied to the basil in autumn?",
    },
    {
        "domain": "audio_podcast", "lang": "en", "date": "2026-10-11",
        "title": "Podcast Loudness Normalization Target",
        "active": "Master stereo podcast episodes to -16 LUFS integrated with a true-peak ceiling of -1.5 dBTP, exported as 128 kbps CBR MP3 at 44.1 kHz.",
        "old": "Previously exported episodes at -19 LUFS mono, which sounded noticeably quieter on Apple Podcasts.",
        "direct_q": "What LUFS loudness and true-peak ceiling do we master stereo podcasts to?",
        "paraphrase_q": "How loud should our finished two-channel audio show be before uploading MP3s?",
        "cross_q": "立体声播客成片的响度目标和真峰值上限是多少？",
        "trap_q": "Which podcast hosting platform distributes our RSS feed to Spotify?",
    },
    {
        "domain": "home_network", "lang": "en", "date": "2026-11-08",
        "title": "Guest Wi-Fi VLAN Isolation Policy",
        "active": "All IoT smart plugs and guest phones must join VLAN 30 (subnet 192.168.30.0/24), which blocks mDNS and RFC1918 access to the main workstation LAN.",
        "old": "Smart home devices previously sat on the primary 192.168.1.0/24 network alongside NAS and laptops.",
        "direct_q": "Which VLAN and subnet should IoT smart plugs and guest devices connect to?",
        "paraphrase_q": "Where do visitors' mobiles and smart sockets belong so they cannot reach my desk computers?",
        "cross_q": "智能插座和访客手机应该连到哪个隔离网段？",
        "trap_q": "What is the Wi-Fi passphrase rotation interval for the guest SSID?",
    },
    {
        "domain": "cycling_gear", "lang": "en", "date": "2026-09-03",
        "title": "Gravel Bike Tire Pressure Setup",
        "active": "Inflate the 40 mm tubeless gravel tires to 38 PSI front and 41 PSI rear for mixed tarmac and hardpack dirt; top up sealant every 4 months.",
        "old": "Ran 55 PSI with inner tubes on the old 32 mm tires before switching to tubeless.",
        "direct_q": "What front and rear tire pressures do we run on the 40 mm tubeless gravel bike?",
        "paraphrase_q": "How much air goes into the front and back wheels of my off-road drop-bar bicycle?",
        "cross_q": "40mm 真空瓜车轮胎的前后胎压分别打到多少 PSI？",
        "trap_q": "Which brand of tubeless sealant works best below freezing temperatures?",
    },
    {
        "domain": "cooking_prep", "lang": "en", "date": "2026-08-29",
        "title": "Sourdough Starter Feeding Ratio",
        "active": "Maintain the rye-wheat starter at a 1:3:3 ratio (20 g starter, 60 g unbleached bread flour, 60 g filtered water at 26 C) when kept on the counter; store in the fridge if unused for over 3 days.",
        "old": "Used equal 1:1:1 feedings twice a day, which wasted too much discard flour.",
        "direct_q": "What ratio and water temperature do we use to feed the sourdough starter?",
        "paraphrase_q": "How many grams of flour and warm liquid go into refreshing my bread culture on the kitchen counter?",
        "cross_q": "酸面包天然酵种在室温喂养的比例和水温是多少？",
        "trap_q": "How long should the final sourdough loaf proof in the banneton before baking?",
    },
    {
        "domain": "reading_notes", "lang": "en", "date": "2026-10-27",
        "title": "Kindle Highlight Sync Cadence",
        "active": "Export Kindle clippings into the Readwise inbox every Sunday evening and archive raw highlights older than 180 days unless promoted into a permanent concept note.",
        "old": "Used to copy quotes manually via USB cable once a quarter.",
        "direct_q": "When do we sync Kindle highlights and how long are unpromoted quotes kept?",
        "paraphrase_q": "What day of the week do ebook excerpts get pulled over, and when do untouched ones expire?",
        "cross_q": "电子书划线每周什么时候同步，未整理的原文保留多久？",
        "trap_q": "How much does the annual Readwise subscription cost per year?",
    },
    {
        "domain": "study_schedule", "lang": "zh", "date": "2026-11-19",
        "title": "日语听力与精读复盘节奏",
        "active": "每周一、三、五早上通勤用 NHK Easy 听写 20 分钟，周六上午集中用 Anki 清理本周生词卡，单日新卡上限锁在 15 张防积压。",
        "old": "之前每天塞 50 张 Anki 新卡导致两周后复习崩盘，现已严格限额。",
        "direct_q": "每周哪几天练日语听力，Anki 每天最多加几张新词卡？",
        "paraphrase_q": "学东瀛语言时听新闻安排在周几，背单词软件每天新增量封顶多少？",
        "cross_q": "Which days do we practice Japanese listening and what is the daily new Anki card cap?",
        "trap_q": "JLPT N2 考试下半年是在几月份开放网上报名？",
    },
]

NOISE_LOGS = [
    "[active] [Date: 2026-11-01] 日常流水账: 上午处理了快递签收，中午和朋友吃了牛肉面，下午整理桌面理线器并擦了显示器。",
    "[active] [Date: 2026-10-15] Daily scratch log: Replaced batteries in the wall clock, walked 7,500 steps around the park, and updated macOS minor security patch.",
    "[active] [Date: 2026-09-22] 周会纪要碎片: 大家一致觉得下个月团建去郊区露营不错，具体地点和预算待行政下周发问卷投票。",
    "[active] [Date: 2026-11-12] Random note: Tested two mechanical keyboard switches (linear red vs tactile brown); still undecided which feels better for long essays.",
]


def fmt_passage(status: str, date: str, title: str, body: str) -> str:
    return f"[{status}] [Date: {date}] {title}: {body}"


def build_seed_pairs(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    rows: list[dict] = []
    for idx, sc in enumerate(SEED_SCENARIOS, 1):
        gid = f"SEED-{idx:03d}"
        act_p = fmt_passage("active", sc["date"], sc["title"], sc["active"])
        old_p = fmt_passage("superseded", "2025-12-01", sc["title"] + " (old)", sc["old"])
        other = SEED_SCENARIOS[(idx + 3) % len(SEED_SCENARIOS)]
        other_p = fmt_passage("active", other["date"], other["title"], other["active"])
        noise_p = rng.choice(NOISE_LOGS)

        rows.extend([
            {"id": f"{gid}-direct", "group_id": gid, "category": "direct_pos", "lang": sc["lang"],
             "query": sc["direct_q"], "passage": act_p, "y_hard": 1},
            {"id": f"{gid}-para", "group_id": gid, "category": "paraphrase_pos", "lang": sc["lang"],
             "query": sc["paraphrase_q"], "passage": act_p, "y_hard": 1},
            {"id": f"{gid}-cross", "group_id": gid, "category": "cross_pos", "lang": "cross",
             "query": sc["cross_q"], "passage": act_p, "y_hard": 1},
            {"id": f"{gid}-trap", "group_id": gid, "category": "hard_neg_trap", "lang": sc["lang"],
             "query": sc["trap_q"], "passage": act_p, "y_hard": 0},
            {"id": f"{gid}-stale", "group_id": gid, "category": "superseded_neg", "lang": sc["lang"],
             "query": sc["direct_q"], "passage": old_p, "y_hard": 0},
            {"id": f"{gid}-noise", "group_id": gid, "category": "noise_neg", "lang": sc["lang"],
             "query": sc["direct_q"], "passage": noise_p if idx % 2 else other_p, "y_hard": 0},
        ])
    return rows


LLM_DOMAINS = [
    "个人理财与税务归档", "厨房烘焙与咖啡冲煮", "家庭网络与NAS运维", "短视频剪辑与音频后期",
    "健身训练与睡眠作息", "宠物喂养与医疗记录", "跨城差旅与航司酒店偏好", "车辆保养与停车充电",
    "摄影布光与器材管理", "阳台园艺与绿植养护", "读书笔记与语言学习", "装修家电与维修清单",
    "医疗体检与用药提醒", "播客录制与封面视觉", "书桌外设与人体工学", "户外露营与徒步装备",
    "Home automation & solar power", "Personal finance & tax receipts", "Coffee roasting & espresso",
    "Woodworking & 3D printing shop", "Marathon training & nutrition", "Podcast production & acoustics",
    "Freelance contracts & invoicing", "Travel packing & visa renewals", "Garden irrigation & composting",
    "Bicycle maintenance & gear", "Language study & Anki habits", "Camera lenses & RAW backups",
    "Pet veterinary schedule", "Apartment lease & utility bills",
]


def _load_gemini_key() -> str:
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if k:
        return k
    kf = Path.home() / ".dsh-krouter-keys.env"
    if kf.is_file():
        for line in kf.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                key, val = line.split("=", 1)
                if key.strip() in ("GEMINI_API_KEY", "KROUTER_GEMINI_API_KEY") and val.strip():
                    return val.strip().strip('"').strip("'")
    return ""


REQUIRED_SCENARIO_KEYS = ("title", "active", "old", "direct_q", "paraphrase_q", "cross_q", "trap_q")


def _scenario_to_rows(sc: dict, gid: str, lang: str, noise_idx: int) -> list[dict]:
    for k in REQUIRED_SCENARIO_KEYS:
        val = sc.get(k)
        if not isinstance(val, str) or len(val.strip()) < 4:
            raise ValueError(f"invalid_field:{k}")
    date = str(sc.get("date") or "2026-10-01").strip()[:10]
    act_p = fmt_passage("active", date, sc["title"].strip(), sc["active"].strip())
    old_p = fmt_passage("superseded", "2025-11-01", sc["title"].strip() + " (old)", sc["old"].strip())
    noise_p = NOISE_LOGS[noise_idx % len(NOISE_LOGS)]
    return [
        {"id": f"{gid}-direct", "group_id": gid, "category": "direct_pos", "lang": lang,
         "query": sc["direct_q"].strip(), "passage": act_p, "y_hard": 1},
        {"id": f"{gid}-para", "group_id": gid, "category": "paraphrase_pos", "lang": lang,
         "query": sc["paraphrase_q"].strip(), "passage": act_p, "y_hard": 1},
        {"id": f"{gid}-cross", "group_id": gid, "category": "cross_pos", "lang": "cross",
         "query": sc["cross_q"].strip(), "passage": act_p, "y_hard": 1},
        {"id": f"{gid}-trap", "group_id": gid, "category": "hard_neg_trap", "lang": lang,
         "query": sc["trap_q"].strip(), "passage": act_p, "y_hard": 0},
        {"id": f"{gid}-stale", "group_id": gid, "category": "superseded_neg", "lang": lang,
         "query": sc["direct_q"].strip(), "passage": old_p, "y_hard": 0},
        {"id": f"{gid}-noise", "group_id": gid, "category": "noise_neg", "lang": lang,
         "query": sc["direct_q"].strip(), "passage": noise_p, "y_hard": 0},
    ]


def _existing_batch_indices(path: Path) -> tuple[set[str], set[int]]:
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
        if gid.startswith("LLM-"):
            parts = gid.split("-")
            if len(parts) >= 2 and parts[1].isdigit():
                batches.add(int(parts[1]))
    return ids, batches


def expand_with_llm(
    target_scenarios: int,
    out_path: Path,
    model: str = "gemini-2.5-flash",
    concurrency: int = 4,
    per_call: int = 10,
) -> int:
    key = _load_gemini_key()
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY (env or ~/.dsh-krouter-keys.env) for --expand-llm")

    existing_ids, done_batches = _existing_batch_indices(out_path)
    n_calls = (target_scenarios + per_call - 1) // per_call
    pending_batches = [b for b in range(n_calls) if b not in done_batches]
    if not pending_batches:
        print(f"All {n_calls} LLM batches already present in {out_path}", flush=True)
        return 0

    lock = threading.Lock()
    stop_event = threading.Event()
    stats = {"added": 0, "done_batches": 0, "failed_batches": 0}
    t0 = time.monotonic()

    def run_batch(batch_i: int) -> None:
        if stop_event.is_set():
            return
        domain = LLM_DOMAINS[batch_i % len(LLM_DOMAINS)]
        angle = f"sub-angle #{batch_i // len(LLM_DOMAINS) + 1} (invent completely distinct concrete items, dates, numbers, brands, and phrasing from any other batch)"
        is_zh = any("\u4e00" <= c <= "\u9fff" for c in domain)
        lang = "zh" if is_zh else "en"
        prompt = (
            f"Generate {per_call} realistic, distinct personal memory note scenarios in the domain: '{domain}', {angle}.\n"
            f"Primary language: {'Simplified Chinese' if is_zh else 'English'}.\n"
            "STRICT RULES:\n"
            "- Do NOT generate generic software-engineering team handbook rules (avoid API versioning, CI/CD, database migrations, bug bounty, expense approval, incident paging, PR review, deployment freeze).\n"
            "- Make every scenario concrete with specific numbers, dates, locations, brands, or personal habits.\n"
            "- For each scenario return a JSON object with keys:\n"
            "  title, date (YYYY-MM-DD in 2026), active (2-3 concrete facts), old (a clearly superseded older rule), "
            "  direct_q (direct question answered by active), "
            "  paraphrase_q (NATURAL everyday colloquial question that a real human would ask — no awkward coined words — using synonyms/different phrasing with minimal or zero content-word overlap with active, yet clearly answered by active), "
            "  cross_q (cross-lingual question in the OTHER language — English if active is Chinese, Simplified Chinese if active is English — clearly answered by active), "
            "  trap_q (same-topic UNANSWERABLE question borrowing entity/topic keywords from active, asking a genuinely MISSING dimension such as warranty length, fee, phone number, address, password, model spec, or another person's detail that CANNOT be deduced or implied from active).\n"
            "Return ONLY a JSON array of objects."
        )
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.9, "responseMimeType": "application/json"},
        }).encode("utf-8")
        headers = {"Content-Type": "application/json", "x-goog-api-key": key}

        last_err: Exception | None = None
        scenarios = None
        for attempt in range(3):
            if stop_event.is_set():
                return
            try:
                req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
                with urllib.request.urlopen(req, timeout=90) as r:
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
                stats["failed_batches"] += 1
                print(f"WARN batch {batch_i} ({domain}) failed: {last_err}", file=sys.stderr, flush=True)
            return

        batch_rows: list[dict] = []
        valid_scs: list[tuple[int, dict]] = []
        for j, sc in enumerate(scenarios):
            if not isinstance(sc, dict):
                continue
            if all(isinstance(sc.get(k), str) and len(sc[k].strip()) >= 4 for k in REQUIRED_SCENARIO_KEYS):
                valid_scs.append((j, sc))

        for pos, (j, sc) in enumerate(valid_scs):
            gid = f"LLM-{batch_i:03d}-{j:02d}"
            try:
                rows_j = _scenario_to_rows(sc, gid, lang, batch_i + j)
            except ValueError:
                continue
            # Use an unrelated scenario's active passage from the same batch (half of the time) instead of repeating 4 static logs
            if len(valid_scs) >= 3 and (batch_i + pos) % 2 == 0:
                _, other_sc = valid_scs[(pos + 2) % len(valid_scs)]
                other_date = str(other_sc.get("date") or "2026-10-01").strip()[:10]
                rows_j[-1]["passage"] = fmt_passage("active", other_date, other_sc["title"].strip(), other_sc["active"].strip())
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
            stats["done_batches"] += 1
            if stats["done_batches"] % 5 == 0 or stats["done_batches"] == len(pending_batches):
                dt = time.monotonic() - t0
                print(
                    f"[LLM {stats['done_batches']}/{len(pending_batches)}] +{stats['added']} pairs "
                    f"(failed={stats['failed_batches']}, {dt:.1f}s)",
                    flush=True,
                )

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, concurrency)) as ex:
        list(ex.map(run_batch, pending_batches))

    if stop_event.is_set():
        raise RuntimeError("Aborted LLM expansion due to auth/billing error (401/402/403)")
    return stats["added"]


def main() -> None:
    ap = argparse.ArgumentParser(description="Synthesize multi-domain training pairs for krouter-gate-m3")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--seed-only", action="store_true", help="Only emit curated offline seed scenarios (96 pairs)")
    ap.add_argument("--expand-llm", type=int, default=0, help="Number of LLM scenarios to synthesize (each yields 6 pairs)")
    ap.add_argument("--model", default="gemini-2.5-flash")
    ap.add_argument("--concurrency", type=int, default=4)
    args = ap.parse_args()

    args.out.parent.mkdir(parents=True, exist_ok=True)
    existing_ids, _ = _existing_batch_indices(args.out)
    seed_rows = [r for r in build_seed_pairs() if r["id"] not in existing_ids]
    if seed_rows:
        with args.out.open("a", encoding="utf-8") as fh:
            for r in seed_rows:
                fh.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(f"Wrote {len(seed_rows)} seed pairs -> {args.out}", flush=True)

    if not args.seed_only and args.expand_llm > 0:
        expand_with_llm(args.expand_llm, out_path=args.out, model=args.model, concurrency=args.concurrency)

    total = sum(1 for l in args.out.read_text(encoding="utf-8").splitlines() if l.strip())
    print(f"Total pairs in {args.out}: {total}")


if __name__ == "__main__":
    main()
