from __future__ import annotations

import csv
import json
import statistics
import sys
import time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from app.rag.hybrid_retrieval import retrieve
from app.services.query_understanding import parse_query

DATA=ROOT/"evaluation"/"questions.csv"
OUT=ROOT/"evaluation"/"results.csv"
SUMMARY=ROOT/"evaluation"/"benchmark_summary.md"


def main():
    rows=list(csv.DictReader(DATA.open(encoding="utf-8-sig",newline="")))
    measured=[]
    for row in rows:
        started=time.perf_counter()
        parsed=parse_query(row["question"],row["machine_id"] or None)
        result=retrieve(row["question"],parsed.as_dict(),top_k=6)
        elapsed=(time.perf_counter()-started)*1000
        expected={x for x in row["expected_documents"].split("|") if x}
        got=[]
        for source in result["evidence"]:
            name=source["document"]
            if name not in got: got.append(name)
        relevant=[name for name in got if name in expected]
        hit=bool(expected & set(got)) if expected else bool(result["sql"])
        reciprocal=next((1/(i+1) for i,name in enumerate(got) if name in expected),0.0) if expected else (1.0 if result["sql"] else 0.0)
        precision=len(relevant)/max(1,len(got)) if expected else float(bool(result["sql"]))
        recall=len(relevant)/len(expected) if expected else float(bool(result["sql"]))
        measured.append({**row,"retrieved_documents":"|".join(got),"retrieved_sql_kinds":"|".join(x["kind"] for x in result.get("sql",[])),"precision_at_6":round(precision,4),"recall_at_6":round(recall,4),"reciprocal_rank":round(reciprocal,4),"hit":int(hit),"retrieval_ms":round(elapsed,2),"channels":"|".join(sorted({c for ev in result["evidence"] for c in ev["channels"]}))})
    with OUT.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=measured[0].keys()); writer.writeheader();writer.writerows(measured)
    summary=("# Retrieval evaluation — measured local run\n\n"
      f"Questions: {len(measured)} manually labelled test queries.\n\n"
      f"Hit rate: {sum(x['hit'] for x in measured)/len(measured):.3f}\n\n"
      f"Mean precision@6: {statistics.mean(x['precision_at_6'] for x in measured):.3f}\n\n"
      f"Mean recall@6: {statistics.mean(x['recall_at_6'] for x in measured):.3f}\n\n"
      f"Mean reciprocal rank: {statistics.mean(x['reciprocal_rank'] for x in measured):.3f}\n\n"
      f"Median retrieval latency (host wall-clock): {statistics.median(x['retrieval_ms'] for x in measured):.2f} ms\n\n"
      "Dataset and labels are in `questions.csv`; per-query actual rankings, channels, scores and timings are in `results.csv`. Labels were written against the sample corpus before scoring. Metrics treat the first occurrence of each document as one ranked result; SQL-only queries count as a hit when the selected fixed query returned rows. This is a small authored smoke evaluation, not an industrial ASR/LLM correctness benchmark. These results are measured on this Windows host and are not hardware performance claims.\n")
    SUMMARY.write_text(summary,encoding="utf-8")
    print(summary)


if __name__=="__main__": main()
