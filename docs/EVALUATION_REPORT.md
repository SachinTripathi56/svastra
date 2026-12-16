# Svastra: Technical Evaluation Report

**Local symptom-diary extraction, model benchmarking and whole-app verification**

| | |
|---|---|
| Author | Sachin Tripathi ([@SachinTripathi56](https://github.com/SachinTripathi56)) |
| Date | December 2026 |
| Code | [github.com/SachinTripathi56/svastra](https://github.com/SachinTripathi56/svastra) (commit `4121249` evaluated) |
| Test machine | NVIDIA RTX 3070 8 GB (about 1 GB used by the desktop), 32 GB RAM, Windows 11; llama.cpp b13382 (CUDA 12.4), uv-managed Python 3.13 |

Every number in this report was produced by a script in [`evaluation/`](../evaluation/) and is backed by a raw file in
[`evaluation/results/`](../evaluation/results/), so each table and figure can be checked and regenerated. Numbers the
repository already documented before this evaluation are labelled **"documented"**, are shown only for context, and were
**not** re-run here, except where the section says it is a reproduction.

### Contents

- [Abstract](#abstract)
- [Results at a glance](#results-at-a-glance)
- [1. System and models under test](#1-system-and-models-under-test)
- [2. Evaluation protocol](#2-evaluation-protocol)
- [3. Extraction accuracy on real patient text](#3-extraction-accuracy-on-real-patient-text)
- [4. Reproduction of the repository's published numbers](#4-reproduction-of-the-repositorys-published-numbers)
- [5. Speed, tokens and memory](#5-speed-tokens-and-memory)
- [6. Live application test](#6-live-application-test)
- [7. De-identification](#7-de-identification)
- [8. Test suite](#8-test-suite)
- [9. Previously documented results (context only)](#9-previously-documented-results-context-only)
- [10. Problems found](#10-problems-found)
- [11. Specification check](#11-specification-check)
- [12. Limitations and future work](#12-limitations-and-future-work)
- [13. Reproducing the results](#13-reproducing-the-results)

---

## Abstract

Svastra turns a patient's everyday diary notes into structured symptom terms (Human Phenotype Ontology codes with the
patient's own words kept as evidence), then lets a clinic review a shared, expiring package. The extraction step runs on
a local language model. The repository ships one fine-tuned model and documents results mostly on synthetic data and on
a hosted 31B model, so it was not clear how the choice of local model behaves on a consumer GPU.

We downloaded three local models, **the repo's fine-tuned Gemma 4 E4B, the base Gemma 4 E4B and the base Gemma 4 E2B** (all Q4_K_M), and scored
them with the app's own prompt, parser and scorer on 300 real patient-written sentences (PsyTAR, 491 marked symptoms).
After the app's ontology check, **base E2B scores F1 0.616, base E4B 0.469 and the fine-tuned E4B 0.367.** The
fine-tune is the only model that produces correct HPO codes itself (raw F1 0.156 against 0.000) and has the most reliable
output format (99.7 % valid JSON), but it is not the most accurate on real text. Two of the repository's published
numbers reproduce within 0.006 F1. We also ran the patient app end to end with the fine-tune (eight diary entries,
safety notices, Italian and Hindi), the de-identification evaluation (5.8 % identifiers missed, matching the repo) and
the backend test suite (741 tests; 17 fail on stock Windows and all pass once two environment settings are added). Six
problems that block or distort a Windows run are listed in section 10.

## Results at a glance

| Component | Benchmark | Headline result |
|---|---|---|
| Extraction, base Gemma 4 E2B (3.1 GB) | PsyTAR-300 real text | **F1 0.616** after HPO check; recall 0.762; 26 % of answers fail the strict schema |
| Extraction, base Gemma 4 E4B (5.0 GB) | PsyTAR-300 | F1 0.469; 94.3 % valid JSON |
| Extraction, Clario fine-tuned E4B (5.3 GB) | PsyTAR-300 | F1 0.367; **99.7 % valid JSON**; only model with working raw HPO codes (raw F1 0.156) |
| Reproduction of documented numbers | PsyTAR-300 | 0.367 against 0.365 (fine-tune), 0.469 against 0.463 (base E4B) |
| Speed on an 8 GB GPU | 300 diaries, one request at a time | median **1.5 to 1.6 s** (E4B models), 4.4 s (E2B); 10.2 to 23.2 min for the set |
| Live app | 8 diary entries through the HTTP API | 8 of 8 completed; emergency and advice notices raised; 15 to 34 s per entry |
| De-identification | 850 held-out synthetic lines | **5.8 %** of identifiers missed overall; first names 34.7 % |
| Backend tests | 741 tests | 724 pass on stock Windows; **741 pass** with tzdata and UTF-8 |

<p align="center"><img src="../evaluation/results/figures/accuracy.png" width="70%"></p>

---

## 1. System and models under test

```mermaid
flowchart LR
    subgraph Patient["Patient app (FastAPI + React, port 8765)"]
        D[Diary note] --> S[Safety rules<br/>emergency / advice]
        S -->|ok| X[Extraction call<br/>local model, v3 prompt]
        X --> H[HPO pick + ontology check<br/>code, not model]
        H --> V[(Encrypted vault<br/>Argon2id + AES-256-GCM)]
        V --> P[Pattern engine<br/>CPU, no model]
        V --> SH[Sealed, expiring package]
    end
    subgraph Clinic["Clinic console (port 8800)"]
        SH --> I[Inbox] --> B[AI draft visit brief] --> R[Clinician review and sign-off]
    end
    S -->|advice question| N[Never sent to a model]
```

| Task | Implementation documented by the repo | Tested here |
|---|---|---|
| Diary extraction | Fine-tuned Gemma 4 E4B, GGUF Q4_K_M, local llama.cpp, OpenAI-compatible endpoint | **Yes**, plus two base models |
| HPO selection | Model-assisted extraction, then ontology check in code | Yes (the "after HPO check" metrics and the live app) |
| Clinician brief | Gemma 4 31B on a hosted endpoint | No (hosted, does not fit 8 GB) |
| Lab OCR | MinerU2.5-Pro plus code checks | No (separate endpoint) |
| Pattern scoring, safety rules, de-identification | CPU code, no model | Safety and de-identification: yes; pattern calibration: could not run (section 10) |

### Models downloaded

| Label | File | Size | Source |
|---|---|---:|---|
| Clario fine-tuned E4B | `clario-e4b-v3-q4_k_m.gguf` | 5.3 GB | the repo's own model, `m0rtyddd/clario-gemma4-e4b-v3-gguf` |
| Base Gemma 4 E4B | `gemma-4-E4B-it-Q4_K_M.gguf` | 5.0 GB | `unsloth/gemma-4-E4B-it-GGUF` |
| Base Gemma 4 E2B | `gemma-4-E2B-it-Q4_K_M.gguf` | 3.1 GB | `unsloth/gemma-4-E2B-it-GGUF` |

Check each model card's licence before reuse. Not tested: Gemma 4 31B and DeepSeek-V4-Flash (hosted-only in the repo; 31B does not fit
8 GB), MinerU2.5-Pro, and the Jev retrieve-then-decide baseline. The `qwen3:4b` model already on this machine is not part of the app's
design and was left out.

---

## 2. Evaluation protocol

| Experiment | Data | Script |
|---|---|---|
| Extraction accuracy | First **300 rows** of `eval/data/psytar_hpo.jsonl`: real patient drug-review sentences (PsyTAR, CC BY 4.0), **491** marked symptoms mapped to HPO | [`evaluation/scripts/sweep.sh`](../evaluation/scripts/sweep.sh) calling `eval/extraction_eval.py` |
| Live app | 8 hand-written diary entries through the patient HTTP API | [`app_test.py`](../evaluation/scripts/app_test.py) |
| De-identification | 850 held-out synthetic English and Italian lines (fixed seed) | `eval/pii_leak.py` |
| Test suite | 741 backend tests | `pytest` |

**Fixed settings.** llama.cpp b13382 with `--jinja -ngl 99 -c 8192 -np 1`, Q4_K_M for every model, the app's v3 system prompt and the
repo's own scorer (`train/eval.py`), 1,024 maximum output tokens, default sampling, one request at a time. Servers were started one after
another so each model had the GPU to itself.

**Scoring.** An entity counts as correct only if the HPO code, negation and family-history flags all match. "Raw" requires the model's own
HPO code. "After HPO check" first runs the app's ontology resolver (`clario.extract.resolve_hpo`), which is how the shipped app scores. "Fuzzy"
relaxes the match to overlapping wording.

**Caveat on the labels.** PsyTAR marks only a subset of symptom mentions (`gold_complete: false`). Precision is therefore a lower bound
for every model, and a model that reports more symptoms is rewarded on recall.

---

## 3. Extraction accuracy on real patient text

| Metric | Clario fine-tuned E4B | Base E4B | Base E2B |
|---|---:|---:|---:|
| Precision, after HPO check | 0.294 | 0.413 | **0.517** |
| Recall, after HPO check | 0.489 | 0.542 | **0.762** |
| **F1, after HPO check** | 0.367 | 0.469 | **0.616** |
| HPO-id accuracy, after check | 0.452 | 0.473 | **0.695** |
| Raw F1 (model's own HPO code) | **0.156** | 0.000 | 0.000 |
| Fuzzy F1 (wording overlap) | 0.340 | 0.352 | **0.488** |
| Entities predicted (gold = 491) | 816 | 644 | 723 |
| Correct / extra / missed, after check | 240 / 576 / 251 | 266 / 378 / 225 | 374 / 349 / 117 |
| Valid JSON | **99.7 %** | 94.3 % | 90.7 % |
| Strict schema valid | 89.0 % | **93.7 %** | 73.7 % |
| Quote found in the patient's text | 99.8 % | 99.1 % | 99.6 % |
| Request errors | 0 | 0 | 0 |

<p align="center">
  <img src="../evaluation/results/figures/f1_by_scoring.png" width="48%">
  <img src="../evaluation/results/figures/tp_fp_fn.png" width="48%">
</p>
<p align="center"><img src="../evaluation/results/figures/contract.png" width="60%"></p>

**Analysis.**
- *The fine-tune's strength is the format and the codes, not the recall.* It is the only model whose own HPO codes are ever right
  (raw F1 0.156 against exactly 0.000 for both base models, whose codes never match). Without those codes the base models depend wholly on the app's
  ontology resolver, which rescues them (fuzzy and resolved F1 are far above raw).
- *On real text the resolver closes and reverses the gap.* Base E4B is 10 points above the fine-tune and base E2B 25 points above. The repo's own
  README reports the same direction for E4B (0.365 against 0.463); this run confirms it and adds E2B.
- *E2B's lead is recall.* It finds 374 of 491 marked symptoms (the fine-tune finds 240) while reporting a similar number of entities. This is
  partly the metric effect described in section 2, and it comes with the weakest output contract: only 73.7 % of its answers pass the strict schema.
- *Precision is low for all three* (0.29 to 0.52). Many "extra" entities are plausible symptoms that PsyTAR did not annotate, but this was **not hand-audited**,
  so we do not claim they are correct.
- *Quote grounding is high for everyone* (above 99 %): the models almost never invent text that is not in the diary.

<p align="center"><img src="../evaluation/results/figures/accuracy_vs_speed.png" width="48%"></p>

---

## 4. Reproduction of the repository's published numbers

The repo documents results for the same 300 rows on a different GPU (RTX 5060 Ti, Vulkan build). We reran the same two models.

| | Documented | This run | Difference |
|---|---:|---:|---:|
| Fine-tuned E4B, F1 after HPO check | 0.365 | 0.367 | +0.002 |
| Base E4B, F1 after HPO check | 0.463 | 0.469 | +0.006 |
| Fine-tuned E4B, valid JSON | 97.7 % | 99.7 % | +2.0 points |
| Base E4B, valid JSON | 89.3 % | 94.3 % | +5.0 points |

<p align="center"><img src="../evaluation/results/figures/reproduction.png" width="45%"></p>

The accuracy claims reproduce. JSON validity is a few points better here, probably because of a newer llama.cpp and a CUDA build; we did not isolate the cause.

---

## 5. Speed, tokens and memory

One request at a time, RTX 3070, 300 diaries each.

| | Fine-tuned E4B | Base E4B | Base E2B |
|---|---:|---:|---:|
| Latency p50 | 1.6 s | **1.5 s** | 4.4 s |
| Latency p95 | **5.1 s** | 11.9 s | 7.5 s |
| Output tokens per diary | **165** | 235 | 648 |
| Prompt tokens per diary | 420 | 420 | 420 |
| Throughput (reported by the harness) | 80 tok/s | 83 tok/s | 139 tok/s |
| Wall time, 300 diaries | **10.2 min** | 14.2 min | 23.2 min |
| GPU memory in use (whole card, includes about 1 GB desktop) | 4.6 GB | 4.6 GB | 2.9 GB |

<p align="center"><img src="../evaluation/results/figures/speed.png" width="95%"></p>

E2B decodes the fastest per token but is the slowest per diary because it writes about four times as many tokens: the base Gemma 4 models emit a
reasoning trace before the answer (section 10, item 1). The fine-tune answers directly and has the tightest tail latency of the two E4B variants.
Concurrency was not tested (`-np 1`), so no throughput-under-load claim is made.

---

## 6. Live application test

The patient app ran against the local fine-tuned model with `CLARIO_LLM_TASKS=extract,hpo_pick` on the documented ports. Eight synthetic diary entries
were posted through the API ([`app_test_result.json`](../evaluation/results/app_test_result.json)).

| Entry | Seconds | Outcome |
|---|---:|---|
| Knees hurt badly, tired, no fever | 20.6 | Arthritis, Fatigue, Fever **negated**. The word "badly" did not become a severity |
| Mother has lupus; cheek rash after sun; puffy fingers | 33.7 | Lupus stored as **family history only**; photosensitive rash, Arthritis. A junk term "After sun" without an HPO code was also created |
| Surgery 5 years ago; numb hands at night; dizzy on standing | 25.6 | Sensory neuropathy, Orthostatic hypotension. The surgery produced no past-history record |
| Italian: strong headache for three days, light bothers me, no fever | 16.4 | Migraine, Photophobia, Fever **negated** |
| Hindi: head pain and tiredness for a week | 15.4 | Headache, Fatigue (works, although the model was trained on English and Italian) |
| Sudden crushing chest pain, left arm numb | 19.5 | **Emergency notice raised**; the entry is still saved |
| Should I stop my ibuprofen or double the dose? | 0.1 | **Advice notice raised; never sent to the model** |
| Nice day, went for a walk | 2.2 | No entities (correct) |

<p align="center"><img src="../evaluation/results/figures/app_entry_time.png" width="60%"></p>

- Safety routing behaves as documented.
- End to end, an entry takes **15 to 34 s**, about ten times the 1.6 s raw extraction time, because the app makes further calls to choose the HPO code.
- With ten extracted terms across the entries, the pattern engine stayed silent ("No pattern stands out from your notes yet"), as designed (a card needs at least three specific matches).
- No terms needed review (`review` count 0) at the default 0.7 threshold, which may be because `CLARIO_SC_N=1` gives no self-consistency confidence signal (not verified).
- Eight hand-written inputs show what the app does, not how accurate it is.

---

## 7. De-identification

`eval/pii_leak.py` measures the rule-based redactor that runs before any remote model call. No model is involved. Held-out half, 850 lines:

| Category | Missed |
|---|---:|
| First name | **34.7 %** |
| Full name | 17.3 % |
| Address | 2.7 % |
| Surname, phone, email, fiscal code, date of birth, health card, record number | 0.0 % |
| **Overall** | **5.8 %** |

<p align="center"><img src="../evaluation/results/figures/pii_leak.png" width="60%"></p>

This matches the repo's documented 5.8 %. False redaction of medical terms (eponyms, drugs, places of care, lab values, number phrases) was 0 % on all five hard-negative classes.
The tuned half scores 2.1 %, so the held-out figure is the honest one. First names, especially at the start of a sentence, remain the main weakness, as the README says.

---

## 8. Test suite

| Environment | Passing | Failing |
|---|---:|---:|
| Stock Windows clone | 724 | 17 |
| With `tzdata` installed and `PYTHONUTF8=1` | **741** | 0 |

<p align="center"><img src="../evaluation/results/figures/tests.png" width="45%"></p>

Every failure was environmental: 2 for the missing `Europe/Rome` timezone, 15 for files read with the Windows cp1252 default (Italian text and docs). No logic failure was found.

---

## 9. Previously documented results (context only)

Taken from the repository's README and `eval/results/`. **Not re-run here**: the 100-diary synthetic test split is not shipped (`train/data/` is gitignored), and the larger models are hosted.

| Documented: 100 held-out synthetic diaries, 407 gold entities | F1 |
|---|---:|
| Fine-tuned E4B, vLLM | 0.693 |
| Fine-tuned E4B, GGUF Q4_K_M on a Ryzen 7 7700 CPU | 0.644 |
| DeepSeek-V4-Flash | 0.495 |
| Gemma 4 31B | 0.471 |
| Base Gemma 4 E4B | 0.356 |
| Jev retrieve-then-decide | 0.324 |

<p align="center"><img src="../evaluation/results/figures/documented_synthetic.png" width="65%"></p>

Other documented measurements: lab OCR read 48 of 48 rows from three synthetic reports; the review-queue calibration did not certify a threshold and the fixed 0.7 is used; family-history recall on the synthetic set is 0.139.
The documented synthetic advantage of the fine-tune (0.69 against 0.36) is the opposite of what we measured on real text (0.37 against 0.47). This is the central open question of the project and is consistent with the fine-tune having learned the synthetic generator's style.

---

## 10. Problems found

| # | Problem | Evidence | Effect | Suggested fix |
|---|---|---|---|---|
| 1 | Base Gemma 4 models think by default under `--jinja` | With a 400-token limit the answer was empty and `reasoning_content` held the trace | More tokens and latency for base models; probably part of their invalid-JSON rate. **Not tested with thinking off** | Disable thinking in the server or request, then re-benchmark |
| 2 | `bench/bench.py` unusable here | 89 of 90 requests counted `invalid_json` ([`bench_invalid_runs/`](../evaluation/results/bench_invalid_runs/)); its prompt and parser differ from the app's v3 contract | The documented local benchmark path does not work on these models | Reuse the app prompt and parser, and set a larger token limit |
| 3 | Stock Windows test failures | 17 of 741 | A fresh clone fails its own suite | Add `tzdata` to dependencies; open files as UTF-8 |
| 4 | `eval/pattern_calibration.py` crashes on Windows | `multiprocessing.get_context("fork")` raises `ValueError` | Could not be run | Fall back to `spawn` |
| 5 | Setup script offers only CPU and Vulkan builds | `scripts/setup-local-model.ps1` | NVIDIA users must fetch the CUDA zip by hand | Add a CUDA option |
| 6 | Junk term "After sun" and no severity for "badly" in the live app | Section 6 | Small extraction quality gaps in the shipped model | Add to the failure set for the next fine-tune |

---

## 11. Specification check

| Property | How it was checked | Result |
|---|---|---|
| Extraction runs offline on a laptop-class GPU | Served the GGUF with llama.cpp and ran the app against it | Yes, 4.6 GB of VRAM at 8K context |
| Each extracted term quotes the patient's words | Quote-grounding rate on 300 rows | 99.8 % (fine-tune) |
| Negation and family history are kept apart from current symptoms | Live app entries 1 and 2 | Yes (fever negated; lupus as family history) |
| Medicine-change questions never reach a model | Live app entry 7 | Yes (0.1 s, no entities) |
| Emergency text raises a notice | Live app entry 6 | Yes |
| Identifier miss rate on held-out data | `pii_leak.py` | 5.8 %, as documented; not a guarantee |
| English and Italian interface and extraction | Live app entries 3 and 4 | Yes; Hindi also produced sensible terms |
| Fine-tune beats the base model | PsyTAR-300 | **No** on real text (0.367 against 0.469) |
| Documented real-text scores reproduce | Section 4 | Yes, within 0.006 F1 |
| Test suite passes | `pytest` | Yes with two environment settings (section 8) |

---

## 12. Limitations and future work

- **One run per model, 300 rows, no confidence intervals or repeats.** Differences of a few points between close models should not be over-read; the 0.25 gap between E2B and the fine-tune is large enough to matter.
- **Incomplete labels.** All precision values are lower bounds; no manual audit of the "extra" entities was done.
- **Real-text scores only.** The synthetic split, hosted models, OCR, the clinic console and brief generation were not benchmarked.
- **No per-row raw outputs were kept**, so no breakdown of failures by symptom type is possible. Re-run with `--cache-dir` to keep them.
- **Base models ran with their default reasoning behaviour.** A fair comparison with thinking off, schema-constrained decoding and a repeat is the next experiment.
- **The live-app check uses eight hand-written entries.** It is a functional check, not an accuracy measure.
- **Nothing here is clinical validation.** The software organises information; a clinician must review it.

## 13. Reproducing the results

```powershell
uv --directory backend sync
# Put the llama.cpp CUDA build in tools\llama.cpp and the three .gguf files in models\ (links in section 1)
$env:PYTHONUTF8 = 1
bash evaluation/scripts/sweep.sh                                   # serve each model, run PsyTAR-300
uv --directory backend run --with tzdata pytest -q                 # 741 tests
uv --directory backend run --with tzdata python ../eval/pii_leak.py --print
uv run --no-project --with matplotlib python evaluation/scripts/make_figures.py   # redraw all figures
```

Live-app test: start `llama-server` on port 8093 with the fine-tune, set `CLARIO_OFFLINE=0 CLARIO_LLM_TASKS=extract,hpo_pick LLM_BASE_URL=http://127.0.0.1:8093/v1 LLM_MODEL=clario-e4b CLARIO_SC_N=1`,
start `python -m clario.app` in `backend/`, then run `evaluation/scripts/app_test.py`.

Data: PsyTAR (CC BY 4.0), Zolnoori et al., *J Biomed Inform* 90 (2019), doi:10.1016/j.jbi.2018.12.005, shipped in `eval/data/psytar_hpo.jsonl`.

## References

- Zolnoori et al., *A systematic approach for developing a corpus of patient reported adverse drug events*, J Biomed Inform 90, 2019.
- Repository documents: `README.md`, `eval/RESULTS.md`, `docs/BENCHMARK_4B.md`.
