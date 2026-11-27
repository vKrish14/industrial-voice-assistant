from __future__ import annotations

from app.database.connection import connect


def list_machines() -> list[dict]:
    with connect() as db:
        return [dict(r) for r in db.execute("SELECT m.id,m.name,c.name category,m.model,m.manufacturer,m.location,m.status,m.rated_power_kw,m.rated_speed_rpm,m.install_date,1 AS simulated,(SELECT MAX(opened_at) FROM maintenance_records x WHERE x.machine_id=m.id) last_service FROM machines m JOIN equipment_categories c ON c.id=m.category_id ORDER BY m.id")]


def machine_overview(machine_id: str) -> dict | None:
    with connect() as db:
        machine=db.execute("SELECT m.id,m.name,c.name category,m.model,m.manufacturer,m.location,m.status,m.rated_power_kw,m.rated_speed_rpm,m.install_date,1 AS simulated FROM machines m JOIN equipment_categories c ON c.id=m.category_id WHERE m.id=?",(machine_id,)).fetchone()
        if not machine: return None
        result=dict(machine)
        result["components"]=[dict(r) for r in db.execute("SELECT name,model FROM components WHERE machine_id=? ORDER BY name",(machine_id,))]
        result["specifications"]=[dict(r) for r in db.execute("SELECT spec_name,spec_value,unit FROM machine_specifications WHERE machine_id=? ORDER BY spec_name",(machine_id,))]
        result["faults"]=[dict(r) for r in db.execute("SELECT mf.code,fc.title,mf.observed_at,mf.severity,mf.status,mf.notes FROM machine_faults mf JOIN fault_codes fc ON fc.code=mf.code WHERE mf.machine_id=? ORDER BY mf.observed_at DESC",(machine_id,))]
        result["last_service"]=db.execute("SELECT MAX(opened_at) FROM maintenance_records WHERE machine_id=?",(machine_id,)).fetchone()[0]
        return result


def maintenance_history(machine_id: str | None=None, query: str | None=None, limit: int=50) -> list[dict]:
    sql="SELECT r.id,r.machine_id,m.name machine_name,r.opened_at,r.closed_at,r.fault_category,r.symptom,r.root_cause,r.corrective_action,r.technician,r.downtime_minutes,r.simulated FROM maintenance_records r JOIN machines m ON m.id=r.machine_id WHERE 1=1"
    params=[]
    if machine_id:
        sql+=" AND r.machine_id=?"; params.append(machine_id)
    if query:
        term=f"%{query}%"
        sql+=" AND (r.symptom LIKE ? OR r.fault_category LIKE ? OR r.root_cause LIKE ? OR r.corrective_action LIKE ?)"; params.extend([term]*4)
    sql+=" ORDER BY r.opened_at DESC LIMIT ?"; params.append(max(1,min(limit,200)))
    with connect() as db:
        return [dict(r) for r in db.execute(sql,params)]


def aggregate_questions(kind: str) -> list[dict]:
    # Fixed query templates only; no natural-language SQL or user-provided SQL execution.
    statements={
      "bearing_failures":"SELECT machine_id,COUNT(*) count FROM maintenance_records WHERE fault_category LIKE '%bearing%' GROUP BY machine_id ORDER BY count DESC",
      "common_problems":"SELECT fault_category,COUNT(*) count FROM maintenance_records GROUP BY fault_category ORDER BY count DESC LIMIT 8",
      "last_five":"SELECT id,machine_id,opened_at,fault_category,symptom,corrective_action,simulated FROM maintenance_records ORDER BY opened_at DESC LIMIT 5"
    }
    if kind not in statements: raise ValueError("Unsupported report query")
    with connect() as db:
        return [dict(row) for row in db.execute(statements[kind])]
