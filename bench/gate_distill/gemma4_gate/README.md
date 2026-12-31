# `KRouter-Gate-2B` (`google/gemma-4-E2B-it` LoRA) — Reproducible Training & Evaluation Kit

This directory holds the full dataset-assembly, leakage-guard, QLoRA fine-tuning, and local GGUF evaluation scripts used to build **`KRouter-Gate-2B`** (`krouter-gate-2b-lora.gguf`, Apache-2.0, `92 MB` F16 LoRA GGUF, served with WiSE-FT `--lora-scaled ...:0.65` on `google/gemma-4-E2B-it` `Q4_K_M`).

## Published Artifacts & SHA-256

| Artifact | Size | SHA-256 |
|---|---:|---|
| Base: `gemma-4-E2B-it-Q4_K_M.gguf` | ~2.9 GB | `740185b21d22ceb83a11c3aa62ad5842ef32c70f6096d756bbee85a1e4ec34b8` |
| Adapter: `krouter-gate-2b-lora.gguf` (alias `krouter-gate-gemma4-e2b-lora-f16.gguf`) | 92 MB | `2f40fa3470dfef823772d37aab680ec65bbf5e330c209d1832a700877ef6c0ce` |

Training/validation split checksums recorded in [`dataset_summary.json`](dataset_summary.json):
- `train.jsonl` (`33,918` rows): `4161473b4a6394ed32de2e2320abc521f9289d6fff027499a882d4f8bc4fe46b`
- `val.jsonl` (`1,200` rows): `1aeb8f65b68043e09d5cbced81e20d934107313966228dcdd116d7ab0ad978c5`

## Files

| File | Role |
|---|---|
| [`synth_v3_special.py`](synth_v3_special.py) | Module C synthetic generator targeting negation positives, superseded premises, threshold/range rules, and 5-page sibling-entity traps across 40 non-overlapping ZH/EN domains |
| [`build_full_dataset.py`](build_full_dataset.py) | Assembles the `35,118`-row Listwise + Binary dataset (`33,918` train / `1,200` val) from SQuAD v2, BoolQ, CMRC2018, DuRetrieval, Module A distilled pairs, and Module C packs, running every row through `../leakage_guard.py` (char 6-gram Jaccard `<= 0.35` against all 915 protected KRouter benchmark items; 2 rows dropped by audit) |
| [`dataset_summary.json`](dataset_summary.json) | Exact composition, category distribution, leakage-audit counts, and SHA-256 digests of the training split used for the released LoRA |
| [`train_gemma4_gate.py`](train_gemma4_gate.py) | Unsloth QLoRA fine-tuning script (`train_on_responses_only`, single-digit response supervision `0..5`) + GGUF export |
| [`colab_train_gemma4_gate.ipynb`](colab_train_gemma4_gate.ipynb) | Turnkey Google Colab L4/A100 notebook that runs `train_gemma4_gate.py` end to end |
| [`eval_finetuned_gemma4.py`](eval_finetuned_gemma4.py) | Exact-template local `llama-server` evaluator for `dev3`, `blind60`, `paraphrase`, and `--allow-heldout` `heldout3` |

## End-to-End Reproduction

```bash
# 1. (Optional) Generate Module C synthetic packs (requires GEMINI_API_KEY)
python3 bench/gate_distill/gemma4_gate/synth_v3_special.py --out bench/gate_distill/gemma4_gate/work/v3_special_packs.jsonl

# 2. Download public corpora (SQuAD v2, BoolQ, CMRC2018, DuRetrieval) into work/raw_open/
#    and assemble train.jsonl + val.jsonl with strict 6-gram leakage firewall:
python3 bench/gate_distill/gemma4_gate/build_full_dataset.py

# 3. Fine-tune LoRA on an L4/A100 GPU (or open colab_train_gemma4_gate.ipynb):
python3 bench/gate_distill/gemma4_gate/train_gemma4_gate.py \
  --train bench/gate_distill/gemma4_gate/work/train.jsonl \
  --val bench/gate_distill/gemma4_gate/work/val.jsonl \
  --out ./out_gemma4_gate

# 4. Serve locally via llama-server with WiSE-FT scale 0.65 and evaluate:
krouter gate enable-2b
python3 bench/reproduce.py --gate-2b
```

## Leakage Boundary

`build_full_dataset.py` imports `bench/gate_distill/leakage_guard.py` and checks every training row against all **915** protected items across `heldout`, `heldout2`, `heldout3`, `questions*`, `vault*`, `paraphrase_probe`, and `blind_eval_60` using a character 6-gram Jaccard threshold of `0.35`. External benchmarks (`LongMemEval`, `LoCoMo`, `HaluMem`, `BEAM`, `entity_isolation`) are never touched during data assembly or training.
