> **Current v4.0+ production model (`KRouter-Gate-2B`, `google/gemma-4-E2B-it` LoRA):** see [**`gemma4_gate/`**](gemma4_gate/README.md) for the complete reproducible dataset builder, 6-gram leakage firewall, Unsloth QLoRA training script, Colab notebook, SHA-256 digests, and local GGUF evaluator. The files in this parent directory belong to the earlier Set 71–72 `krouter-gate-m3` (`568M` ONNX) experiment kept for historical reproducibility.

# `krouter-gate-m3` — Distilled Offline Refusal & Paraphrase Gate

Distills `gemini-decision-2`'s calibrated refusal and paraphrase judgment into **`BAAI/bge-reranker-v2-m3`** (568M, Apache-2.0), exporting a drop-in **~544 MB `int8` ONNX** model that runs 100% locally on CPU (`~315 ms` p50, zero API keys, zero new runtime beyond existing `onnxruntime`).

## Why distill `bge-reranker-v2-m3`?

From Set 71 pre-registered held-out results on `heldout3` (200 Q, 100 zh + 100 en, 0 tuning):

| Mode | Answerable | Refusal | ZH Refusal / Wrong | Overall Wrong | Total Acc |
|---|---:|---:|---|---:|---:|
| Pure lexical (`v3.4.3`) | 102/120 | 47/80 | `13/40` · `34.5%` | 26.1% | 74.5% |
| Base `bge-reranker-v2-m3` (`T=0.15`) | **109/120** | **71/80** | **`36/40` · `6.6%`** | 9.2% | **90.0%** |
| Cloud `gemini-decision-2` (Set 66) | 119/120 | 79/80 | `39/40` · `3.3%` | 1.7% | 99.0% |

Base `bge-reranker-v2-m3` already closes most of the gap with zero training, leaving two clear, teachable error modes:
1. **Zero-overlap oral / cross-lingual paraphrases** (`paraphrase_probe` 24 Q: base passes `8/25` at `0%` wrong; `heldout3` had `9` over-refused answerable queries already inside Top-5).
2. **Same-topic unanswerable near-miss traps** (`heldout3` had `9` false-positive refusals where the note shared the exact topic/keywords but omitted the asked fact).

**Honest physical ceiling:** A 568M single-passage cross-encoder cannot replace 10-page cross-document multi-hop reasoning (LongMemEval multi-hop / BEAM-1M). Its goal is **`>= 95%` total accuracy and `<= 4%` wrong-citation rate** on single-page personal/coding memory rules and honest refusal, completely offline.

## Contamination Firewall (Non-Negotiable)

- **Zero training data may come from or overlap with** `heldout.jsonl`, `heldout2.jsonl.gz`, `heldout3.jsonl.gz`, `vault3/`, `questions_dev3.jsonl`, `paraphrase_probe`, `LongMemEval`, or `LoCoMo`.
- Every candidate training pair must pass `leakage_guard.py` (exact normalized match + char 6-gram / token 4-gram Jaccard `< 0.35`), producing a signed `leakage_audit.json` published alongside model weights.

## Data Recipe (Target: 6,000–8,000 pairs; 40% zh / 40% en / 20% cross-lingual)

Input format (identical to KRouter runtime):
- `query`: user question or terse keyword lookup
- `passage`: `[active|superseded] [Date: YYYY-MM-DD] <title>: <clipped_body>`

Category mix:
- **25% Zero-overlap paraphrase positives (`y=1`)**: colloquial & cross-lingual rephrasings sharing zero content keywords with the note.
- **25% Same-topic unanswerable hard negatives (`y=0`)**: borrows topic/entity words from the note while asking a dimension the note does not state (e.g., parking location note → asking monthly pass price).
- **20% Direct factual positives (`y=1`)**: direct rules, preferences, decisions, and terse keyword lookups.
- **15% Superseded / stale hard negatives (`y=0`)**: `[superseded]` old rules or outdated decisions.
- **15% Cross-topic / daily-log noise negatives (`y=0`)**: realistic distractors from unrelated notes and raw work logs.

## Cost & Compute Budget

| Stage | Where | Estimated Cost | Time |
|---|---|---:|---:|
| Data synthesis (6,000–8,000 pairs) | Local script + Gemini Flash / Claude batch | ~\$0.30–\$1.00 | 10 min |
| Contamination firewall (`leakage_guard.py`) | Local CPU | \$0 | 2 s |
| Teacher soft labels (`gemini-decision-2`, 0 output tok) | API (`$0.10/1M` input) | **~\$0.15** | 3–5 min |
| Fine-tuning + temperature calibration + int8 ONNX export | Single GPU (Colab T4 16 GB LoRA or 4090/L4 24 GB Full) | **\$0–\$1.50** | 15–25 min |
| Blind evaluation (`eval_gate.py`) | Local Apple M2 CPU | \$0 | 2 min |

## End-to-End Pipeline Commands

```bash
# 1. Generate synthetic multi-domain dataset (start with --seed-only to smoke-test, then --expand-llm)
python3 bench/gate_distill/synth_data.py --seed-only --out /tmp/krouter-gate-m3/raw.jsonl

# 2. Enforce zero-leakage firewall against all KRouter benchmarks
python3 bench/gate_distill/leakage_guard.py \
  --in /tmp/krouter-gate-m3/raw.jsonl \
  --out /tmp/krouter-gate-m3/clean.jsonl \
  --audit /tmp/krouter-gate-m3/leakage_audit.json

# 3. Distill calibrated soft probabilities from gemini-decision-2 (resumable, ~$0.15 for 6,000 pairs)
python3 bench/gate_distill/distill_teacher.py \
  --in /tmp/krouter-gate-m3/clean.jsonl \
  --out /tmp/krouter-gate-m3/distilled.jsonl \
  --quarantine /tmp/krouter-gate-m3/quarantine.jsonl

# 4. Fine-tune + temperature-calibrate + export int8 ONNX (run on single GPU: Colab T4 / L4 / 4090)
python3 bench/gate_distill/train_and_export.py \
  --data /tmp/krouter-gate-m3/distilled.jsonl \
  --out-dir /tmp/krouter-gate-m3/release \
  --mode lora   # use --mode full on 24 GB+ GPU

# 5. Evaluate exported int8 ONNX locally vs base bge-reranker-v2-m3 (never tune on heldout3!)
python3 bench/gate_distill/eval_gate.py \
  --model-dir /tmp/krouter-gate-m3/release/onnx \
  --suite blind60   # then once via pre-registered Set 72: --suite heldout3 --allow-heldout
```
