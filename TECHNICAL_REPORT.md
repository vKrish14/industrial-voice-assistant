# Industrial Voice Assistant — Validation Report

**Core validation:** 2026-11-20; **packaging checks:** 2026-11-27
**Host:** Windows 11 x64, Python 3.13.0, MinGW.org GCC 6.3.0 (32-bit compiler)
**Scope:** Separate laptop application under `software/industrial_voice_assistant`. Existing Phase 1 and Phase 2 assets are referenced, not modified. No Phase 3 directory was present in the inspected project tree.

## Compatibility and retained assets

| Component | Host route | Result / identity |
|---|---|---|
| Oído ASR | Existing vendor C host CLI compiled locally to `bin/tasr_cli.exe` | Built and ran on Windows. Compiler: MinGW.org GCC 6.3.0 (`mingw32`); local shim supplies 16-byte aligned allocations. Vendor source unchanged. |
| Oído model | Existing `software/vendor/oido/models/nemo8.tnm` | 13,982,621 bytes; SHA-256 `452e332e21f46f161e383a1f26f36294785b2782cb3252928841dd7e6480c68b` |
| Qwen | Existing Phase 2 `Qwen3-0.6B-Q4_K_M.gguf` | 484,220,320 bytes; SHA-256 `9acfc1e001311f34b4252001b626f2e466d592a42065f66571bff3790d4e1b14` |
| llama.cpp | Existing Phase 2 `llama-server.exe` | b11588, commit `7f51953d7`, local CPU server on `127.0.0.1:8089` |
| Embeddings | FastEmbed 0.7.4 with local `sentence-transformers/all-MiniLM-L6-v2` ONNX assets | 384-dimensional vectors; cache/index provisioned; inference was run with Hugging Face offline environment flags. |
| Vector retrieval | FAISS CPU 1.13.2 | Local 34-vector FAISS index built from 8 starter documents. |
| Keyword retrieval | In-process BM25 | Local only; BM25 and FAISS ranks combined with reciprocal-rank fusion. |
| Database | SQLite | Local DB, 12 synthetic machines, 24 synthetic maintenance records, 15 synthetic fault scenarios. |
| TTS | `piper-tts` 1.8.0, `en_US-ljspeech-medium` | 63,531,379-byte ONNX voice; SHA-256 `6f52a751e2349abe7a76735eb09dc1875298c77ea2342ffd2fef79ff81b87f22`; synthesis endpoint returned valid WAV. |

Pinned direct Python dependencies: FastAPI 0.121.3, Uvicorn 0.38.0, python-multipart 0.0.20, FAISS CPU 1.13.2, FastEmbed 0.7.4, pypdf 6.4.0, python-docx 1.2.0, ReportLab 4.4.5, Piper TTS 1.8.0, soundfile 0.13.1. Setup builds the application venv and local Oído executable without editing vendor files.

## Commands executed

From the industrial application directory:

```powershell
.\scripts\setup.ps1
.\scripts\start.ps1
Invoke-RestMethod http://127.0.0.1:8770/api/health
```

Validation commands:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
$env:HF_HUB_OFFLINE='1'; $env:TRANSFORMERS_OFFLINE='1'
.\.venv\Scripts\python.exe evaluation\evaluate_retrieval.py
.\.venv\Scripts\python.exe evaluation\evaluate_asr.py
```

The user-facing single-command start and stop scripts are `scripts/start.ps1` and `scripts/stop.ps1`. The server binds to loopback only.

## Measured results

| Check | Actual result | Classification |
|---|---|---|
| Setup and native Oído build | Setup completed; CLI built into app-local `bin`. | Measured build result |
| Unit tests | 9/9 passed, including regression check that synthetic history cannot become a current fault diagnosis. | Measured |
| ASR | Existing 3 WAVs, 19 reference words: corpus WER 1/19 = 0.0526; mean CLI CPU time 1.096 s; median total wall time 1.046 s. q01 and q02 exact; q03 “ice” became “eyes” (1 substitution). | Measured, very small dataset |
| Audio upload → Oído API | q01 WAV accepted and normalized to 16 kHz mono PCM16; transcript `what is the capital of france`; endpoint-reported ASR 712.78 ms. | Measured |
| Hybrid retrieval | 30 authored labeled queries: hit rate 1.000, mean precision@6 0.401, mean recall@6 1.000, MRR 0.928, median retrieval wall time 6.96 ms. | Measured on this host and small corpus |
| Combined troubleshooting API | Motor M-003 overheating query returned sources and structured records; final response states that the current cause is not established. One observed API end-to-end call took 6.34 s; retrieval 235.6 ms; LLM 6.1 ms (endpoint timing excludes some orchestration overhead). | Measured single run |
| Unsupported live value query | Asked for Motor M-003 live winding temperature. Response did not invent a temperature and said no live value was available. | Measured single run |
| Piper synthesis API | HTTP 200; WAV response 2,034,220 bytes. | Measured success; synthesis latency not captured |
| PDF export API | HTTP 200; PDF response 10,384 bytes. | Measured success |
| Runtime health | Qwen, llama server, Oído binary/model, embedding marker, Piper voice and DB all ready; 34 chunks, 8 docs, 12 synthetic machines. | Measured |

Retrieval scores measure matching against this small authored evaluation set; they do not establish industrial answer correctness. ASR WER uses only three existing sample recordings. LLM correctness has not received independent expert review. Peak process RAM and CPU utilization were not captured; do not infer them from the latency numbers.

## Offline evidence and its limits

The embedding/retrieval evaluation ran with `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. App runtime services use local files, localhost endpoints, SQLite, local ONNX inference and the local llama.cpp server. Startup checks require provisioned models and do not trigger model downloads. Setup itself requires internet to install packages and obtain embedding/TTS assets if absent.

The laptop was not physically disconnected from Wi-Fi/Ethernet during this validation. Therefore, **full network-disconnection acceptance is not yet verified**. A browser microphone permission/record/stop session and listening review of generated speech also remain user-side manual checks; file-upload ASR and audio synthesis were verified via endpoints.

## Safety, data and limitations

- The seeded facility, machines, specifications, maintenance records and faults are synthetic. Dashboard and data mark them as simulated.
- Starter technical documents are project-authored generic guidance, not OEM manuals. No real plant documents or telemetry were supplied.
- A response guard prevents troubleshooting answers from turning past simulated work orders into a current diagnosis. This is a containment measure, not proof of LLM correctness; generated steps still require review against the machine manual and site procedures.
- This 0.6B Qwen model can produce shallow or imprecise language. The app does not control equipment and must not be used as a safety authority.
- No external factory data, hardware, or sensor integration was tested or is required by this laptop build.
- Review Piper GPL-3.0-or-later engine terms and the individual voice terms before redistribution.

## Recommendation

**GO for a supervised academic laptop demonstration** of local ASR, hybrid retrieval, simulated SQL history, Qwen response, Piper output and PDF reporting. **NO-GO for real maintenance decisions or claims of fully verified offline acceptance** until an actual network-disconnect demo, human mic/playback review and qualified technical review of answers are completed.

Raw build and evaluation command output is preserved in `validation_results.txt`. See `README.md` for the professor-facing demonstration sequence and `architecture.md` for the component diagram.
