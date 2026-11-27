from __future__ import annotations

import csv
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.config.settings import DOCS_ROOT, INDEX_ROOT
from app.database.connection import connect
from app.rag.chunking import ExtractedSection, section_chunks
from app.rag.embeddings import embed_texts
from app.rag.vector_store import rebuild_index

SUPPORTED = {".pdf", ".docx", ".txt", ".csv", ".md"}


def _markdown_sections(text: str) -> list[ExtractedSection]:
    sections: list[ExtractedSection] = []
    title = "Document"
    current: list[str] = []
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line.strip())
        if match:
            if current:
                sections.append(ExtractedSection(title, "\n".join(current)))
            title, current = match.group(1).strip(), []
        else:
            current.append(line)
    if current:
        sections.append(ExtractedSection(title, "\n".join(current)))
    return sections or [ExtractedSection(title, text)]


def extract(path: Path) -> list[ExtractedSection]:
    suffix = path.suffix.lower()
    if suffix == ".pdf":
        reader = PdfReader(path)
        return [ExtractedSection(f"Page {i+1}", page.extract_text() or "", i+1) for i,page in enumerate(reader.pages)]
    if suffix == ".docx":
        doc = DocxDocument(path)
        sections: list[ExtractedSection] = []
        title, lines = "Document", []
        for para in doc.paragraphs:
            value = para.text.strip()
            if not value:
                continue
            if para.style.name.lower().startswith("heading"):
                if lines:
                    sections.append(ExtractedSection(title,"\n".join(lines)))
                title, lines = value, []
            else:
                lines.append(value)
        for table in doc.tables:
            for row in table.rows:
                lines.append(" | ".join(cell.text.strip() for cell in row.cells))
        if lines:
            sections.append(ExtractedSection(title,"\n".join(lines)))
        return sections
    if suffix in {".txt", ".md"}:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        return _markdown_sections(text) if suffix == ".md" else [ExtractedSection(path.stem.replace("_"," "), text)]
    if suffix == ".csv":
        sections = []
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for i,row in enumerate(csv.DictReader(stream), start=1):
                content = "; ".join(f"{key}: {value}" for key,value in row.items() if value)
                if content:
                    sections.append(ExtractedSection(f"CSV record {i}",content,i))
        return sections
    raise ValueError(f"Unsupported document type: {suffix}")


def infer_metadata(path: Path) -> dict:
    name = path.stem.lower().replace("_"," ").replace("-"," ")
    categories = ["electric motor","pump","gearbox","rotating shaft","bearing"]
    category = next((v for v in categories if v in name), "")
    components = ["bearing","lubrication","shaft","alignment","impeller","seal","gear","vibration","motor"]
    component = next((v for v in components if v in name), "")
    fault = next((v for v in ["overheating","vibration","cavitation","misalignment","noise","looseness","lubrication"] if v in name), "")
    return {"document_type": path.suffix.lower().lstrip("."), "machine_category": category,
            "equipment_model":"", "component":component,"fault_category":fault,
            "source_title":path.name,"source_url":"","license_note":"User-provided file; license and authority must be verified by importer."}


def ingest(path: Path, metadata: dict | None = None) -> dict:
    path = path.resolve()
    if path.suffix.lower() not in SUPPORTED:
        raise ValueError(f"Supported formats: {', '.join(sorted(SUPPORTED))}")
    if not path.is_file():
        raise FileNotFoundError(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    doc_id = digest[:16]
    meta = infer_metadata(path) | (metadata or {})
    sections = extract(path)
    chunks = section_chunks(sections)
    if not chunks:
        raise ValueError("No extractable text was found in the document")
    embeddings = embed_texts([chunk.content for chunk in chunks])
    now = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        old = db.execute("SELECT id FROM documents WHERE path=?",(str(path),)).fetchone()
        if old:
            db.execute("DELETE FROM chunk_fts WHERE chunk_id IN (SELECT id FROM chunks WHERE document_id=?)",(old["id"],))
            db.execute("DELETE FROM documents WHERE id=?",(old["id"],))
        db.execute("INSERT INTO documents(id,name,path,document_type,machine_category,equipment_model,component,fault_category,source_title,source_url,license_note,sha256,indexed_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                   (doc_id,path.name,str(path),meta["document_type"],meta["machine_category"],meta["equipment_model"],meta["component"],meta["fault_category"],meta["source_title"],meta["source_url"],meta["license_note"],digest,now))
        for chunk,vector in zip(chunks,embeddings):
            chunk_id=f"{doc_id}-{chunk.ordinal:04d}"
            chunk_meta={"document_id":doc_id,"document_name":path.name,"document_type":meta["document_type"],"machine_category":meta["machine_category"],"equipment_model":meta["equipment_model"],"component":meta["component"],"fault_category":meta["fault_category"],"section_title":chunk.section_title,"page_number":chunk.page_number,"source_file":str(path),"sha256":digest,"source_title":meta["source_title"],"source_url":meta["source_url"],"license_note":meta["license_note"]}
            db.execute("INSERT INTO chunks(id,document_id,ordinal,section_title,page_number,content,metadata_json,embedding,embedding_dim) VALUES(?,?,?,?,?,?,?,?,?)",
                       (chunk_id,doc_id,chunk.ordinal,chunk.section_title,chunk.page_number,chunk.content,json.dumps(chunk_meta,ensure_ascii=False),vector.tobytes(),len(vector)))
            db.execute("INSERT INTO chunk_fts(chunk_id,content,section_title) VALUES(?,?,?)",(chunk_id,chunk.content,chunk.section_title))
    rebuild_index()
    return {"document_id":doc_id,"name":path.name,"chunks":len(chunks),"sha256":digest,"indexed_at":now}


def delete_document(doc_id: str) -> bool:
    with connect() as db:
        row=db.execute("SELECT path FROM documents WHERE id=?",(doc_id,)).fetchone()
        if not row:
            return False
        db.execute("DELETE FROM chunk_fts WHERE chunk_id IN (SELECT id FROM chunks WHERE document_id=?)",(doc_id,))
        db.execute("DELETE FROM documents WHERE id=?",(doc_id,))
    rebuild_index()
    return True


def index_local_corpus() -> None:
    catalog={
      "motor_overheating.md":{"machine_category":"electric motor","component":"motor","fault_category":"overheating","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
      "bearing_inspection.md":{"machine_category":"all rotating equipment","component":"bearing","fault_category":"bearing","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
      "lubrication_guidelines.md":{"machine_category":"all rotating equipment","component":"lubrication","fault_category":"lubrication","source_url":""},
      "vibration_and_alignment.md":{"machine_category":"all rotating equipment","component":"shaft alignment","fault_category":"vibration","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
      "pump_cavitation_and_maintenance.md":{"machine_category":"pump","component":"impeller","fault_category":"cavitation","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
      "gearbox_and_safety.md":{"machine_category":"gearbox","component":"gearbox","fault_category":"gear wear","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
      "preventive_maintenance.md":{"machine_category":"all rotating equipment","component":"inspection","fault_category":"preventive maintenance","source_url":""},
      "operating_procedures.md":{"machine_category":"all rotating equipment","component":"operation","fault_category":"operating procedure","source_url":"https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147"},
    }
    for path in sorted(DOCS_ROOT.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        with connect() as db:
            exists=db.execute("SELECT 1 FROM documents WHERE path=?",(str(path.resolve()),)).fetchone()
        if not exists:
            # Project-authored simulated guidance is explicitly not an OEM manual.
            tags=catalog.get(path.name,{"machine_category":"","component":"","fault_category":"","source_url":""})
            ingest(path,{"document_type":"simulated-procedure" if path.parent==DOCS_ROOT else path.suffix.lower().lstrip("."),**tags,
                           "equipment_model":"generic","source_title":"Project-authored simulated maintenance guidance","license_note":"Original project-authored sample guidance; not a manufacturer manual. Referenced government sources are linked, not reproduced. Verify against the actual OEM manual and site policy."})
