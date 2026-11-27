from __future__ import annotations

from pathlib import Path

import faiss
import numpy as np

from app.config.settings import INDEX_ROOT
from app.database.connection import connect

INDEX_FILE=INDEX_ROOT / "chunks.faiss"
MAP_FILE=INDEX_ROOT / "chunk_ids.txt"


def rebuild_index() -> int:
    with connect() as db:
        rows=db.execute("SELECT id,embedding,embedding_dim FROM chunks ORDER BY id").fetchall()
    if not rows:
        if INDEX_FILE.exists(): INDEX_FILE.unlink()
        if MAP_FILE.exists(): MAP_FILE.unlink()
        return 0
    dimension=rows[0]["embedding_dim"]
    vectors=np.vstack([np.frombuffer(row["embedding"],dtype=np.float32) for row in rows])
    faiss.normalize_L2(vectors)
    index=faiss.IndexFlatIP(dimension)
    index.add(vectors)
    faiss.write_index(index,str(INDEX_FILE))
    MAP_FILE.write_text("\n".join(row["id"] for row in rows),encoding="utf-8")
    return len(rows)


def search(vector: np.ndarray,k:int=10) -> list[tuple[str,float]]:
    if not INDEX_FILE.is_file() or not MAP_FILE.is_file():
        return []
    index=faiss.read_index(str(INDEX_FILE))
    ids=MAP_FILE.read_text(encoding="utf-8").splitlines()
    query=vector.reshape(1,-1).astype(np.float32)
    faiss.normalize_L2(query)
    scores,positions=index.search(query,min(k,index.ntotal))
    return [(ids[int(pos)],float(score)) for pos,score in zip(positions[0],scores[0]) if 0 <= pos < len(ids)]
