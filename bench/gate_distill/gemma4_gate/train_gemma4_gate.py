#!/usr/bin/env python3
"""Colab L4/A100 QLoRA fine-tuning + GGUF export for `google/gemma-4-E2B-it` (Apache-2.0).

Trains strictly on response token only (answer digit `0..5`) via Unsloth `train_on_responses_only`
so Gemma 4's native bilingual reasoning & world knowledge remain intact while sharpening its
5-page Listwise + Binary refusal & supersession decision boundary.

Exports:
  1. `krouter-gate-gemma4-e2b-q4_k_m.gguf` (full merged LoRA, alpha=1.0)
  2. `krouter-gate-gemma4-e2b-wise65-q4_k_m.gguf` (WiSE-FT 0.35*base + 0.65*LoRA OOD-safe merge)
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import torch
from datasets import Dataset


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def format_chat(tokenizer, prompt: str, label: str | None = None) -> str:
    msgs = [{"role": "user", "content": prompt}]
    if label is not None:
        msgs.append({"role": "assistant", "content": label})
    # Disable thinking tags cleanly for Gemma 4 1-token judge
    try:
        return tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=(label is None),
            enable_thinking=False,
        )
    except TypeError:
        return tokenizer.apply_chat_template(
            msgs,
            tokenize=False,
            add_generation_prompt=(label is None),
        )


def detect_response_marker(tokenizer) -> tuple[str, str]:
    sample = format_chat(tokenizer, "Q_PLACEHOLDER", "0")
    print("[template sample]\n" + repr(sample), flush=True)
    # Standard Gemma chat template markers
    if "<|turn>model\n" in sample:
        # Gemma 4 official turn delimiters
        return "<|turn>user\n", "<|turn>model\n"
    if "<start_of_turn>model\n" in sample:
        return "<start_of_turn>user\n", "<start_of_turn>model\n"
    raise RuntimeError(f"Unrecognized Gemma chat template markers in: {sample!r}")


def evaluate_val(model, tokenizer, val_rows: list[dict], max_n: int = 400) -> dict:
    from unsloth import FastLanguageModel

    FastLanguageModel.for_inference(model)
    sub = val_rows[:max_n]
    ok = pos_ok = pos_tot = ref_ok = ref_tot = wrong = cited = 0
    t0 = time.time()
    for r in sub:
        txt = format_chat(tokenizer, r["prompt"], label=None)
        inp = tokenizer(txt, return_tensors="pt").to(model.device)
        with torch.no_grad():
            out = model.generate(
                **inp,
                max_new_tokens=4,
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        gen = tokenizer.decode(out[0][inp["input_ids"].shape[1]:], skip_special_tokens=True).strip()
        # Extract first digit
        pred = "0"
        for ch in gen:
            if ch.isdigit():
                pred = ch
                break
        gold = str(r["label"])
        if pred == gold:
            ok += 1
        if gold == "0":
            ref_tot += 1
            if pred == "0":
                ref_ok += 1
            else:
                cited += 1
                wrong += 1
        else:
            pos_tot += 1
            if pred != "0":
                cited += 1
                if pred == gold:
                    pos_ok += 1
                else:
                    wrong += 1
    FastLanguageModel.for_training(model)
    return {
        "n": len(sub),
        "total_acc": round(ok / max(1, len(sub)), 4),
        "pos_acc": f"{pos_ok}/{pos_tot}",
        "ref_acc": f"{ref_ok}/{ref_tot}",
        "wrong_rate": round(wrong / max(1, cited), 4) if cited else 0.0,
        "sec": round(time.time() - t0, 1),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", type=Path, required=True)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--base-model", default="unsloth/gemma-4-E2B-it")
    ap.add_argument("--epochs", type=float, default=1.5)
    ap.add_argument("--lr", type=float, default=1.5e-4)
    ap.add_argument("--r", type=int, default=32)
    ap.add_argument("--batch-size", type=int, default=4)
    ap.add_argument("--grad-accum", type=int, default=8)
    ap.add_argument("--max-seq-len", type=int, default=1536)
    ap.add_argument("--wise-alpha", type=float, default=0.65)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    train_rows = load_jsonl(args.data_dir / "train.jsonl")
    val_rows = load_jsonl(args.data_dir / "val.jsonl")
    print(f"[train] loaded train={len(train_rows)}, val={len(val_rows)}", flush=True)

    # Load Gemma 4 E2B via Unsloth
    try:
        from unsloth import FastVisionModel as Loader
        is_vision = True
    except Exception:
        from unsloth import FastLanguageModel as Loader
        is_vision = False

    print(f"[train] Loading {args.base_model} via {Loader.__name__}...", flush=True)
    model, tok_or_proc = Loader.from_pretrained(
        model_name=args.base_model,
        max_seq_length=args.max_seq_len,
        load_in_4bit=True,
    )
    tokenizer = getattr(tok_or_proc, "tokenizer", tok_or_proc)

    inst_part, resp_part = detect_response_marker(tokenizer)
    print(f"[train] response masking markers: inst={inst_part!r}, resp={resp_part!r}", flush=True)

    # Attach LoRA to language layers only (preserve vision/audio frozen & untouched)
    peft_kwargs = dict(
        r=args.r,
        lora_alpha=args.r,
        lora_dropout=0.0,
        bias="none",
        use_gradient_checkpointing="unsloth",
        random_state=2026,
        target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"],
    )
    if is_vision:
        peft_kwargs.update(dict(
            finetune_vision_layers=False,
            finetune_language_layers=True,
            finetune_attention_modules=True,
            finetune_mlp_modules=True,
        ))
    model = Loader.get_peft_model(model, **peft_kwargs)

    # Format dataset
    train_texts = [{"text": format_chat(tokenizer, r["prompt"], r["label"])} for r in train_rows]
    val_texts = [{"text": format_chat(tokenizer, r["prompt"], r["label"])} for r in val_rows]
    train_ds = Dataset.from_list(train_texts)
    val_ds = Dataset.from_list(val_texts)

    from trl import SFTConfig, SFTTrainer
    from unsloth.chat_templates import train_on_responses_only

    sft_cfg = SFTConfig(
        output_dir=str(args.out_dir / "checkpoints"),
        dataset_text_field="text",
        max_length=args.max_seq_len,
        per_device_train_batch_size=args.batch_size,
        gradient_accumulation_steps=args.grad_accum,
        num_train_epochs=args.epochs,
        learning_rate=args.lr,
        warmup_ratio=0.05,
        lr_scheduler_type="cosine",
        weight_decay=0.02,
        bf16=torch.cuda.is_bf16_supported(),
        fp16=not torch.cuda.is_bf16_supported(),
        logging_steps=25,
        save_strategy="no",
        report_to="none",
        optim="adamw_8bit",
        seed=2026,
    )

    trainer = SFTTrainer(
        model=model,
        processing_class=tokenizer,
        train_dataset=train_ds,
        eval_dataset=val_ds,
        args=sft_cfg,
    )
    # Only compute loss on the final assistant answer digit!
    trainer = train_on_responses_only(
        trainer,
        instruction_part=inst_part,
        response_part=resp_part,
    )

    t0 = time.time()
    stats = trainer.train()
    train_sec = round(time.time() - t0, 1)
    print(f"[train] Finished in {train_sec}s | loss={stats.training_loss:.4f}", flush=True)

    # Save LoRA adapter first (tiny ~80 MB safety checkpoint)
    lora_dir = args.out_dir / "lora_adapter"
    model.save_pretrained(str(lora_dir))
    tokenizer.save_pretrained(str(lora_dir))
    print(f"[train] Saved LoRA adapter -> {lora_dir}", flush=True)

    # Evaluate on held-out val subset
    val_metrics = evaluate_val(model, tokenizer, val_rows, max_n=400)
    print("[val metrics]", json.dumps(val_metrics, indent=2), flush=True)

    # Export #1: Full LoRA (alpha=1.0) -> Q4_K_M GGUF
    gguf_full_dir = args.out_dir / "gguf_full"
    print(f"[export] Exporting full LoRA Q4_K_M GGUF -> {gguf_full_dir}...", flush=True)
    model.save_pretrained_gguf(
        str(gguf_full_dir),
        tok_or_proc,
        quantization_method="q4_k_m",
    )

    # Export #2: WiSE-FT OOD-safe blend (scale LoRA adapter scaling by wise_alpha) -> Q4_K_M GGUF
    if 0.0 < args.wise_alpha < 1.0:
        print(f"[export] Scaling LoRA adapters by alpha={args.wise_alpha} for WiSE-FT merge...", flush=True)
        for mod in model.modules():
            if hasattr(mod, "scaling") and isinstance(mod.scaling, dict):
                for k in list(mod.scaling.keys()):
                    mod.scaling[k] = float(mod.scaling[k]) * args.wise_alpha
        gguf_wise_dir = args.out_dir / f"gguf_wise{int(round(args.wise_alpha * 100))}"
        model.save_pretrained_gguf(
            str(gguf_wise_dir),
            tok_or_proc,
            quantization_method="q4_k_m",
        )

    report = {
        "base_model": args.base_model,
        "train_rows": len(train_rows),
        "val_rows": len(val_rows),
        "epochs": args.epochs,
        "lr": args.lr,
        "lora_r": args.r,
        "train_loss": round(float(stats.training_loss), 4),
        "train_sec": train_sec,
        "val_metrics_400": val_metrics,
        "wise_alpha": args.wise_alpha,
    }
    (args.out_dir / "train_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("[ALL DONE]", json.dumps(report, indent=2), flush=True)


if __name__ == "__main__":
    main()
