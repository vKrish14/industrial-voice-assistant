from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
from fastembed import TextEmbedding

from app.config.settings import EMBEDDING_MODEL, MODEL_CACHE

READY_MARKER = MODEL_CACHE / "embedding-ready.json"
_INSTANCE: TextEmbedding | None = None


def _model() -> TextEmbedding:
    global _INSTANCE
    if _INSTANCE is not None:
        return _INSTANCE
    if not READY_MARKER.exists():
        raise RuntimeError("Local embedding model is not provisioned. Run scripts\\setup.ps1 while online, then restart in offline mode.")
    os.environ["HF_HUB_OFFLINE"]="1"
    os.environ["TRANSFORMERS_OFFLINE"]="1"
    try:
        _INSTANCE=TextEmbedding(model_name=EMBEDDING_MODEL, cache_dir=str(MODEL_CACHE))
        return _INSTANCE
    except Exception as exc:
        raise RuntimeError(f"Cached embedding model '{EMBEDDING_MODEL}' is unavailable: {exc}") from exc


def provision_model() -> dict:
    global _INSTANCE
    instance=TextEmbedding(model_name=EMBEDDING_MODEL,cache_dir=str(MODEL_CACHE))
    _INSTANCE=instance
    vector=np.asarray(next(instance.query_embed("industrial maintenance embedding check")),dtype=np.float32)
    marker={"model":EMBEDDING_MODEL,"dimension":int(vector.shape[0]),"normalized":"L2 normalized by application","provider":"FastEmbed ONNX Runtime"}
    READY_MARKER.write_text(json.dumps(marker,indent=2),encoding="utf-8")
    return marker


def embed_texts(texts: list[str]) -> list[np.ndarray]:
    if not texts:
        return []
    instance=_model()
    return [np.asarray(v,dtype=np.float32) for v in instance.passage_embed(texts)]


def embed_query(text: str) -> np.ndarray:
    instance=_model()
    return np.asarray(next(instance.query_embed(text)),dtype=np.float32)
