Local AI Symptom Diary & Clinical Review Platform
A privacy-oriented symptom diary and clinician review workspace. The application converts a patient's everyday notes into structured symptom information, keeps the original wording as evidence, and allows the patient to share a time-limited package with a clinic before an appointment.

The clinic can use the shared information to prepare a draft visit brief. The brief is explicitly marked as an AI draft until a clinician reviews, edits, and signs it.
Safety notice: This software organizes information. It does not diagnose, recommend treatment, or replace professional medical care. AI-generated content must be reviewed by a qualified clinician before clinical use.

Demo-data notice: Use synthetic data only in demo environments. Do not enter real patient or health information into an unapproved deployment.

Contents
- Overview
- Features
- Architecture
- Model testing and benchmarking
- Privacy and safety
- Data and knowledge base
- Evaluation results currently documented
- Requirements
- Run locally on Windows
- Run with another local model
- Run in deterministic offline mode
- Run tests
- Deployment
- Roadmap
- Project documentation
- Licences and third-party notices
Overview
People living with persistent, rare, or difficult-to-describe symptoms may have months of notes, test reports, and prior medical history by the time they reach a specialist. Important details can be difficult to recall during a short appointment.

This project is designed to help with two parts of that process:
1. Patient-side capture: organize diary entries, symptom descriptions, past events, and lab reports into a structured record that remains traceable to the patient's original words.
2. Clinic-side review: let a clinician review a shared record and use it to prepare a concise visit brief, while retaining human control over the final document.
The EURORDIS Rare Barometer survey of 6,507 people living with a rare disease in 41 European countries reported an average time to diagnosis of 4.7 years. Approximately 4.3 years elapsed between first medical contact and confirmed diagnosis (European Journal of Human Genetics, 2024). This project focuses on improving information capture before a visit and review during the appointment.
Features
Patient application
- Diary-to-terms extraction: converts plain-language notes into structured symptom terms, including Human Phenotype Ontology (HPO) references where supported. Each extracted term retains a quote from the patient's note.
- Patient correction: patients can reject an extracted term using the “Not right” action.
- Uncertainty handling: uncertain results are flagged for review rather than silently treated as confirmed.
- Past-event handling: historical events (for example, surgery several years ago) are stored as past history rather than counted as current symptoms. See backend/clario/past.py.
- Lab report import: PDFs and photos can be processed with OCR. Readings that fail validation are held for review.
- Controlled sharing: the patient chooses a time period and sends a sealed, expiring package to a clinic.
- Second-opinion sharing: the application separates patient-provided facts from a previous clinician's conclusions so that a new clinician can initially review the facts independently.
- English and Hindi interface: the current interface includes English and Hindi (हिन्दी).
Clinic console
- Package inbox: receives sealed patient packages.
- Lab-value checks: compares extracted values with source text, units, plausible ranges, printed reference ranges, and flags. Failed checks are sent to a review queue with the reason and a crop of the source row.
- Specialty selection: general practice, rheumatology, and nephrology options reorder or filter relevant brief content using code-based HPO organ-system mapping.
- AI-generated visit brief: creates a one-page PDF marked “AI draft, not reviewed”.
- Line-by-line review: clinicians can edit, remove, or add brief items. Citation and language checks identify lines that need attention.
- Clinician sign-off: only after review and signing does the final PDF carry the “Reviewed and signed by” information.
- Second-opinion comparison: after the new clinician signs their own brief, the application can compare it with a previous opinion and highlight disagreements.
Synthetic demo
The demo workflow includes a synthetic patient and sample lab reports. Loading the demo patient again replaces the existing demo record instead of duplicating it. The demo data must not be mistaken for real patient information.
Architecture
The application has two main modes:
Patient application (FastAPI + React)          Clinic console (FastAPI + React)
--------------------------------------         --------------------------------
Encrypted diary vault                          Inbox of sealed patient packages
HPO validation and symptom patterns            Lab review and clinician workflow
Local or configured model extraction           Pseudonymised brief generation
Lab report OCR                                  Human review, editing and signing
          |                                                ^
          |             sealed, expiring package           |
          +----------------------------------------------->+
Model and service flow
The original implementation supports the following model paths:
Task	Implementation documented in this repository
Diary extraction	Fine-tuned Gemma 4 E4B through a local llama.cpp OpenAI-compatible server; an alternative hosted path is also present
HPO selection	Model-assisted extraction followed by application-side ontology checks
Clinician brief	Gemma 4 31B through an OpenAI-compatible hosted endpoint in the documented demo configuration
Lab OCR	MinerU2.5-Pro through a configured endpoint, followed by code-based table/value checks
Symptom-pattern scoring	CPU-based application logic; no model call required
The application uses an OpenAI-compatible client for configured model endpoints. Actual support for a particular model depends on its chat-template, JSON/output behaviour, context length, and compatibility with the configured inference server.
Model testing and benchmarking
A key goal for ongoing development is to test multiple locally downloaded models using the same task definitions and evaluation data. Do not assume that a model is supported merely because it can be downloaded: first verify that the model can be served by the selected inference runtime and can follow the application's output contract.
Model-agnostic testing approach
For each model you want to test:
1. Download the model and check its model-card licence and usage restrictions.
2. Start it with a compatible local inference runtime (for example, llama.cpp or vLLM, depending on model architecture and hardware).
3. Expose an OpenAI-compatible API endpoint where supported.
4. Configure the application's model URL, API key placeholder, and model identifier through environment variables.
5. Run the same extraction/evaluation inputs against that model.
6. Save the model name, exact revision, quantization, runtime, hardware, prompt/configuration, test-set identifier, and result file.
7. Compare structured-output validity, extraction precision/recall/F1, quote grounding, latency, and resource usage.
Example environment configuration:
LLM_BASE_URL=http://127.0.0.1:8093/v1
LLM_API_KEY=local
LLM_MODEL=your-local-model-id
These are configuration examples, not a guarantee that every model will work with the current application. Check .env.example and the backend model-client implementation for the exact variables and task routing used by your checkout.
Keep comparisons fair
- Use the same held-out inputs and labels for every model.
- Keep prompts, decoding settings, post-processing, and ontology checks consistent where possible.
- Report raw model output separately from application-validated output.
- Record failed, empty, malformed, or truncated responses; do not silently discard them.
- Report model/runtime/hardware details and quantization.
- Do not compare latency measured under different batching or concurrency settings as if it were directly equivalent.
- Keep synthetic-data results separate from results on real-world text.
- Do not present synthetic benchmark scores as clinical validation.
Current benchmark scripts and result locations
The existing repository documents evaluation and result-generation utilities under:
- eval/
- eval/results/
- eval/RESULTS.md
- eval/make_results_md.py
- eval/extraction_eval.py
- docs/BENCHMARK_4B.md
The current evaluation schema is defined in backend/clario/schemas/extraction_v3.json. Review the scripts before extending them to new models; model-specific adapters or prompt adjustments may be needed.
Privacy and safety
Data protection mechanisms documented in the application
- The patient vault uses Argon2id and AES-256-GCM encryption, with no recovery mechanism by design.
- Direct identifiers are replaced with placeholders using deterministic rules before remote model calls.
- The redaction logic does not rely on an LLM.
- Model calls are recorded in a hash-chained log.
- Shared packages contain selected diary entries and confirmed terms for a chosen period, are sealed to the clinic's X25519 key, and expire.
- Dates in the clinic brief prompt are converted to relative day numbers when pseudonymised.
- The clinic brief is marked as sent pseudonymised when a remote model is used.
- The patient-facing experience is designed not to present condition names as diagnoses.
Important privacy limitations
The documented redaction evaluation is not a guarantee that all identifying information will be removed. On the reported synthetic English and Italian test set, the strictly held-out identifier miss rate was 10.8%. A later set of fixes reduced the reported rate to 5.8%, but those fixes were selected after reviewing test failures, so that figure is optimistic. First names at the beginning of a sentence and names absent from the lexicon were identified as a major gap.

Scanned images and photos are sent without image redaction in the documented workflow. The preview should be checked to understand exactly what text is sent to a remote model.

Do not use this implementation with real patient data until privacy, security, hosting, consent, retention, access control, and regulatory requirements have been independently assessed. A software disclaimer is not a substitute for legal or clinical review.
Safety mechanisms
Risk	Documented mechanism
Unsupported extraction	Extracted terms must quote text present in the diary; HPO identifiers are checked against ontology candidates
Sensitive data	Encrypted vault, rule-based pseudonymisation, sealed expiring shares, hash-chained model-call log
Uncertain results	Low-confidence terms are flagged for human review
High-risk content	Emergency descriptions trigger a notice; a validator rejects diagnostic or prescriptive language in generated text
Human oversight	Clinicians review lab readings and edit/sign the brief before it is treated as reviewed
Relevant implementation files include backend/clario/extract.py, backend/clario/knowledge.py, backend/clario/patterns.py, backend/clario/brief.py, backend/clario/vault.py, backend/clario/privacy.py, backend/clario/share.py, backend/clario/review.py, and backend/clario/safety.py.
Data and knowledge base
Extraction task
The structured extraction task is defined in:

backend/clario/schemas/extraction_v3.json

The schema covers symptom spans, HPO identifiers, negation, family history, onset, severity, and optional confidence.
Synthetic training data
The documented data generator is train/synth.py. It uses HPO terms and phenotype.hpoa annotations to generate layperson phrasings, including English and Italian entries, family-history cues, onset and severity cues, life-event distractors, and hard negatives. train/prep.py splits data by source disease to avoid placing the same disease in multiple splits.

The documented v3 dataset contains 2,992 rows:
- Training: 2,392
- Validation: 300
- Test: 300
The dataset is published at m0rtyddd/clario-synth-v3. Check its dataset card and licence before using it.
Knowledge base
The shipped knowledge base is documented as containing:
- 19,178 HPO terms
- 12,820 annotated diseases
- 8,465 OMIM entries
- 4,355 ORPHA entries
It is compiled into backend/clario/data/knowledge.json.gz by backend/scripts/build_knowledge.py.

The Human Phenotype Ontology requires citation and use in accordance with its licence and release terms: HPO.
Evaluation results currently documented
The values below are historical results reported by the repository's existing evaluation files. They are not claims that every model or runtime will reproduce them.
Diary extraction: 100 held-out synthetic test diaries
The reported test set contains 100 disease-disjoint synthetic diaries and 407 gold entities. A prediction is counted as correct only when the HPO code, negation, and family-history flags match. The table reports results after the application's HPO validation.
Model/configuration	Precision	Recall	F1
Fine-tuned E4B, vLLM	0.693	0.693	0.693
Fine-tuned E4B, training evaluation	0.686	0.688	0.687
Fine-tuned E4B, GGUF Q4_K_M on Ryzen 7 7700 CPU	0.648	0.641	0.644
DeepSeek-V4-Flash	0.478	0.514	0.495
Gemma 4 31B	0.459	0.484	0.471
Base Gemma 4 E4B	0.349	0.364	0.356
Jev, retrieve-then-decide	0.335	0.314	0.324
Source result files are in eval/results/, including extraction_ft-e4b-vllm-test100.json, extraction_ft-e4b-q4km-ryzen-test100.json, extraction_tf-deepseek-v4-flash-test100.json, and extraction_tf-gemma-4-31b-it-test100.json.

On all 300 synthetic test rows, the repository reports F1 after HPO checking of 0.701 for the fine-tuned E4B and 0.353 for the base E4B. Family-history recall is a documented weakness (0.139 on the 300-row evaluation).
Real-text evaluation: PsyTAR
The repository also reports an evaluation on 300 real patient-written drug-review sentences, with 491 marked symptoms. The results show that the fine-tune's synthetic-data advantage does not transfer to the reported real-text F1 after HPO checking:
Metric	Fine-tuned E4B	Base Gemma 4 E4B
Valid JSON responses	97.7%	89.3%
Terms quoted from patient wording	99.7%	98.8%
Raw F1 on model HPO codes	0.150	0.009
Recall after HPO check	0.475	0.515
F1 after HPO check	0.365	0.463
The PsyTAR evaluation used GGUF Q4_K_M builds and an NVIDIA RTX 5060 Ti for evaluation speed. The source notes that the dataset's symptom annotations cover only a subset of symptom mentions. See eval/results/ and train/psytar_hpo.py.
Other reported measurements
- Review queue: a Gemma 4 31B self-consistency evaluation over five samples did not certify a threshold that met the tested error guarantees; the application retained its fixed 0.7 threshold.
- Hosted brief benchmark: the documented Gemma 4 31B endpoint benchmark reports extraction and brief throughput/latency in eval/results/bench_tf-gemma4-31b.json.
- Lab OCR: MinerU2.5-Pro with code-based table reading extracted 48 of 48 rows from three synthetic sample reports in the documented run.
- Brief reading-time proxy: for one synthetic demo patient, the shared record contained 939 words and the generated summary/timeline/questions contained 128 words. This is a text-volume proxy, not a measured clinical time saving.
- Pattern engine: a CPU-only simulation of 1,200 synthetic patients measured ranking behaviour against the shipped annotation knowledge base. It is not clinical validation.
For full methodology, caveats, and source files, see eval/RESULTS.md and docs/BENCHMARK_4B.md.
## Evaluation and proof (local model benchmark, December 2026)

Full methodology, analysis and problems found: [docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md). Raw results and scripts: [evaluation/](evaluation/).

Three local models (Q4_K_M, llama.cpp CUDA 12.4, RTX 3070 8 GB, one request at a time) were scored with the app's own prompt and scorer on **300 real patient-written sentences** (PsyTAR, 491 marked symptoms). PsyTAR labels only some symptoms, so precision is a lower bound.

### F1 and accuracy scores (PsyTAR-300)

| Metric | Clario fine-tuned E4B | Base Gemma 4 E4B | Base Gemma 4 E2B |
|---|---:|---:|---:|
| Precision, after HPO check | 0.294 | 0.413 | **0.517** |
| Recall, after HPO check | 0.489 | 0.542 | **0.762** |
| **F1, after HPO check** | 0.367 | 0.469 | **0.616** |
| HPO-id accuracy, after check | 0.452 | 0.473 | **0.695** |
| Raw F1 (model's own HPO code) | **0.156** | 0.000 | 0.000 |
| Fuzzy F1 (wording overlap) | 0.340 | 0.352 | **0.488** |
| Correct / extra / missed (gold = 491) | 240 / 576 / 251 | 266 / 378 / 225 | 374 / 349 / 117 |
| Valid JSON | **99.7 %** | 94.3 % | 90.7 % |
| Strict schema valid | 89.0 % | **93.7 %** | 73.7 % |
| Quote found in patient text | 99.8 % | 99.1 % | 99.6 % |

<p align="center"><img src="evaluation/results/figures/accuracy.png" width="70%"></p>
<p align="center">
  <img src="evaluation/results/figures/f1_by_scoring.png" width="48%">
  <img src="evaluation/results/figures/tp_fp_fn.png" width="48%">
</p>
<p align="center"><img src="evaluation/results/figures/contract.png" width="60%"></p>

### Speed and memory

| | Fine-tuned E4B | Base E4B | Base E2B |
|---|---:|---:|---:|
| Latency p50 / p95 | 1.6 / 5.1 s | 1.5 / 11.9 s | 4.4 / 7.5 s |
| Output tokens per diary | 165 | 235 | 648 |
| Wall time, 300 diaries | 10.2 min | 14.2 min | 23.2 min |
| GPU memory in use (whole card) | 4.6 GB | 4.6 GB | 2.9 GB |

<p align="center"><img src="evaluation/results/figures/speed.png" width="95%"></p>
<p align="center"><img src="evaluation/results/figures/accuracy_vs_speed.png" width="48%"></p>

### Reproduction of the documented scores

| F1 after HPO check | Documented | This run |
|---|---:|---:|
| Fine-tuned E4B | 0.365 | 0.367 |
| Base E4B | 0.463 | 0.469 |

<p align="center"><img src="evaluation/results/figures/reproduction.png" width="45%"></p>

### Documented synthetic-data F1 (100 test diaries; not re-run, the split is not shipped)

| Model | F1 |
|---|---:|
| Fine-tuned E4B, vLLM | 0.693 |
| Fine-tuned E4B, GGUF Q4_K_M (CPU) | 0.644 |
| DeepSeek-V4-Flash | 0.495 |
| Gemma 4 31B | 0.471 |
| Base Gemma 4 E4B | 0.356 |
| Jev retrieve-then-decide | 0.324 |

<p align="center"><img src="evaluation/results/figures/documented_synthetic.png" width="65%"></p>

### Live app, de-identification and tests

| Check | Result |
|---|---|
| Live app, 8 diary entries | 8 of 8 completed; 15 to 34 s each; emergency and advice notices raised |
| De-identification miss rate (held-out) | **5.8 %** overall; first names 34.7 %, full names 17.3 %, addresses 2.7 %, all others 0 % |
| Backend tests | 724 / 741 pass on stock Windows; **741 / 741** with tzdata and `PYTHONUTF8=1` |

<p align="center">
  <img src="evaluation/results/figures/app_entry_time.png" width="48%">
  <img src="evaluation/results/figures/pii_leak.png" width="48%">
</p>
<p align="center"><img src="evaluation/results/figures/tests.png" width="40%"></p>

**Reading this:** the fine-tune has the most reliable output format and the only working raw HPO codes, but on real text the base E2B (F1 0.616) and base E4B (0.469) score higher after the app's ontology check. Base models ran with thinking on; one 300-row run, incomplete labels, no clinical validation.

Requirements
The documented Windows local setup expects:
- uv for Python dependency management
- Node.js 20 or newer
- Approximately 7 GB of free disk space for the documented application/model setup
- At least 8 GB RAM; more memory may be required for larger models
- A CPU suitable for local inference, or a compatible GPU/runtime if using GPU acceleration
The original CPU benchmark reported approximately 23 seconds per diary on an AMD Ryzen 7 7700. Your results will vary with model size, quantization, context length, runtime, and hardware.
Run locally on Windows
The commands below reflect the repository's documented local setup. Run them from the project root.
1. Install application dependencies
uv --directory backend sync
cd frontend
npm install
npm run build
cd ..
Copy-Item .env.example .env
Configure .env using the local model settings described in the next step. Check the comments and variable names in .env.example for the exact options supported by your checkout.
2. Set up the documented local model
The repository includes a setup script for the documented GGUF model and llama.cpp:
.\scripts\setup-local-model.ps1
The script is documented to place llama-server.exe under tools\llama.cpp\ and the GGUF file under models\. The download can be run again if interrupted. Add -Build vulkan if you want to build the Vulkan variant and your system supports it.

If PowerShell blocks script execution, you can run:
powershell -ExecutionPolicy Bypass -File .\scripts\setup-local-model.ps1
3. Start the model server
In terminal 1:
.\scripts\start-model.ps1
The documented server address is:
http://127.0.0.1:8093
The script supports options such as -Gpu with a compatible Vulkan build and -Threads 16 to select CPU threads. Check the script for available options.
4. Test model extraction directly
uv --directory backend run python -m clario.check_model
uv --directory backend run python -m clario.check_model "Since Monday my knees hurt and I feel tired"
The check reports the selected backend, extracted symptoms, HPO codes, and elapsed time.
5. Start the patient application
In terminal 2:
.\run-patient.ps1
Open:
http://127.0.0.1:8765
Use the synthetic demo diary for a first run. The original demo passphrase documented in the source README is svastra-demo-2026; change or replace demo credentials before any non-demo use.
Service ports
Port	Service
8093	Local model server
8765	Patient application
8800	Clinic console
The clinic console can be started in a separate terminal using the documented environment setting:
$env:CLARIO_MODE='clinic'
uv --directory backend run python -m clario.app
The patient application is documented to use model inference for extract and hpo_pick when CLARIO_LLM_TASKS=extract,hpo_pick is configured. Leaving CLARIO_LLM_TASKS empty routes all supported tasks to the configured model. Verify the exact behaviour in the current backend before changing this setting.

The shipped fine-tune was trained on English and Italian diary text. Hindi extraction quality may be lower even though the interface includes Hindi.
Run with another local model
The backend's model client is designed around an OpenAI-compatible API. If your chosen runtime exposes that API, configure the endpoint and model identifier in .env.

For example:
LLM_BASE_URL=http://127.0.0.1:8093/v1
LLM_API_KEY=local
LLM_MODEL=my-downloaded-model
Then start the app using the same application commands.

Important: this configuration only changes the endpoint/model selection. It does not automatically adapt prompts, JSON schemas, chat templates, token limits, or model-specific behaviour. If a model does not return the required structured output, you may need to add a model adapter or adjust its prompt/runtime settings. Validate every change against the extraction schema and test suite.

For each model, keep a record similar to this:
Field	Record
Model name and revision	Exact model ID/revision
File format and quantization	GGUF, safetensors, Q4_K_M, etc.
Runtime	llama.cpp, vLLM, or other
Hardware	CPU, GPU, RAM/VRAM
Context length	Configured context
Endpoint	Local API URL
Prompt/config version	Commit or configuration identifier
Test set	Exact evaluation split
Results	JSON output and generated summary
Do not overwrite previous result files when testing a new model. Give each run a distinct filename so results remain reproducible.
Run in deterministic offline mode
The repository also documents a deterministic fixture mode that exercises the application flow without downloading or starting a model. Its output is not a model result.
cd backend
uv sync
cd ../frontend
npm install
npm run build
cd ..
CLARIO_MODE=patient CLARIO_OFFLINE=1 uv --directory backend run python -m clario.app
The patient application is available at http://127.0.0.1:8765.

For the clinic side, start another terminal:
CLARIO_MODE=clinic CLARIO_OFFLINE=1 uv --directory backend run python -m clario.app
The clinic console is available at http://127.0.0.1:8800.

Set a passphrase of at least 12 characters in the patient app and load the synthetic demo patient.
Run tests
From the project root:
cd backend
uv run pytest -q
cd frontend
npx vitest run
The training test command documented by the repository is:
cd train
../backend/.venv/bin/python -m pytest -q
Deployment
Deployment-related files documented in the repository include:
Purpose	File
Container image	Dockerfile
Public demo stack	deploy/modal/apps.py
Fine-tuned model serving	deploy/modal/serve_model.py
AMD deployment stack	deploy/amd/docker-compose.yml
AMD Caddy configuration	deploy/amd/Caddyfile
Clinic-only stack	deploy/docker-compose.clinic.yml
Private model access/tunnel notes	deploy/amd/tunnel.md
Environment variable reference	.env.example
The documented deployment notes state that vLLM should not be exposed through a public port. Review the deployment files and security settings before exposing any service to a network.

An AMD MI300X deployment runbook is present under deploy/amd/. The source documentation described that path as prepared but not yet run in the environment used for its original benchmark. Do not treat the runbook as proof of a successful deployment.
Roadmap
Items described as future work in the source documentation include:
- Test local inference on Ryzen AI NPU hardware through Lemonade.
- Run clinician brief generation on clinic-controlled accelerator infrastructure.
- Host OCR on an appropriately secured production server.
- Complete deployment and evaluation of a fine-tuned larger model.
- Improve second-opinion handling of conclusions contained in uploaded letters.
- Allow previous conclusions to be shared with a new clinician after the new clinician signs.
- Add more specialty-specific workflows.
- Expand model evaluation across multiple locally downloaded models and real-world language distributions.
Project documentation
Additional technical documentation in the repository:
- docs/PLAN.md — project plan
- docs/API.md — API contract
- docs/COMPLIANCE.md — compliance considerations
- docs/BENCHMARK_4B.md — model benchmark methodology
- docs/SUBMISSION.md — submission notes
- docs/PITCH.md — pitch material
- docs/VIDEO_SCRIPT.md — video script
- DEMO_SCRIPT.md — demo walkthrough
- train/README.md — training instructions
- bench/README.md — benchmark instructions
- eval/RESULTS.md — evaluation results
Licences and third-party notices
This repository contains or depends on third-party software, models, datasets, and ontology resources. Their original licences and notices continue to apply. Review the licence files and model/dataset cards before using, modifying, or redistributing any component.

The source project identifies the following notices and dependencies:
Component	Notice
Repository code	See the repository's LICENSE file. Preserve the existing copyright and licence notice when redistributing code covered by it.
Human Phenotype Ontology	Follow the HPO licence, citation, and version requirements: https://hpo.jax.org
Orphanet annotations	Source information: https://www.orpha.net
OMIM annotations	OMIM trademark and terms: https://omim.org
Gemma 4	Follow the applicable model licence and notices in the official model cards.
PsyTAR (optional evaluation data)	CC BY 4.0; see the dataset's original publication and source terms.
llama.cpp	Follow the project's licence and notices: https://github.com/ggml-org/llama.cpp
Other dependencies	See backend/pyproject.toml and frontend/package.json.
The source repository's LICENSE file and all third-party licence files should be retained. This README intentionally does not remove legal notices or imply that third-party models, datasets, or libraries are owned by this project.
Contributing
Contributions are welcome. Useful areas include:
- Adding and validating local model backends.
- Improving structured-output reliability and schema validation.
- Expanding multilingual symptom extraction evaluation.
- Improving privacy and redaction tests.
- Adding reproducible benchmark reports for different model/runtime/hardware combinations.
- Improving accessibility, documentation, and automated tests.
When contributing model results, include the evaluation inputs, configuration, runtime, hardware, and raw result files so others can reproduce the comparison.
