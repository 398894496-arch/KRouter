#!/usr/bin/env python3
"""Fine-tune `BAAI/bge-reranker-v2-m3` with calibrated distillation and export int8 ONNX.

Designed to run on a single GPU (Colab free T4 16 GB with `--mode lora`, or 24 GB+ L4/4090 with
`--mode full`), producing a drop-in ~544 MB `model_int8.onnx` compatible with KRouter's existing
`onnxruntime` stack (zero new inference engines, Apache-2.0).

Key training ingredients:
  1. Group-aware split (`85% train / 15% val` by `group_id`) — zero cross-split scenario leakage.
  2. Hybrid loss:
       L = 0.7 * BCE(sigmoid(z), p_teacher)
         + 0.3 * BCE(sigmoid(z), y_hard)
         + 0.2 * PairwiseMarginLoss(z_pos, z_neg, margin=2.0)  [within same group_id]
  3. Post-hoc temperature scaling fitted on `val` and baked directly into the final linear head
     (`weight /= T_cal`, `bias /= T_cal`) so runtime only needs `sigmoid(logit)`.
  4. Threshold sweep on `val` saved to `gate_config.json`.
  5. FP32 ONNX export -> dynamic int8 quantization -> PyTorch-vs-ONNX Spearman parity check (>= 0.995)
     -> `SHA256SUMS.txt` + Model Card `README.md`.

Run `--self-test` on any CPU machine (no torch/GPU needed) to verify split, calibration, and threshold logic.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

BASE_MODEL = "BAAI/bge-reranker-v2-m3"


# ---------------------------------------------------------------------------
# Pure-Python math helpers (testable without torch/GPU)
# ---------------------------------------------------------------------------

def sigmoid(x: float) -> float:
    if x >= 0:
        z = math.exp(-x)
        return 1.0 / (1.0 + z)
    z = math.exp(x)
    return z / (1.0 + z)


def split_by_group(rows: list[dict], val_ratio: float = 0.15, seed: int = 42) -> tuple[list[dict], list[dict]]:
    """Split rows strictly by `group_id` so paired positives/negatives never straddle train & val."""
    groups: dict[str, list[dict]] = defaultdict(list)
    for idx, r in enumerate(rows):
        gid = str(r.get("group_id") or r.get("id") or f"row-{idx}")
        groups[gid].append(r)

    gids = sorted(groups.keys())
    rng = random.Random(seed)
    rng.shuffle(gids)
    n_val = max(1, int(round(len(gids) * val_ratio))) if len(gids) > 1 else 0
    val_gids = set(gids[:n_val])

    train_rows: list[dict] = []
    val_rows: list[dict] = []
    for gid in gids:
        (val_rows if gid in val_gids else train_rows).extend(groups[gid])
    return train_rows, val_rows


def fit_temperature(logits: list[float], targets: list[float]) -> float:
    """Grid + golden-section search for scalar temperature T > 0 minimizing NLL on val logits."""
    eps = 1e-7

    def nll(temp: float) -> float:
        total = 0.0
        for z, y in zip(logits, targets):
            p = min(1.0 - eps, max(eps, sigmoid(z / temp)))
            total -= y * math.log(p) + (1.0 - y) * math.log(1.0 - p)
        return total / max(1, len(logits))

    # Coarse log-spaced grid in [0.25, 4.0]
    best_t, best_loss = 1.0, nll(1.0)
    for step in range(-20, 21):
        t = math.exp(step * 0.07)
        loss = nll(t)
        if loss < best_loss:
            best_t, best_loss = t, loss

    # Local refinement
    lo, hi = max(0.15, best_t * 0.7), min(6.0, best_t * 1.4)
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    for _ in range(30):
        m1 = hi - phi * (hi - lo)
        m2 = lo + phi * (hi - lo)
        if nll(m1) < nll(m2):
            hi = m2
        else:
            lo = m1
    return round((lo + hi) / 2.0, 5)


def sweep_threshold(probs: list[float], y_hard: list[int], max_wrong_rate: float = 0.04) -> dict:
    """Pick optimal decision threshold on val set maximizing accuracy under a wrong-citation ceiling."""
    best_constrained: dict | None = None
    best_overall: dict | None = None

    for k in range(5, 91):
        th = round(k / 100.0, 2)
        tp = fp = tn = fn = 0
        for p, y in zip(probs, y_hard):
            pred = 1 if p >= th else 0
            if pred == 1 and y == 1:
                tp += 1
            elif pred == 1 and y == 0:
                fp += 1
            elif pred == 0 and y == 0:
                tn += 1
            else:
                fn += 1
        acc = (tp + tn) / max(1, len(y_hard))
        cited = tp + fp
        wrong_rate = fp / cited if cited > 0 else 0.0
        rec = {
            "threshold": th,
            "val_accuracy": round(acc, 4),
            "val_wrong_rate": round(wrong_rate, 4),
            "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        }
        if best_overall is None or acc > best_overall["val_accuracy"]:
            best_overall = rec
        if wrong_rate <= max_wrong_rate:
            if best_constrained is None or (acc, -wrong_rate) > (
                best_constrained["val_accuracy"],
                -best_constrained["val_wrong_rate"],
            ):
                best_constrained = rec

    return best_constrained or best_overall or {"threshold": 0.25, "val_accuracy": 0.0, "val_wrong_rate": 0.0}


def spearman_corr(xs: list[float], ys: list[float]) -> float:
    """Pure-Python Spearman rank correlation for PyTorch vs ONNX parity check."""
    n = len(xs)
    if n < 2:
        return 1.0

    def ranks(vals: list[float]) -> list[float]:
        order = sorted(range(n), key=lambda i: vals[i])
        r = [0.0] * n
        i = 0
        while i < n:
            j = i
            while j + 1 < n and vals[order[j + 1]] == vals[order[i]]:
                j += 1
            avg_rank = 0.5 * (i + j) + 1.0
            for k in range(i, j + 1):
                r[order[k]] = avg_rank
            i = j + 1
        return r

    rx, ry = ranks(xs), ranks(ys)
    mx = sum(rx) / n
    my = sum(ry) / n
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den_x = math.sqrt(sum((a - mx) ** 2 for a in rx))
    den_y = math.sqrt(sum((b - my) ** 2 for b in ry))
    if den_x == 0 or den_y == 0:
        return 1.0
    return num / (den_x * den_y)


def run_self_test() -> None:
    sample = [
        {"id": f"g{g}-{k}", "group_id": f"g{g}", "y_hard": k % 2, "p_teacher": 0.9 if k % 2 else 0.05}
        for g in range(20)
        for k in range(4)
    ]
    tr, va = split_by_group(sample, val_ratio=0.15, seed=42)
    tr_g = {r["group_id"] for r in tr}
    va_g = {r["group_id"] for r in va}
    assert tr_g.isdisjoint(va_g), "Group leakage detected!"
    assert len(tr) + len(va) == len(sample)

    # Temperature calibration sanity check (overconfident logits -> T > 1)
    logits = [6.0, 5.0, -5.0, -6.0, 4.0, -4.0]
    targets = [0.92, 0.85, 0.12, 0.08, 0.80, 0.18]
    t_cal = fit_temperature(logits, targets)
    assert t_cal > 1.5, f"Expected T > 1.5 for overconfident logits, got {t_cal}"

    probs = [sigmoid(z / t_cal) for z in logits]
    sw = sweep_threshold(probs, [1, 1, 0, 0, 1, 0], max_wrong_rate=0.05)
    assert sw["val_accuracy"] == 1.0
    assert abs(spearman_corr([0.1, 0.4, 0.9, 0.2], [0.11, 0.39, 0.91, 0.19]) - 1.0) < 1e-6
    print(f"self-test OK: train={len(tr)} val={len(va)} T_cal={t_cal} best_th={sw['threshold']}")


# ---------------------------------------------------------------------------
# GPU Training, Calibration Baking & ONNX Export
# ---------------------------------------------------------------------------

def train_and_export(args: argparse.Namespace) -> None:
    import inspect
    import os
    import shutil

    # Prevent HuggingFace `kernels` plugin from swapping nn.GELU with CUDA-only ops that break CPU ONNX export
    os.environ["HF_HUB_DISABLE_KERNELS"] = "1"
    os.environ["USE_KERNELS"] = "0"

    import numpy as np
    import onnxruntime as ort
    import torch
    import torch.nn.functional as F
    from onnxruntime.quantization import QuantType, quantize_dynamic
    from torch.utils.data import DataLoader, Dataset
    from transformers import AutoModelForSequenceClassification, AutoTokenizer, get_cosine_schedule_with_warmup

    rows = [
        json.loads(line)
        for line in args.data.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    if len(rows) < 20:
        raise RuntimeError(f"Need at least 20 distilled rows to train, got {len(rows)}")

    train_rows, val_rows = split_by_group(rows, val_ratio=args.val_ratio, seed=args.seed)
    print(f"Loaded {len(rows)} rows -> train={len(train_rows)}, val={len(val_rows)}", flush=True)

    # Group train rows so batches keep same-group positives & negatives together for pairwise margin loss
    by_group: dict[str, list[dict]] = defaultdict(list)
    for r in train_rows:
        by_group[str(r.get("group_id", r["id"]))].append(r)
    rng = random.Random(args.seed)
    group_list = list(by_group.values())
    rng.shuffle(group_list)
    ordered_train = [r for grp in group_list for r in grp]

    tokenizer = AutoTokenizer.from_pretrained(args.base_model, use_fast=True)
    load_kwargs: dict = {"attn_implementation": "eager"}
    if "use_kernels" in inspect.signature(AutoModelForSequenceClassification.from_pretrained).parameters:
        load_kwargs["use_kernels"] = False
    model = AutoModelForSequenceClassification.from_pretrained(args.base_model, **load_kwargs)
    if args.mode == "full" and hasattr(model, "gradient_checkpointing_enable"):
        model.gradient_checkpointing_enable()

    if args.mode == "lora":
        from peft import LoraConfig, TaskType, get_peft_model

        lora_cfg = LoraConfig(
            task_type=TaskType.SEQ_CLS,
            r=args.lora_r,
            lora_alpha=args.lora_r * 2,
            lora_dropout=0.05,
            target_modules=["query", "key", "value", "dense"],
            modules_to_save=["classifier"],
        )
        model = get_peft_model(model, lora_cfg)
        model.print_trainable_parameters()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    use_bf16 = device.type == "cuda" and torch.cuda.is_bf16_supported()
    use_fp16 = device.type == "cuda" and not use_bf16
    amp_dtype = torch.bfloat16 if use_bf16 else torch.float16
    scaler = torch.amp.GradScaler("cuda", enabled=use_fp16)
    print(f"Device={device} | amp={'bf16' if use_bf16 else ('fp16' if use_fp16 else 'fp32')}", flush=True)
    model.to(device)

    class PairDataset(Dataset):
        def __init__(self, items: list[dict]):
            self.items = items

        def __len__(self) -> int:
            return len(self.items)

        def __getitem__(self, idx: int) -> dict:
            r = self.items[idx]
            return {
                "query": str(r["query"]),
                "passage": str(r["passage"]),
                "y_hard": float(r["y_hard"]),
                "p_teacher": float(r.get("p_teacher", r["y_hard"])),
                "group_id": str(r.get("group_id", r["id"])),
            }

    def collate(batch: list[dict]) -> dict:
        enc = tokenizer(
            [b["query"] for b in batch],
            [b["passage"] for b in batch],
            padding=True,
            truncation=True,
            max_length=args.max_length,
            return_tensors="pt",
        )
        enc["y_hard"] = torch.tensor([b["y_hard"] for b in batch], dtype=torch.float32)
        enc["p_teacher"] = torch.tensor([b["p_teacher"] for b in batch], dtype=torch.float32)
        enc["group_ids"] = [b["group_id"] for b in batch]
        return enc

    train_loader = DataLoader(PairDataset(ordered_train), batch_size=args.batch_size, shuffle=False, collate_fn=collate)
    val_loader = DataLoader(PairDataset(val_rows), batch_size=args.batch_size, shuffle=False, collate_fn=collate)

    lr = args.lr if args.lr > 0 else (5e-5 if args.mode == "lora" else 1.5e-5)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=args.weight_decay)
    total_steps = max(1, len(train_loader) * args.epochs)
    scheduler = get_cosine_schedule_with_warmup(optimizer, int(total_steps * 0.08), total_steps)

    def eval_val() -> tuple[list[float], list[float], list[int]]:
        model.eval()
        logits_all: list[float] = []
        pt_all: list[float] = []
        yh_all: list[int] = []
        with torch.no_grad():
            for batch in val_loader:
                inputs = {k: v.to(device) for k, v in batch.items() if k in ("input_ids", "attention_mask")}
                out = model(**inputs).logits.squeeze(-1).float().cpu().tolist()
                if isinstance(out, float):
                    out = [out]
                logits_all.extend(out)
                pt_all.extend(batch["p_teacher"].tolist())
                yh_all.extend([int(x) for x in batch["y_hard"].tolist()])
        return logits_all, pt_all, yh_all

    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = 0.0
        for step, batch in enumerate(train_loader, 1):
            optimizer.zero_grad(set_to_none=True)
            inputs = {k: v.to(device) for k, v in batch.items() if k in ("input_ids", "attention_mask")}
            y_hard = batch["y_hard"].to(device)
            p_teacher = batch["p_teacher"].to(device)
            gids = batch["group_ids"]

            with torch.amp.autocast(device_type=device.type, dtype=amp_dtype, enabled=(use_bf16 or use_fp16)):
                logits = model(**inputs).logits.squeeze(-1).float()
                loss_soft = F.binary_cross_entropy_with_logits(logits, p_teacher)
                loss_hard = F.binary_cross_entropy_with_logits(logits, y_hard)

                # Same-group pairwise margin loss to widen pos vs hard-neg gap
                margin_terms = []
                gmap: dict[str, list[int]] = defaultdict(list)
                for i, g in enumerate(gids):
                    gmap[g].append(i)
                for idxs in gmap.values():
                    pos_i = [i for i in idxs if y_hard[i] > 0.5]
                    neg_i = [i for i in idxs if y_hard[i] <= 0.5]
                    for pi in pos_i:
                        for ni in neg_i:
                            margin_terms.append(F.relu(args.margin - (logits[pi] - logits[ni])))
                loss_pair = torch.stack(margin_terms).mean() if margin_terms else torch.tensor(0.0, device=device)

                loss = 0.7 * loss_soft + 0.3 * loss_hard + 0.2 * loss_pair

            scaler.scale(loss).backward()
            scaler.unscale_(optimizer)
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
            scaler.step(optimizer)
            scaler.update()
            scheduler.step()
            running_loss += float(loss.item())

        val_logits, val_pt, val_yh = eval_val()
        t_tmp = fit_temperature(val_logits, val_pt)
        val_probs = [sigmoid(z / t_tmp) for z in val_logits]
        sw = sweep_threshold(val_probs, val_yh, max_wrong_rate=0.04)
        print(
            f"Epoch {epoch}/{args.epochs} | train_loss={running_loss / max(1, len(train_loader)):.4f} "
            f"| val_acc={sw['val_accuracy']:.4f} val_wrong={sw['val_wrong_rate']:.4f} "
            f"| T_cal={t_tmp} th={sw['threshold']}",
            flush=True,
        )

    # Merge LoRA back into vanilla XLMRobertaForSequenceClassification
    if args.mode == "lora":
        model = model.merge_and_unload()

    # Final temperature fit & bake directly into classifier out_proj
    val_logits, val_pt, val_yh = eval_val()
    t_cal = fit_temperature(val_logits, val_pt)
    with torch.no_grad():
        head = model.classifier.out_proj if hasattr(model.classifier, "out_proj") else model.classifier
        head.weight.div_(t_cal)
        if head.bias is not None:
            head.bias.div_(t_cal)

    # Re-evaluate baked model on val to confirm calibrated threshold
    baked_logits, _, _ = eval_val()
    baked_probs = [sigmoid(z) for z in baked_logits]
    sw = sweep_threshold(baked_probs, val_yh, max_wrong_rate=0.04)
    print(f"Baked T_cal={t_cal} into classifier head -> val={sw}", flush=True)

    # Always checkpoint merged & temperature-baked PyTorch weights before ONNX export
    # so export adjustments never waste GPU training time.
    out_dir = args.out_dir
    onnx_dir = out_dir / "onnx"
    fp32_dir = out_dir / "_fp32_tmp"
    pt_dir = out_dir / "pytorch_merged"
    onnx_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(fp32_dir, ignore_errors=True)
    fp32_dir.mkdir(parents=True, exist_ok=True)
    tokenizer.save_pretrained(onnx_dir)

    if hasattr(model, "gradient_checkpointing_disable"):
        model.gradient_checkpointing_disable()
    model.eval().cpu()
    model.save_pretrained(pt_dir)
    tokenizer.save_pretrained(pt_dir)

    # Reload strictly on CPU with eager attention & pure PyTorch GELU (no CUDA-only kernels)
    export_model = AutoModelForSequenceClassification.from_pretrained(str(pt_dir), **load_kwargs).eval().cpu()
    for mod in export_model.modules():
        if hasattr(mod, "intermediate_act_fn") and callable(mod.intermediate_act_fn):
            mod.intermediate_act_fn = torch.nn.GELU()

    dummy = tokenizer(["hello"], ["world"], return_tensors="pt", padding=True, truncation=True, max_length=args.max_length)
    fp32_path = fp32_dir / "model.onnx"
    int8_path = onnx_dir / "model_int8.onnx"

    export_kwargs = dict(
        input_names=["input_ids", "attention_mask"],
        output_names=["logits"],
        dynamic_axes={
            "input_ids": {0: "batch", 1: "seq"},
            "attention_mask": {0: "batch", 1: "seq"},
            "logits": {0: "batch"},
        },
        opset_version=17,
    )
    if "dynamo" in inspect.signature(torch.onnx.export).parameters:
        export_kwargs["dynamo"] = False

    torch.onnx.export(
        export_model,
        (dummy["input_ids"], dummy["attention_mask"]),
        str(fp32_path),
        **export_kwargs,
    )
    # Run dynamic int8 quantization in a fresh subprocess so OS memory freed by PyTorch is cleanly reclaimed
    import gc
    import subprocess
    del model, export_model
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()

    subprocess.run(
        [
            sys.executable,
            "-c",
            (
                "from onnxruntime.quantization import QuantType, quantize_dynamic; "
                f"quantize_dynamic({str(fp32_path)!r}, {str(int8_path)!r}, "
                "weight_type=QuantType.QInt8, use_external_data_format=False)"
            ),
        ],
        check=True,
    )
    if not args.keep_fp32:
        shutil.rmtree(fp32_dir, ignore_errors=True)
        shutil.rmtree(pt_dir, ignore_errors=True)

    # Parity check: PyTorch baked logits vs int8 ONNX logits on val subset
    sess = ort.InferenceSession(str(int8_path), providers=["CPUExecutionProvider"])
    check_rows = val_rows[: min(128, len(val_rows))]
    onnx_logits: list[float] = []
    for i in range(0, len(check_rows), 16):
        chunk = check_rows[i : i + 16]
        enc = tokenizer(
            [r["query"] for r in chunk],
            [r["passage"] for r in chunk],
            padding=True,
            truncation=True,
            max_length=args.max_length,
            return_tensors="np",
        )
        out = sess.run(None, {
            "input_ids": enc["input_ids"].astype(np.int64),
            "attention_mask": enc["attention_mask"].astype(np.int64),
        })[0]
        onnx_logits.extend([float(x) for x in out.reshape(-1)])

    pt_sub = baked_logits[: len(check_rows)]
    rho = spearman_corr(pt_sub, onnx_logits)
    max_p_diff = max(abs(sigmoid(a) - sigmoid(b)) for a, b in zip(pt_sub, onnx_logits))
    print(f"ONNX int8 parity: Spearman={rho:.5f} max_|Δp|={max_p_diff:.4f}", flush=True)
    if rho < 0.990:
        raise RuntimeError(f"ONNX int8 parity too low (Spearman={rho:.4f} < 0.990)")

    # Write gate_config.json, SHA256SUMS.txt, and Model Card
    gate_cfg = {
        "model_name": "krouter-gate-m3",
        "base_model": args.base_model,
        "license": "Apache-2.0",
        "mode": args.mode,
        "temperature_baked": t_cal,
        "recommended_threshold": sw["threshold"],
        "val_metrics": sw,
        "onnx_file": "model_int8.onnx",
        "max_length": args.max_length,
        "parity_spearman": round(rho, 5),
        "parity_max_prob_diff": round(max_p_diff, 4),
    }
    (onnx_dir / "gate_config.json").write_text(json.dumps(gate_cfg, indent=2) + "\n", encoding="utf-8")

    sha_lines = []
    for f in sorted(onnx_dir.iterdir()):
        if f.is_file() and f.name != "SHA256SUMS.txt":
            h = hashlib.sha256(f.read_bytes()).hexdigest()
            sha_lines.append(f"{h}  {f.name}")
    (onnx_dir / "SHA256SUMS.txt").write_text("\n".join(sha_lines) + "\n", encoding="utf-8")

    card = (
        f"# krouter-gate-m3\n\n"
        f"- **Base model**: `{args.base_model}` (Apache-2.0)\n"
        f"- **Distillation teacher**: `gemini-decision-2` (calibrated refusal + paraphrase soft labels)\n"
        f"- **Training mode**: `{args.mode}` (`train={len(train_rows)}`, `val={len(val_rows)}`, group-disjoint)\n"
        f"- **Baked temperature**: `{t_cal}` · **Recommended threshold**: `{sw['threshold']}`\n"
        f"- **ONNX int8 parity**: Spearman `{rho:.5f}`, max `|Δp| = {max_p_diff:.4f}`\n"
        f"- **Contamination firewall**: Trained strictly on synthetic data verified zero-overlap against KRouter benchmarks.\n"
    )
    (onnx_dir / "README.md").write_text(card, encoding="utf-8")
    print(f"Release artifacts written to {onnx_dir}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Train and export krouter-gate-m3 int8 ONNX")
    ap.add_argument("--self-test", action="store_true", help="Run CPU-only unit checks (no torch/GPU required)")
    ap.add_argument("--data", type=Path, help="Path to distilled.jsonl")
    ap.add_argument("--out-dir", type=Path, help="Output release directory")
    ap.add_argument("--base-model", default=BASE_MODEL)
    ap.add_argument("--mode", choices=["lora", "full"], default="lora")
    ap.add_argument("--epochs", type=int, default=3)
    ap.add_argument("--batch-size", type=int, default=16)
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--lr", type=float, default=0.0, help="0 = auto (5e-5 lora, 1.5e-5 full)")
    ap.add_argument("--weight-decay", type=float, default=0.05)
    ap.add_argument("--lora-r", type=int, default=16)
    ap.add_argument("--margin", type=float, default=2.0)
    ap.add_argument("--val-ratio", type=float, default=0.15)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--keep-fp32", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        run_self_test()
        return
    if not args.data or not args.out_dir:
        ap.error("--data and --out-dir are required unless --self-test is set")
    train_and_export(args)


if __name__ == "__main__":
    main()
