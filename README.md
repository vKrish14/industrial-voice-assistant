# Offline Industrial Voice Assistant

A laptop-only simulated rotating-machinery maintenance assistant. It records or accepts audio, transcribes with the preserved Oído host engine, parses the query and asset, combines FAISS semantic retrieval with BM25 keyword search and metadata constraints, queries local SQLite using fixed parameterized SQL, prompts the preserved local Qwen model, and can synthesize speech and export a PDF report. The browser and all model servers bind to loopback. The dashboard is explicit that the seeded factory records are synthetic and that no live equipment is connected.

This is a fully integrated academic demonstration stack, not a certified maintenance system. It cannot authorize work, diagnose a real machine, access live sensors, or replace site procedures and OEM manuals. Verify all information with the actual machine documentation and qualified site personnel.

## Reused local assets and model compatibility

The application references existing project files and does not overwrite or duplicate them:

| Component | Reused artifact | Measured identity |
|---|---|---|
| Qwen LLM | `software/phase2_voice_demo/models/Qwen3-0.6B-Q4_K_M.gguf` | 484,220,320 bytes; SHA-256 `9acfc1e001311f34b4252001b626f2e466d592a42065f66571bff3790d4e1b14` |
| llama.cpp | `software/phase2_voice_demo/runtime/llama-server.exe` and adjacent release DLLs | build 11588, commit `7f51953d7`, Windows x86_64 CPU |
| Oído ASR CLI | Built into `software/industrial_voice_assistant/bin/tasr_cli.exe` from the unchanged Phase 1 vendor source | Native Windows host binary; Phase 1 binary and logs remain unchanged |
| Oído English model | `software/vendor/oido/models/nemo8.tnm` | 13,982,621 bytes; SHA-256 `452e332e21f46f161e383a1f26f36294785b2782cb3252928841dd7e6480c68b` |
| Embedding | `sentence-transformers/all-MiniLM-L6-v2` ONNX via FastEmbed 0.7.4 | Downloaded during setup to this app's `data/models/fastembed`; 384 dimensions; model files are cached and runtime is offline-only |
| TTS | Piper 1.8.0; `en_US-ljspeech-medium` voice | Windows Python wheel installed and synthesis smoke-tested; 63,531,379-byte ONNX file, SHA-256 recorded in `TECHNICAL_REPORT.md`; model card retained beside the model |

Qwen GGUF format is loaded by the already-tested llama.cpp runtime. The model was not replaced or altered. It is a small 0.6B smoke-test model, so answer depth and reliability are limited; grounding controls and displayed evidence reduce risk but do not make its output authoritative.

Piper was checked on the actual Windows/Python 3.13 environment: official `piper-tts` 1.8.0 published a `cp39-abi3-win_amd64` wheel, which installed and synthesized a valid WAV. The current OHF Piper engine is GPL-3.0-or-later; the English LJSpeech voice card identifies the training dataset as public domain. Keep `MODEL_CARD` with the voice and review all dependency/voice terms before redistribution. The archived `rhasspy/piper` MIT repository is not the runtime used here. See official [Piper repository](https://github.com/OHF-Voice/piper1-gpl), [Piper licensing](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md), [Piper voice list/model guidance](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/VOICES.md), and [LJSpeech voice card](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD).

The seed documents are authored for this project; they are not copied OEM manuals. They link the applicable U.S. hazardous-energy regulation for safety context. The current OSHA text is at [29 CFR 1910.147](https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147). Imported documents retain their source, license note, path, and SHA-256; the importer is responsible for validating document authority and licensing.

## One-time Windows setup

For an industrial-only checkout, clone this repository and its pinned Oído source submodule. Create a local `.env` from `.env.example`, then set the absolute paths to the existing Qwen model and llama.cpp server. Those existing assets are intentionally not copied into this repository.

```powershell
git clone --recurse-submodules https://github.com/vKrish14/industrial-voice-assistant.git
cd industrial-voice-assistant
Copy-Item .env.example .env
# Edit .env and set IVA_QWEN_MODEL and IVA_LLAMA_SERVER to the existing files.
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\setup.ps1
```

Setup installs pinned direct Python packages into an isolated `.venv`, fetches the ONNX embedding model and Piper voice once, creates the simulated SQLite data, and indexes the sample documents. It checks the expected hashes of the configured Qwen and Oído models. Keep `data/models/piper/MODEL_CARD` with the local installation.

The setup builds Oído's host C CLI natively using MinGW GCC and an application-local POSIX allocation compatibility shim; it compiles the pinned submodule source and writes the binary into the local `bin` directory. The setup does not download Qwen or llama.cpp assets.

Normal inference, speech synthesis, database access, retrieval, browser assets, and local LLM calls do not need the internet. The application sets Hugging Face offline flags at startup and refuses to run if local models are missing. For a clean offline check, finish setup, disable Wi-Fi/Ethernet, then run the assistant and complete an audio and RAG query. That physical network-disconnect test has not yet been performed in this run; see the report.

## Run and stop

One PowerShell command:

```powershell
.\scripts\start.ps1
```

The script starts the local llama.cpp server and FastAPI app, waits for health checks, and opens `http://127.0.0.1:8770`. Use Chrome or Edge and grant microphone permission to localhost.

Stop the app and its child llama.cpp server:

```powershell
.\scripts\stop.ps1
```

Runtime logs are `industrial-assistant.stdout.log`, `industrial-assistant.stderr.log`, and `llama-server.log` in this directory. Service ports are 8770 and 8089, both loopback only.

## Demonstration sequence

1. Start the application and select **Motor M-003** in the asset selector. The dashboard shows its simulated model, specifications, components, faults, and service date.
2. Press **Start recording**, ask “Why is Motor M-003 overheating, and what should I inspect?”, then press **Stop recording**. Or upload an audio file.
3. Review and edit the Oído transcript before submitting it.
4. Select **Retrieve evidence & ask local Qwen**. The dashboard shows parsed intent/asset, the locally retrieved manual sections with page/channel/rank scores, SQL maintenance records, response, limitations, and separate ASR/RAG/LLM timings.
5. Use **Read answer** to render local Piper speech. The browser audio player provides play/pause/stop controls.
6. Use **Export PDF report** to save the local report.
7. Try the unsupported-information check: ask for an invented live winding temperature. The assistant must state that no live reading/evidence is available rather than claim a value.
8. Demonstrate maintenance history using “Show the maintenance history of Motor M-003.” All returned sample rows are labeled simulated.

## Dashboard functions

- Voice recording, audio-file upload, local Oído transcription, editable transcript, explicit submit.
- Asset list/filter/details for motors, pumps, gearboxes, and rotating shafts.
- Intent/entity extraction for asset ID, equipment class, component, symptom, code, query intent and relative time range; ambiguous asset-specific requests ask for clarification.
- PDF, DOCX, TXT, CSV, and Markdown import. PDF page numbers and document section headings are retained; chunks overlap 180 characters with a target of 1,150 characters. CSV rows are indexed individually.
- Chunk metadata: document ID/name/type, machine category, model, component, fault category, section, page, source path, hash, source and license note.
- Hybrid retrieval with category filtering, normalized FAISS inner-product semantic search, BM25 (`k1=1.5`, `b=0.75`), and reciprocal-rank fusion (`k=60`). Scores and channels are displayed. Embeddings live in SQLite and FAISS; unchanged documents are not re-embedded.
- SQLite contains equipment categories, machines, components, fault codes, machine faults, maintenance records/activities, inspection records, machine specifications, incidents, imported-document metadata and cached chunks. All natural-language data access uses fixed query templates; the LLM has no SQL execution tool.
- The knowledge management page uploads, reindexes, lists and removes imported docs and their chunks/index rows. Original starter docs cannot be deleted in the UI.
- Session PDF reports and a local recording delete control; `IVA_KEEP_RECORDINGS=0` disables WAV retention after ASR. Default is enabled.

## Validation commands

Run automated tests:

```powershell
cd 'C:\path\to\industrial-voice-assistant'
$env:HF_HUB_OFFLINE='1'; $env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run the 30-question manual-label retrieval evaluation and save per-query CSV plus summary:

```powershell
.\.venv\Scripts\python.exe evaluation\evaluate_retrieval.py
```

Run the three existing Oído sample transcripts against their Phase 1 reference text and compute WER:

```powershell
.\.venv\Scripts\python.exe evaluation\evaluate_asr.py
```

Results are in `evaluation/results.csv`, `evaluation/benchmark_summary.md`, `evaluation/asr_results.csv`, and `validation_results.txt`. See [TECHNICAL_REPORT.md](TECHNICAL_REPORT.md) for measured integration checks, asset hashes, offline-test limits and the final recommendation. Latencies are this host's single-run measurements, not an industrial performance guarantee.

## Troubleshooting

- **Setup reports mismatched hashes:** stop. The app deliberately does not silently accept a changed Phase 2 Qwen or Oído model. Review current asset provenance before editing the expected value.
- **Oído build failure:** confirm `gcc --version` works in PowerShell and preserve `software/results/tasr_cli` plus `software/vendor/oido/models/nemo8.tnm`. Uploaded/recorded input is normalized to 16 kHz, mono, PCM16 WAV; silence/very short clips are rejected.
- **Microphone failure:** allow microphone permission for `http://127.0.0.1:8770`, check Windows input settings, and retry.
- **Embedding/voice missing:** rerun setup while online; inference itself does not download models.
- **Qwen fails:** check `llama-server.log`, free RAM, and the local path under Phase 2. This reused model is intentionally not overwritten.
- **Wrong asset selected:** clear the selection and select the correct ID; asset-specific requests do not silently default to an asset.

## Known limits

- No actual factory manuals, sensors, machine telemetry, maintenance records, or manufacturer tolerances were supplied. Starter documents are generic original guidance and all work orders are synthetic.
- The dataset is small and authored for demonstration; retrieval metrics only measure the 30 labeled questions. They do not prove industrial technical correctness.
- The selected existing 0.6B Qwen can produce shallow or malformed answers. JSON structure is validated, but expert review is still needed; no automated correctness benchmark is claimed.
- Only three existing generated WAVs are available for ASR WER; the host compatibility shim is specific to this Windows build and is not part of the ESP32 firmware.
- A true no-network/disconnected-Wi-Fi run, live human microphone turn, manual TTS listening check, and human-reviewed LLM correctness scoring remain explicit acceptance checks.
