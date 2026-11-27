from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer
from reportlab.lib.units import inch

from app.config.settings import REPORTS_ROOT


def create_pdf(payload: dict) -> Path:
    stamp=datetime.now().strftime("%Y%m%d_%H%M%S")
    path=REPORTS_ROOT / f"maintenance_report_{stamp}.pdf"
    doc=SimpleDocTemplate(str(path),pagesize=letter,rightMargin=.65*inch,leftMargin=.65*inch,topMargin=.65*inch,bottomMargin=.65*inch)
    styles=getSampleStyleSheet()
    story=[Paragraph("Industrial Maintenance Assistant — Session Report",styles["Title"]),Spacer(1,10)]
    story.append(Paragraph(f"Generated: {datetime.now().astimezone().isoformat(timespec='seconds')}",styles["Normal"]))
    story.append(Paragraph("SIMULATED FACTORY DATA — NOT CONNECTED TO REAL EQUIPMENT",styles["Heading2"]))
    result=payload.get("result",{})
    values={"parsed_query":result.get("parsed_query",{}),"question":payload.get("question",""),"transcript":payload.get("transcript",""),"answer":result.get("answer",{}),"sources":result.get("sources",[]),"structured_records":result.get("structured_records",[]),"limitations":payload.get("limitations","")}
    for heading,key in [("Machine and intent","parsed_query"),("Technician question","question"),("Recognized speech","transcript"),("Assistant response","answer"),("Retrieved evidence references","sources"),("Structured database records","structured_records"),("System limitations","limitations")]:
        story.append(Spacer(1,8)); story.append(Paragraph(heading,styles["Heading2"]))
        value=values.get(key,"")
        if isinstance(value,(dict,list)): value=json.dumps(value,ensure_ascii=False,indent=2)
        safe=str(value).replace("&","&amp;").replace("<","&lt;").replace(">","&gt;").replace("\n","<br/>")
        story.append(Paragraph(safe or "None",styles["BodyText"]))
    doc.build(story)
    return path
