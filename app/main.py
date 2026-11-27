from __future__ import annotations

import asyncio
import json
import logging
import os
import signal
import subprocess
import time
import urllib.error
import urllib.request
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from fastapi import FastAPI,File,Form,HTTPException,UploadFile
from fastapi.responses import FileResponse,HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel,Field
from starlette.concurrency import run_in_threadpool

from app.asr.oido_engine import transcribe
from app.config.settings import APP_ROOT,DB_PATH,DATA_ROOT,HOST,KEEP_RECORDINGS,LLAMA_SERVER,LLM_URL,MODEL_CACHE,OIDO_BIN,OIDO_MODEL,PIPER_MODEL,PORT,QWEN_MODEL,RECORDINGS_ROOT,REPORTS_ROOT
from app.database.schema import initialize
from app.database.seed import seed_database
from app.rag.orchestration import answer as rag_answer
from app.rag.sample_documents import ensure_sample_documents
from app.rag.ingestion import delete_document,extract,index_local_corpus,ingest
from app.rag.vector_store import rebuild_index
from app.services.maintenance_service import aggregate_questions,list_machines,machine_overview,maintenance_history
from app.services.report_service import create_pdf
from app.tts.tts_engine import render_wav,speakable_text

logging.basicConfig(level=logging.INFO,format="%(asctime)s %(levelname)s %(name)s %(message)s")
LOG=logging.getLogger("industrial_voice_assistant")
llm_process:subprocess.Popen|None=None


class AskRequest(BaseModel):
    question:str=Field(min_length=1,max_length=4000)
    machine_id:str|None=None
    transcript:str|None=None


class TTSRequest(BaseModel):
    answer:dict


class ReportRequest(BaseModel):
    question:str=""
    transcript:str=""
    result:dict
    limitations:str="Laptop simulation; no live equipment telemetry. Synthetic database rows are simulated."


def start_llm()->subprocess.Popen:
    if not QWEN_MODEL.is_file(): raise FileNotFoundError(f"Existing Qwen model not found: {QWEN_MODEL}")
    if not LLAMA_SERVER.is_file(): raise FileNotFoundError(f"Existing llama.cpp server not found: {LLAMA_SERVER}")
    log=(APP_ROOT/"llama-server.log").open("w",encoding="utf-8")
    proc=subprocess.Popen([str(LLAMA_SERVER),"-m",str(QWEN_MODEL),"--host","127.0.0.1","--port","8089","-c","4096","-t","4","--no-webui","--reasoning","off"],cwd=APP_ROOT,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
    deadline=time.monotonic()+150
    while time.monotonic()<deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"llama.cpp exited {proc.returncode}; inspect {APP_ROOT/'llama-server.log'}")
        try:
            with urllib.request.urlopen(LLM_URL+"/health",timeout=1) as response:
                if response.status==200: return proc
        except (urllib.error.URLError,TimeoutError):
            time.sleep(.4)
    proc.terminate()
    raise TimeoutError("Qwen server did not become ready in 150 seconds; see industrial_voice_assistant/llama-server.log")


@asynccontextmanager
async def lifespan(app:FastAPI):
    global llm_process
    initialize(); seed_database(); ensure_sample_documents()
    if not (MODEL_CACHE/"embedding-ready.json").exists():
        raise RuntimeError("Embedding model not prepared; run scripts/setup.ps1 once while online")
    llm_process=start_llm()
    ensure_sample_documents(); index_local_corpus()
    rebuild_index()
    LOG.info("Industrial assistant ready at http://%s:%s; data=%s",HOST,PORT,DATA_ROOT)
    try:
        yield
    finally:
        if llm_process and llm_process.poll() is None:
            llm_process.terminate()
            try: llm_process.wait(timeout=10)
            except subprocess.TimeoutExpired: llm_process.kill()


app=FastAPI(title="Offline Industrial Voice Assistant",version="1.0.0",lifespan=lifespan)
app.mount("/static",StaticFiles(directory=str(APP_ROOT/"app"/"static")),name="static")


@app.get("/",response_class=HTMLResponse)
def home(): return FileResponse(APP_ROOT/"app"/"static"/"index.html")


@app.get("/api/health")
def health():
    checks={"qwen_model":QWEN_MODEL.is_file(),"llama_server":LLAMA_SERVER.is_file(),"oido_cli":OIDO_BIN.is_file(),"oido_model":OIDO_MODEL.is_file(),"embedding_model":(MODEL_CACHE/"embedding-ready.json").is_file(),"piper_voice":PIPER_MODEL.is_file(),"keep_recordings":KEEP_RECORDINGS,"database":DB_PATH.is_file(),"bind":"loopback" if HOST in ("127.0.0.1","localhost") else "non-loopback"}
    with __import__("app.database.connection",fromlist=["connect"]).connect() as db:
        checks["indexed_chunks"]=db.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
        checks["documents"]=db.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
        checks["simulated_machines"]=db.execute("SELECT COUNT(*) FROM machines").fetchone()[0]
    checks["llm_ready"]=False
    try:
        with urllib.request.urlopen(LLM_URL+"/health",timeout=1) as response: checks["llm_ready"]=response.status==200
    except Exception: pass
    checks["ready"]=all(checks[k] for k in ("qwen_model","llama_server","oido_cli","oido_model","embedding_model","piper_voice","llm_ready"))
    return checks


@app.get("/api/machines")
def machines(): return list_machines()


@app.get("/api/machines/{machine_id}")
def machine(machine_id:str):
    value=machine_overview(machine_id.upper())
    if not value: raise HTTPException(404,"Unknown machine ID")
    return value


@app.get("/api/maintenance")
def history(machine_id:str|None=None,q:str|None=None,limit:int=50):
    return maintenance_history(machine_id.upper() if machine_id else None,q,limit)


@app.get("/api/maintenance/aggregate/{kind}")
def aggregate(kind:str):
    try: return aggregate_questions(kind)
    except ValueError as exc: raise HTTPException(404,str(exc))


@app.post("/api/transcribe")
async def audio_transcribe(file:UploadFile=File(...)):
    suffix=Path(file.filename or "recording.wav").suffix.lower()
    if suffix not in {".wav",".flac",".ogg"}: raise HTTPException(415,"Use WAV, FLAC, or OGG audio")
    name=f"recording_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{uuid4().hex[:8]}{suffix}"
    path=RECORDINGS_ROOT/name
    data=await file.read(32*1024*1024+1)
    if len(data)>32*1024*1024: raise HTTPException(413,"Audio file exceeds 32 MiB")
    path.write_bytes(data)
    try: transcript,seconds,normalized=await run_in_threadpool(transcribe,path)
    except Exception as exc: raise HTTPException(422,str(exc))
    if not KEEP_RECORDINGS:
        path.unlink(missing_ok=True); Path(normalized).unlink(missing_ok=True)
    return {"transcript":transcript,"asr_ms":round(seconds*1000,2),"audio_file":path.name if KEEP_RECORDINGS else None,"normalized_wav":Path(normalized).name if KEEP_RECORDINGS else None,"recordings_retained":KEEP_RECORDINGS}


@app.get("/api/recordings")
def recordings():
    return [{"name":p.name,"bytes":p.stat().st_size,"modified":datetime.fromtimestamp(p.stat().st_mtime).astimezone().isoformat(timespec="seconds")} for p in sorted(RECORDINGS_ROOT.glob("*.wav"),key=lambda x:x.stat().st_mtime,reverse=True)]


@app.delete("/api/recordings")
def clear_recordings():
    removed=0
    for path in RECORDINGS_ROOT.glob("*.wav"):
        path.unlink(missing_ok=True); removed+=1
    return {"deleted":removed,"directory":str(RECORDINGS_ROOT)}


@app.post("/api/ask")
async def ask(request:AskRequest):
    try: return await run_in_threadpool(rag_answer,request.question,request.machine_id)
    except Exception as exc:
        LOG.exception("Question processing failed")
        raise HTTPException(503,f"Local RAG/LLM processing failed: {exc}")


@app.get("/api/kb/documents")
def documents():
    from app.database.connection import connect
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT d.*,COUNT(c.id) chunk_count FROM documents d LEFT JOIN chunks c ON c.document_id=d.id GROUP BY d.id ORDER BY d.name")]


@app.post("/api/kb/upload")
async def upload_document(file:UploadFile=File(...),machine_category:str=Form(""),equipment_model:str=Form(""),component:str=Form(""),fault_category:str=Form(""),source_title:str=Form(""),source_url:str=Form(""),license_note:str=Form("User-provided document; confirm license and authority.")):
    name=Path(file.filename or "document").name
    if Path(name).suffix.lower() not in {".pdf",".docx",".txt",".csv",".md"}: raise HTTPException(415,"Supported: PDF, DOCX, TXT, CSV, Markdown")
    data=await file.read(32*1024*1024+1)
    if len(data)>32*1024*1024: raise HTTPException(413,"Document exceeds 32 MiB")
    destination=APP_ROOT/"data"/"documents"/"imported"/f"{uuid4().hex[:10]}_{name}"
    destination.write_bytes(data)
    metadata={"machine_category":machine_category,"equipment_model":equipment_model,"component":component,"fault_category":fault_category,"source_title":source_title or name,"source_url":source_url,"license_note":license_note}
    try: return await run_in_threadpool(ingest,destination,metadata)
    except Exception as exc:
        destination.unlink(missing_ok=True)
        raise HTTPException(422,f"Document indexing failed: {exc}")


@app.post("/api/kb/reindex")
def reindex():
    from app.database.connection import connect
    with connect() as db:
        db.execute("DELETE FROM chunk_fts"); db.execute("DELETE FROM documents")
    results=[]
    for path in sorted((APP_ROOT/"data"/"documents").rglob("*")):
        if path.is_file() and path.suffix.lower() in {".pdf",".docx",".txt",".csv",".md"}:
            try: results.append(ingest(path))
            except Exception as exc: results.append({"name":path.name,"error":str(exc)})
    return {"indexed":sum("error" not in r for r in results),"results":results}


@app.delete("/api/kb/documents/{doc_id}")
def remove_document(doc_id:str):
    from app.database.connection import connect
    with connect() as db: row=db.execute("SELECT path FROM documents WHERE id=?",(doc_id,)).fetchone()
    if not row: raise HTTPException(404,"Document not found")
    path=Path(row["path"])
    imported=(APP_ROOT/"data"/"documents"/"imported").resolve()
    if not path.resolve().is_relative_to(imported): raise HTTPException(409,"Built-in sample guidance cannot be deleted")
    delete_document(doc_id); path.unlink(missing_ok=True)
    return {"deleted":doc_id}


@app.post("/api/tts")
async def tts(request:TTSRequest):
    text=speakable_text(request.answer)
    destination=RECORDINGS_ROOT/f"speech_{uuid4().hex}.wav"
    try: await run_in_threadpool(render_wav,text,str(destination))
    except Exception as exc: raise HTTPException(503,f"Offline Windows SAPI speech failed: {exc}")
    return FileResponse(destination,media_type="audio/wav",filename=destination.name)


@app.post("/api/report")
def report(request:ReportRequest):
    try: path=create_pdf(request.model_dump())
    except Exception as exc: raise HTTPException(500,f"Could not create report: {exc}")
    return FileResponse(path,media_type="application/pdf",filename=path.name)


@app.post("/api/shutdown")
def shutdown():
    # The wrapper script owns the server process; UI only tells it to exit through the local loopback API.
    os.kill(os.getpid(),signal.SIGTERM)
    return {"stopping":True}
