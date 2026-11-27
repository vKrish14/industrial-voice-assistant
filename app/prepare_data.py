from __future__ import annotations

from app.database.schema import initialize
from app.database.seed import seed_database
from app.rag.embeddings import provision_model
from app.rag.ingestion import index_local_corpus
from app.rag.sample_documents import ensure_sample_documents
from app.rag.vector_store import rebuild_index


def main():
    initialize()
    seed_database()
    count=ensure_sample_documents()
    model=provision_model()
    index_local_corpus()
    chunks=rebuild_index()
    print(f"Sample documents created: {count}")
    print(f"Embedding model ready: {model}")
    print(f"FAISS vectors indexed: {chunks}")
    print("SQLite sample facility: synthetic records only")


if __name__=="__main__": main()
