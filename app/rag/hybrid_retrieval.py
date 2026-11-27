from __future__ import annotations

import math
import re

from app.database.connection import connect
from app.rag.embeddings import embed_query
from app.rag.vector_store import search as vector_search


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9][a-z0-9_-]+",text.lower())


def _bm25(query: str, rows: list, k1: float=1.5,b: float=0.75) -> dict[str,float]:
    terms=set(_tokens(query))
    docs=[set(_tokens(row["content"]+" "+row["section_title"])) for row in rows]
    avg=sum(map(len,docs))/max(1,len(docs))
    scores={}
    for row,tokens in zip(rows,docs):
        dl=len(tokens); score=0.0
        for term in terms:
            tf=sum(1 for token in _tokens(row["content"]+" "+row["section_title"]) if token==term)
            if not tf: continue
            df=sum(1 for doc in docs if term in doc)
            idf=math.log(1+(len(rows)-df+0.5)/(df+0.5))
            score += idf*tf*(k1+1)/(tf+k1*(1-b+b*dl/max(1,avg)))
        scores[row["id"]]=score
    return scores


def retrieve(question: str, parsed: dict, top_k: int=6) -> dict:
    with connect() as db:
        rows=db.execute("SELECT c.id,c.content,c.section_title,c.page_number,c.metadata_json,d.name,d.machine_category,d.equipment_model,d.component,d.fault_category,d.source_title,d.source_url,d.license_note FROM chunks c JOIN documents d ON d.id=c.document_id").fetchall()
    # Coarse metadata filters are applied to both retrieval channels, not just prompt text.
    category=parsed.get("equipment_category")
    if category:
        filtered=[row for row in rows if not row["machine_category"] or row["machine_category"] in (category,"all rotating equipment")]
        if filtered: rows=filtered
    if not rows:
        return {"evidence":[],"retrieval_ms":0.0,"supported":False}
    expansions={"operating_procedure":"startup operating procedure guarding authorization safety isolation hazardous energy",
                "preventive_maintenance":"preventive inspection schedule record fields service interval trend",
                "fault_explanation":"fault alarm code description simulated fault category",
                "maintenance_history":"service work order maintenance activity inspection history date technician",
                "machine_information":"machine model equipment specification rated power speed category"}
    symptom_expansion={"overheating":"temperature hot cooling airflow current load bearing heat", "vibration":"vibration alignment looseness imbalance bearing", "cavitation":"pump suction pressure strainer gravel noise", "bearing":"bearing inspection lubrication temperature vibration", "misalignment":"coupling alignment shaft soft foot", "lubrication":"lubricant grease oil quantity interval contamination"}
    expanded_query=" ".join([question,expansions.get(parsed.get("intent"),""),symptom_expansion.get(parsed.get("symptom"),"")])
    vector_hits=vector_search(embed_query(expanded_query),max(16,top_k*5))
    vm={chunk_id:(rank,score) for rank,(chunk_id,score) in enumerate(vector_hits,1)}
    bm=_bm25(expanded_query,rows)
    bm_order=sorted(bm,key=bm.get,reverse=True)
    bm_rank={chunk_id:rank for rank,chunk_id in enumerate(bm_order,1) if bm[chunk_id]>0}
    # Reciprocal-rank fusion, k=60; raw similarity and lexical score are retained for inspection.
    by_id={row["id"]:row for row in rows}
    all_ids=set(vm)|set(bm_rank)
    fused={chunk_id:(1/(60+vm[chunk_id][0]) if chunk_id in vm else 0)+(1/(60+bm_rank[chunk_id]) if chunk_id in bm_rank else 0) for chunk_id in all_ids}
    ranked=sorted(all_ids,key=lambda cid:fused[cid],reverse=True)
    evidence=[]
    for chunk_id in ranked:
        row=by_id.get(chunk_id)
        if row is None: continue
        sim=vm.get(chunk_id,(None,0.0))[1]
        kw=bm.get(chunk_id,0.0)
        # Conservative abstention: an item must have lexical overlap or meaningful semantic similarity.
        if kw<=0 and sim<0.27: continue
        meta=__import__("json").loads(row["metadata_json"])
        evidence.append({"chunk_id":chunk_id,"document":row["name"],"section":row["section_title"],"page":row["page_number"],"excerpt":row["content"],"vector_similarity":round(float(sim),4),"bm25_score":round(float(kw),4),"rrf_score":round(float(fused[chunk_id]),6),"channels":[name for name,ok in [("FAISS semantic",chunk_id in vm), ("BM25 keyword",kw>0)] if ok],"metadata":meta})
        if len(evidence)>=top_k: break
    # SQL facts are deterministic, parameterized and tied to the explicitly selected machine.
    sql=[]
    mid=parsed.get("machine_id")
    lowered=question.lower()
    if re.search(r"which\s+(?:simulated\s+)?(?:machines|assets)",lowered) and "bearing" in lowered:
        with connect() as db:
            data=db.execute("SELECT machine_id,COUNT(*) AS count FROM maintenance_records WHERE lower(fault_category) LIKE '%bearing%' GROUP BY machine_id ORDER BY count DESC").fetchall()
        sql.append({"kind":"aggregate_bearing_failures","data":[dict(x) for x in data]})
    elif "most common" in lowered or "common reported problems" in lowered:
        with connect() as db:
            data=db.execute("SELECT fault_category,COUNT(*) AS count FROM maintenance_records GROUP BY fault_category ORDER BY count DESC LIMIT 8").fetchall()
        sql.append({"kind":"aggregate_common_problems","data":[dict(x) for x in data]})
    elif "last five" in lowered or "last 5" in lowered:
        with connect() as db:
            data=db.execute("SELECT id,machine_id,opened_at,fault_category,symptom,corrective_action,simulated FROM maintenance_records ORDER BY opened_at DESC LIMIT 5").fetchall()
        sql.append({"kind":"aggregate_last_five_maintenance","data":[dict(x) for x in data]})
    if mid:
        with connect() as db:
            machine=db.execute("SELECT m.*,c.name category FROM machines m JOIN equipment_categories c ON c.id=m.category_id WHERE m.id=?",(mid,)).fetchone()
            if machine:
                sql.append({"kind":"machine","data":dict(machine)})
                if parsed["intent"] in ("machine_information","troubleshooting","preventive_maintenance"):
                    specs=db.execute("SELECT spec_name,spec_value,unit FROM machine_specifications WHERE machine_id=?",(mid,)).fetchall()
                    sql.append({"kind":"specifications","data":[dict(x) for x in specs]})
                if parsed["intent"]=="maintenance_history" or parsed.get("symptom") or parsed["intent"] in ("troubleshooting","maintenance_report"):
                    time_filter=parsed.get("time_range")
                    if time_filter and time_filter.startswith("since:"):
                        history=db.execute("SELECT id,opened_at,closed_at,fault_category,symptom,root_cause,corrective_action,technician,downtime_minutes,simulated FROM maintenance_records WHERE machine_id=? AND opened_at>=? ORDER BY opened_at DESC LIMIT 20",(mid,time_filter[6:])).fetchall()
                    else:
                        history=db.execute("SELECT r.id,r.opened_at,r.closed_at,r.fault_category,r.symptom,r.root_cause,r.corrective_action,r.technician,r.downtime_minutes,r.simulated,GROUP_CONCAT(a.activity || ': ' || a.result, ' | ') AS activities FROM maintenance_records r LEFT JOIN maintenance_activities a ON a.record_id=r.id WHERE r.machine_id=? GROUP BY r.id ORDER BY r.opened_at DESC LIMIT 5",(mid,)).fetchall()
                    sql.append({"kind":"maintenance_history","data":[dict(x) for x in history]})
                    inspections=db.execute("SELECT inspected_at,component,finding,inspector,simulated FROM inspection_records WHERE machine_id=? ORDER BY inspected_at DESC LIMIT 5",(mid,)).fetchall()
                    sql.append({"kind":"inspections","data":[dict(x) for x in inspections]})
                if parsed.get("fault_code"):
                    faults=db.execute("SELECT mf.code,mf.observed_at,mf.severity,mf.status,mf.notes,fc.title,fc.description FROM machine_faults mf JOIN fault_codes fc ON fc.code=mf.code WHERE mf.machine_id=? AND mf.code=?",(mid,parsed["fault_code"])).fetchall()
                    sql.append({"kind":"fault_code","data":[dict(x) for x in faults]})
    return {"evidence":evidence,"sql":sql,"retrieval_ms":None,"supported":bool(evidence or sql)}
