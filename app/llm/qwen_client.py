from __future__ import annotations

import json
import re
import time
import urllib.request

from app.config.settings import LLM_URL

SYSTEM_PROMPT="""You are a cautious offline industrial maintenance assistant. This is a laptop simulation: never claim live telemetry and label database records SIMULATED. Historical records describe past reports only; they never establish today's fault or its cause. Never state a cause as confirmed. Use only retrieved procedure text for general checks and possible causes; use history only to say what was previously reported. Do not recommend bypassing guards/interlocks. For inspection or maintenance, remind the user to follow site procedure and isolate/lock out hazardous energy before opening guards, touching rotating parts, or doing work. Clearly distinguish source-supported guidance, simulated historical records, general technical explanation, and unconfirmed possibilities. Never invent readings, OEM limits, fault codes, citations, or maintenance history. If evidence is insufficient, say so plainly. Return only a JSON object with keys: summary (string), possible_causes (array of objects with cause, evidence, confidence), recommended_checks (array of strings), general_information (string), limitations (string), needs_clarification (string). Keep it concise and technically readable. Do not create source references; the application adds verified references separately."""


def generate(question: str, parsed: dict, evidence: dict) -> tuple[dict,float]:
    # Keep the prompt bounded for the existing 0.6B Qwen context and avoid
    # spending most of the generation budget reproducing retrieval metadata.
    passages=[]
    for item in evidence.get("evidence",[])[:4]:
        passages.append({"document":item.get("document"),"section":item.get("section"),"excerpt":(item.get("text") or "")[:650]})
    records=[]
    for row in evidence.get("sql",[])[:5]:
        if parsed.get("intent") == "troubleshooting" and row.get("kind") in {"maintenance_history", "inspections"}:
            continue
        records.append({key:value for key,value in row.items() if key not in {"id","machine_id"} or key=="machine_id"})
    user={"question":question,"asset_and_intent":parsed,"evidence_passages":passages,"historical_records_for_context_only_marked_simulated":records,"rules":"Historical records are from prior dates and cannot explain or diagnose the current symptom. Do not connect a prior fault, action, or inspection to today's symptom. Mention past records only as past reports. Use procedure passages for inspection guidance. If they do not support a cause, return an empty possible_causes array and say the cause is unconfirmed. Be concise: 1-2 sentence summary, at most 3 causes and 4 checks. No live readings or control actions."}
    payload={"model":"local-industrial-assistant","messages":[{"role":"system","content":SYSTEM_PROMPT},{"role":"user","content":json.dumps(user,ensure_ascii=False,default=str)}],"temperature":0.1,"top_p":0.75,"max_tokens":512,"stream":False,"response_format":{"type":"json_object"},"chat_template_kwargs":{"enable_thinking":False}}
    request=urllib.request.Request(LLM_URL+"/v1/chat/completions",data=json.dumps(payload).encode("utf-8"),headers={"Content-Type":"application/json"},method="POST")
    started=time.perf_counter()
    with urllib.request.urlopen(request,timeout=180) as response:
        body=json.loads(response.read().decode("utf-8"))
    elapsed=time.perf_counter()-started
    raw=body["choices"][0]["message"]["content"]
    result=json.loads(raw)
    required={"summary":str,"possible_causes":list,"recommended_checks":list,"general_information":str,"limitations":str,"needs_clarification":str}
    if not isinstance(result,dict) or any(key not in result or not isinstance(result[key],kind) for key,kind in required.items()):
        raise ValueError("Local Qwen response failed the required JSON schema")
    if parsed.get("intent") == "troubleshooting":
        # Keep the generative model from turning a past synthetic work order
        # into a diagnosis of today's symptom. Only retain cause labels that
        # are explicitly present in retrieved procedure text.
        source_text=" ".join((item.get("text") or "").lower() for item in evidence.get("evidence",[]))
        supported=[]
        for cause in result["possible_causes"]:
            label=str(cause.get("cause", "")).lower().replace("simulated", "").strip() if isinstance(cause,dict) else ""
            if label and label in source_text:
                supported.append(cause)
        machine=parsed.get("machine_id") or "the selected machine"
        symptom=parsed.get("symptom") or "the reported symptom"
        result["summary"]=f"{symptom.capitalize()} is reported for {machine}; the available information does not establish its cause."
        result["possible_causes"]=supported
        result["general_information"]="Retrieved procedures provide inspection guidance, but they do not confirm the condition of this machine."
        result["limitations"]="No live readings are available. Past simulated maintenance records do not establish the cause of the current symptom. Follow the machine specific manual and site safety procedures."
    return result,elapsed
