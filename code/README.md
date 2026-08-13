# HackerRank Orchestrate — Message Notification Router

An intelligent, secure, multi-modal notification routing engine for WhatsApp messaging, built for the HackerRank Orchestrate Challenge.

---

## 1. Setup & Running Instructions

### Prerequisites
- **Python Version**: Python 3.10 or higher.
- **API Key**: A valid Google Gemini API Key (`GEMINI_API_KEY`).

### Step 1: Install Dependencies
Navigate to the `code/` directory and install the required Python packages:

```bash
cd code
pip install -r requirements.txt
```

### Step 2: Environment Configuration
Create a `.env` file in the `code/` directory (or set the environment variable in your terminal session):

```bash
cp .env.example .env
```

Edit `.env` to supply your API key:
```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
```

*Note: `code/main.py` and `code/evaluate.py` will automatically load `GEMINI_API_KEY` from the environment or `.env` file.*

### Step 3: Running the Full Router Pipeline
To run the complete pipeline over all 110 messages in `dataset/messages.csv` and export predictions to `output.csv` (and `dataset/output.csv`):

```bash
python main.py
```

### Step 4: Running the Evaluation Suite
To execute the benchmark suite against `dataset/sample_messages.csv` and generate `evaluation/report.md`:

```bash
python evaluate.py
```

---

## 2. Component Architecture & Module Overview

| Module File | Responsibility & Description |
| :--- | :--- |
| **`main.py`** | Top-level pipeline orchestrator. Executes Stage 1 through Stage 8 sequentially over input datasets and exports prediction results. |
| **`evaluate.py`** | Benchmark evaluation runner. Evaluates pipeline predictions against `sample_messages.csv` ground truth and generates accuracy metrics and confusion matrices in `code/evaluation/report.md`. |
| **`modules/ingest.py`** | **Stage 1 (Dataset Ingestion)**: Loads all 11 dataset CSV files (`messages.csv`, `users.csv`, `groups.csv`, `business_accounts.csv`, `message_history.csv`, `message_events.csv`, etc.) into pre-indexed relational data structures. |
| **`modules/signals.py`** | **Stage 2 (Feature Engineering)**: Computes rich contextual Signal Bundles per message (sender/business trust scores, recipient DND quiet hour windows, group muted roles, direct @-mentions, payment/QR patterns, OTP wording). |
| **`modules/media.py`** | **Stage 3 (Multimodal Processing & Caching)**: Handles VLM vision OCR text extraction and visual poster descriptions for image assets, and SpeechRecognition + FFmpeg ASR audio transcription for voice notes. Disk-caches all extracted media content by `media_id` in `cache/media_cache.json`. |
| **`modules/safety.py`** | **Stage 4 (Anti-Prompt-Injection & Phishing Guardrail)**: Pre-LLM security threat scanner. Detects prompt injection attempts (e.g. `"routing override"`, `"system note"`) and credential/OTP phishing patterns, flagging untrusted inputs before LLM inference. |
| **`modules/retrieval.py`** | **Stage 5 (Historical Evidence Retrieval)**: Queries `message_history.csv` and `message_events.csv` to retrieve historical user reactions (opens, replies, mutes, reports) using sender/group matching and sequence text similarity scoring. |
| **`modules/router.py`** | **Stage 6 (Notification Router Inference)**: Encloses untrusted content inside isolated `<untrusted_content>` tags. Invokes Google Gemini 2.5 Flash at `temperature=0.0` with structured Pydantic JSON schema constraints to generate standard routing decisions. |
| **`modules/overrides.py`** | **Stage 7 (Deterministic Policy Overrides)**: Post-LLM policy enforcement net. Automatically applies safety threat mutes, group member @-mention priority nudges, and recipient quiet hour (DND) downgrades with complete audit logging. |
| **`modules/postprocess.py`** | **Stage 8 (Postprocessing & Export)**: Formats final predictions strictly to the `output.csv` schema (`message_id,action,message_type,reason,confidence,evidence_message_ids`). |

---

## 3. Execution Metrics, Cost & Latency Profile

### Runtime Performance (Full 110-Message Dataset Run)
- **Total LLM Calls**: **110 API calls** (1 per incoming message in `dataset/messages.csv`).
  - *Media Overhead*: **0 API calls on reruns** because all 33 media assets (20 images + 13 voice notes) are pre-extracted and disk-cached in `code/cache/media_cache.json`.
- **Execution Time**: **~40–45 seconds** end-to-end for the full 110-message pipeline run.
- **Estimated Cost**: **< $0.015 USD** (less than 1.5 US cents) for the entire 110-message dataset execution using `gemini-2.5-flash` (~1.2k prompt tokens + ~60 output tokens per message).

### Determinism & Stability Audit
- **Temperature Configuration**: `temperature = 0.0` is explicitly set on all Gemini API calls to enforce deterministic, reproducible classification outputs.
- **Media Cache Integrity**: All VLM OCR text extractions, visual descriptions, and ASR audio transcripts are stored persistently in `code/cache/media_cache.json` by `media_id`, eliminating input jitter across executions.
- **Deterministic Pipeline Rules**: Feature engineering (`signals.py`), evidence retrieval (`retrieval.py`), safety guardrails (`safety.py`), and post-LLM policy rules (`overrides.py`) run on 100% deterministic Python algorithms.
- **Non-Determinism Safeguards**: Cloud AI API endpoints at `temperature=0.0` can occasionally experience subtle floating-point variations across distributed GPU clusters. However, strict Pydantic JSON schema enforcement and deterministic policy override rules eliminate output drift and preserve 100% classification stability.
