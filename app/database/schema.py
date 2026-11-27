from __future__ import annotations

from app.database.connection import connect

SCHEMA = """
CREATE TABLE IF NOT EXISTS equipment_categories(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE IF NOT EXISTS machines(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, category_id INTEGER NOT NULL REFERENCES equipment_categories(id),
 model TEXT NOT NULL, manufacturer TEXT NOT NULL, location TEXT NOT NULL, status TEXT NOT NULL,
 rated_power_kw REAL, rated_speed_rpm INTEGER, install_date TEXT, simulated INTEGER NOT NULL DEFAULT 1 CHECK(simulated=1)
);
CREATE TABLE IF NOT EXISTS components(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 name TEXT NOT NULL, model TEXT, UNIQUE(machine_id,name));
CREATE TABLE IF NOT EXISTS fault_codes(code TEXT PRIMARY KEY, title TEXT NOT NULL, description TEXT NOT NULL,
 category TEXT NOT NULL, source_note TEXT NOT NULL DEFAULT 'SIMULATED');
CREATE TABLE IF NOT EXISTS machine_faults(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 code TEXT NOT NULL REFERENCES fault_codes(code), observed_at TEXT NOT NULL, severity TEXT NOT NULL, status TEXT NOT NULL, notes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS maintenance_records(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 opened_at TEXT NOT NULL, closed_at TEXT, fault_category TEXT NOT NULL, symptom TEXT NOT NULL, root_cause TEXT,
 corrective_action TEXT NOT NULL, technician TEXT NOT NULL, downtime_minutes INTEGER NOT NULL DEFAULT 0,
 simulated INTEGER NOT NULL DEFAULT 1 CHECK(simulated=1));
CREATE TABLE IF NOT EXISTS maintenance_activities(id INTEGER PRIMARY KEY, record_id INTEGER NOT NULL REFERENCES maintenance_records(id) ON DELETE CASCADE,
 activity TEXT NOT NULL, result TEXT NOT NULL, performed_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS inspection_records(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 inspected_at TEXT NOT NULL, component TEXT NOT NULL, finding TEXT NOT NULL, inspector TEXT NOT NULL, simulated INTEGER NOT NULL DEFAULT 1 CHECK(simulated=1));
CREATE TABLE IF NOT EXISTS machine_specifications(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 spec_name TEXT NOT NULL, spec_value TEXT NOT NULL, unit TEXT NOT NULL DEFAULT '', UNIQUE(machine_id,spec_name));
CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, machine_id TEXT NOT NULL REFERENCES machines(id) ON DELETE CASCADE,
 occurred_at TEXT NOT NULL, category TEXT NOT NULL, description TEXT NOT NULL, resolution TEXT NOT NULL,
 simulated INTEGER NOT NULL DEFAULT 1 CHECK(simulated=1));
CREATE TABLE IF NOT EXISTS documents(
 id TEXT PRIMARY KEY, name TEXT NOT NULL, path TEXT NOT NULL UNIQUE, document_type TEXT NOT NULL,
 machine_category TEXT NOT NULL DEFAULT '', equipment_model TEXT NOT NULL DEFAULT '', component TEXT NOT NULL DEFAULT '',
 fault_category TEXT NOT NULL DEFAULT '', source_title TEXT NOT NULL DEFAULT '', source_url TEXT NOT NULL DEFAULT '',
 license_note TEXT NOT NULL DEFAULT '', sha256 TEXT NOT NULL, indexed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS chunks(
 id TEXT PRIMARY KEY, document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
 ordinal INTEGER NOT NULL, section_title TEXT NOT NULL, page_number INTEGER, content TEXT NOT NULL,
 metadata_json TEXT NOT NULL, embedding BLOB NOT NULL, embedding_dim INTEGER NOT NULL, UNIQUE(document_id,ordinal)
);
CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(chunk_id UNINDEXED, content, section_title, tokenize='porter unicode61');
CREATE INDEX IF NOT EXISTS idx_machines_category ON machines(category_id);
CREATE INDEX IF NOT EXISTS idx_maintenance_machine_date ON maintenance_records(machine_id,opened_at DESC);
CREATE INDEX IF NOT EXISTS idx_inspection_machine_date ON inspection_records(machine_id,inspected_at DESC);
CREATE INDEX IF NOT EXISTS idx_fault_machine_date ON machine_faults(machine_id,observed_at DESC);
CREATE INDEX IF NOT EXISTS idx_chunks_document ON chunks(document_id,ordinal);
"""


def initialize() -> None:
    with connect() as db:
        db.executescript(SCHEMA)
