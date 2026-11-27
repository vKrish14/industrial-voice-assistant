from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from datetime import date, timedelta

from app.database.connection import connect


@dataclass
class ParsedQuery:
    machine_id: str | None
    equipment_category: str | None
    component: str | None
    symptom: str | None
    fault_code: str | None
    intent: str
    time_range: str | None
    clarification: str | None = None

    def as_dict(self):
        return asdict(self)


def parse_query(question: str, selected_machine: str | None = None) -> ParsedQuery:
    text=question.lower()
    with connect() as db:
        machines=db.execute("SELECT m.id,c.name AS category FROM machines m JOIN equipment_categories c ON c.id=m.category_id").fetchall()
    known={row["id"].lower():row for row in machines}
    mention=re.search(r"\b([mpgs])\s*[- ]?\s*(\d{3})\b",text,re.I)
    machine_id=(f"{mention.group(1).upper()}-{mention.group(2)}" if mention else None)
    if machine_id and machine_id.lower() not in known:
        machine_id=None
    elif not machine_id and selected_machine in {r["id"] for r in machines}:
        machine_id=selected_machine
    category=next((row["category"] for row in machines if machine_id and row["id"]==machine_id),None)
    if not category:
        category=next((c for c in ["electric motor","pump","gearbox","rotating shaft","bearing"] if c in text),None)
    intent="troubleshooting"
    for key,patterns in {
       "maintenance_history":["history","last service","last serviced","previous maintenance","maintenance records","last five","service record"],
       "machine_information":["specification","specs","rated power","rated speed","machine information","what model"],
       "preventive_maintenance":["preventive maintenance","maintenance schedule","maintenance interval","routine maintenance"],
       "operating_procedure":["operating procedure","how do i operate","startup procedure","start-up procedure","before starting","before start","before a start","shutdown procedure","interlock"],
       "fault_explanation":["fault code","alarm code","error code","explain code"],
       "maintenance_report":["generate report","maintenance report","write a report"],
       "technical_explanation":["what is ","explain ","difference between","how does "]
    }.items():
        if any(p in text for p in patterns):
            intent=key
            break
    symptom=next((s for s in ["overheating","vibration","bearing failure","bearing","lubrication","misalignment","looseness","noise","cavitation"] if s in text),None)
    component=next((c for c in ["drive-end bearing","non-drive-end bearing","bearing","impeller","mechanical seal","coupling","shaft","gearbox","cooling fan"] if c in text),None)
    fault=re.search(r"\b(?:SIM-\d{3}|[A-Z]{2,5}[- ]?\d{2,5})\b",question,re.I)
    time_range=None
    if "last week" in text: time_range=f"since:{(date.today()-timedelta(days=7)).isoformat()}"
    elif "last month" in text: time_range=f"since:{(date.today()-timedelta(days=30)).isoformat()}"
    elif "last 90 days" in text or "last three months" in text: time_range=f"since:{(date.today()-timedelta(days=90)).isoformat()}"
    elif "this year" in text: time_range=f"since:{date.today().replace(month=1,day=1).isoformat()}"
    elif "last five" in text or "last 5" in text: time_range="last 5 records"
    elif "all time" in text or "ever" in text: time_range="all time"
    clarification=None
    if re.search(r"\b[mpgs]\s*[- ]?\s*\d{3}\b",text,re.I) and not machine_id:
        clarification="I could not match that machine ID. Please select a machine from the simulated machine list."
    if not clarification and not machine_id and any(p in text for p in ["its history","this machine","this motor","its last service","that pump"]):
        clarification="Please select or name a machine ID so I can retrieve the correct asset records."
    return ParsedQuery(machine_id,category,component,symptom,fault.group(0).upper() if fault else None,intent,time_range,clarification)
