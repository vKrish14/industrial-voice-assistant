from __future__ import annotations

import unittest
import json
from unittest.mock import patch
from pathlib import Path

from app.config.settings import APP_ROOT,DB_PATH,MODEL_CACHE
from app.database.connection import connect
from app.database.schema import initialize
from app.database.seed import seed_database
from app.rag.chunking import ExtractedSection,split_section
from app.rag.ingestion import extract
from app.services.maintenance_service import machine_overview,maintenance_history
from app.services.query_understanding import parse_query
from app.llm.qwen_client import generate


class CoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (MODEL_CACHE/"embedding-ready.json").exists(): raise RuntimeError("Run scripts/setup.ps1 first")
        initialize();seed_database()

    def test_seeded_simulated_counts(self):
        with connect() as db:
            self.assertGreaterEqual(db.execute("SELECT COUNT(*) FROM machines WHERE category_id=(SELECT id FROM equipment_categories WHERE name='electric motor')").fetchone()[0],5)
            self.assertGreaterEqual(db.execute("SELECT COUNT(*) FROM machines WHERE category_id=(SELECT id FROM equipment_categories WHERE name='pump')").fetchone()[0],3)
            self.assertGreaterEqual(db.execute("SELECT COUNT(*) FROM machines WHERE category_id=(SELECT id FROM equipment_categories WHERE name='gearbox')").fetchone()[0],3)
            self.assertGreaterEqual(db.execute("SELECT COUNT(*) FROM maintenance_records WHERE simulated=1").fetchone()[0],20)
            self.assertGreaterEqual(db.execute("SELECT COUNT(*) FROM fault_codes WHERE code LIKE 'SIM-%'").fetchone()[0],15)

    def test_query_understanding_extracts_asset_intent_and_symptom(self):
        q=parse_query("Why is Motor M-003 overheating and show its maintenance history?")
        self.assertEqual(q.machine_id,"M-003");self.assertEqual(q.intent,"maintenance_history");self.assertEqual(q.symptom,"overheating")

    def test_does_not_assume_asset(self):
        q=parse_query("Show this machine's maintenance history")
        self.assertIsNotNone(q.clarification)

    def test_unknown_asset_asks_clarification(self):
        q=parse_query("Show service history for Motor M-999")
        self.assertIsNotNone(q.clarification)

    def test_machine_history_is_parameterized_and_present(self):
        self.assertEqual(machine_overview("M-003")["id"],"M-003")
        self.assertGreater(len(maintenance_history("M-003")),0)

    def test_section_chunk_overlap_and_page_metadata_input(self):
        chunks=split_section(ExtractedSection("Bearing procedure","Inspect bearing regularly. "+"Check lubrication and vibration. "*40,7),max_chars=160,overlap_chars=30)
        self.assertGreater(len(chunks),1)
        self.assertTrue(all(chunk.page_number==7 for chunk in chunks))

    def test_sample_documents_marked_as_simulated_guidance(self):
        path=APP_ROOT/"data"/"documents"/"motor_overheating.md"
        text=path.read_text(encoding="utf-8").lower()
        self.assertIn("not an oem manual",text)
        self.assertIn("osha.gov",text)

    def test_no_external_runtime_url_in_application_modules(self):
        files=list((APP_ROOT/"app").rglob("*.py"))
        urls="\n".join(p.read_text(encoding="utf-8") for p in files)
        self.assertIn("127.0.0.1",urls)
        self.assertNotIn("api.openai.com",urls)

    def test_troubleshooting_does_not_turn_simulated_history_into_diagnosis(self):
        content={"summary":"The motor failed because of the old bearing record.","possible_causes":[{"cause":"bearing failure","evidence":"old work order","confidence":"high"}],"recommended_checks":["inspect bearing"],"general_information":"old bearing caused it","limitations":"none","needs_clarification":"none"}
        body={"choices":[{"message":{"content":json.dumps(content)}}]}
        class Reply:
            def __enter__(self): return self
            def __exit__(self,*args): return False
            def read(self): return json.dumps(body).encode()
        evidence={"evidence":[{"text":"Overheating can be associated with blocked ventilation or bearing friction."}],"sql":[{"kind":"maintenance_history","fault":"bearing"}]}
        with patch("app.llm.qwen_client.urllib.request.urlopen",return_value=Reply()):
            result,_=generate("Why is M-003 overheating?",{"machine_id":"M-003","intent":"troubleshooting","symptom":"overheating"},evidence)
        self.assertIn("does not establish its cause",result["summary"])
        self.assertEqual(result["possible_causes"],[])
        self.assertIn("do not establish",result["limitations"])


if __name__=="__main__": unittest.main(verbosity=2)
