# Architecture

```mermaid
flowchart LR
  Tech[Technician] -->|microphone / audio upload| UI[Local browser dashboard]
  UI -->|audio WAV| ASR[Oído native Windows host CLI]
  ASR -->|editable transcript| UI
  UI -->|question + explicit asset selection| QU[Structured query understanding]
  QU --> SQL[SQLite fixed parameterized queries]
  QU --> EMB[Local sentence-transformer ONNX embeddings]
  EMB --> FAISS[FAISS semantic search]
  QU --> BM25[BM25 keyword search]
  FAISS --> FUSE[Metadata filters + reciprocal-rank fusion]
  BM25 --> FUSE
  SQL --> PROMPT[Evidence-bounded orchestration]
  FUSE --> PROMPT
  PROMPT --> QWEN[Existing local Qwen GGUF / llama.cpp]
  QWEN --> UI
  UI --> TTS[Piper local voice model]
  UI --> PDF[Local PDF report]
  ADMIN[Document import] --> EXTRACT[PDF/DOCX/TXT/CSV/MD extraction]
  EXTRACT --> EMB
```

All runtime listeners bind to loopback (`127.0.0.1`). User-supplied documents, embeddings, indices, SQLite data, recordings, reports, ASR, LLM and TTS remain on the laptop. Runtime uses the locally provisioned native Windows Oído binary and model; setup may download Python packages and local model artifacts once. Runtime has offline flags and fails if required assets are missing.

## Ranking

The application embeds the query and chunks with `sentence-transformers/all-MiniLM-L6-v2` through FastEmbed/ONNX Runtime, L2-normalizes vectors and searches a local FAISS `IndexFlatIP`. A separate lexical scorer computes BM25 (`k1=1.5`, `b=0.75`) over tokenized chunk text. Metadata category filtering is applied before result fusion. The two ranked lists are merged by reciprocal-rank fusion with `k=60`; vector similarity and BM25 scores are preserved for inspection. A conservative similarity/lexical threshold allows abstention. SQLite retrieval is separate, parameterized and determined from parsed intent/asset ID. The LLM never receives SQL execution capability.

## Evidence provenance

The starter maintenance documents are original project-authored simulated guidance; they are not OEM manuals. OSHA 29 CFR 1910.147 is linked for hazardous-energy context; its text was not copied into the sample documents. Synthetic machine and work-order records are permanently marked `simulated=1`. Imported documents retain filename/hash/source/license metadata supplied by the operator; validate those details before operational use.
