from __future__ import annotations

import time

from app.llm.qwen_client import generate
from app.rag.hybrid_retrieval import retrieve
from app.services.query_understanding import parse_query


def answer(question: str, selected_machine: str | None = None) -> dict:
    question=question.strip()
    if not question:
        raise ValueError("Question cannot be empty")
    start=time.perf_counter()
    parsed=parse_query(question,selected_machine)
    if parsed.clarification:
        return {"status":"clarification_required","parsed_query":parsed.as_dict(),"clarification":parsed.clarification,"answer":None,"sources":[],"structured_records":[],"timings":{"total_ms":round((time.perf_counter()-start)*1000,2)}}
    retrieval_start=time.perf_counter()
    retrieved=retrieve(question,parsed.as_dict())
    retrieval_ms=(time.perf_counter()-retrieval_start)*1000
    if parsed.intent in ("maintenance_history","machine_information") and not parsed.machine_id:
        return {"status":"clarification_required","parsed_query":parsed.as_dict(),"clarification":"Please select or name the machine so I can query its records without assuming an asset.","answer":None,"sources":[],"structured_records":[],"timings":{"retrieval_ms":round(retrieval_ms,2),"total_ms":round((time.perf_counter()-start)*1000,2)}}
    if not retrieved.get("supported") and parsed.intent!="technical_explanation":
        return {"status":"insufficient_evidence","parsed_query":parsed.as_dict(),"answer":{"summary":"The local knowledge base and selected machine records do not contain enough evidence to establish this answer.","possible_causes":[],"recommended_checks":[],"general_information":"","limitations":"No relevant supporting passage or matching structured record was retrieved. This assistant is not connected to live equipment.","needs_clarification":"Provide the machine ID/model, a relevant procedure or manual, and any measured values with units."},"sources":[],"structured_records":[],"timings":{"retrieval_ms":round(retrieval_ms,2),"total_ms":round((time.perf_counter()-start)*1000,2)}}
    llm_start=time.perf_counter()
    generated,llm_ms=generate(question,parsed.as_dict(),retrieved)
    sources=[{key:item[key] for key in ("chunk_id","document","section","page","vector_similarity","bm25_score","rrf_score","channels","metadata")} for item in retrieved.get("evidence",[])]
    return {"status":"answered","parsed_query":parsed.as_dict(),"answer":generated,"sources":sources,"evidence_excerpts":retrieved.get("evidence",[]),"structured_records":retrieved.get("sql",[]),"timings":{"understanding_ms":round((retrieval_start-start)*1000,2),"retrieval_ms":round(retrieval_ms,2),"llm_ms":round(llm_ms,2),"total_ms":round((time.perf_counter()-start)*1000,2)}}
