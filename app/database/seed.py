from __future__ import annotations

from datetime import date, timedelta

from app.database.connection import connect

CATEGORIES = ["electric motor", "pump", "gearbox", "rotating shaft"]
MACHINES = [
 ("M-001","Induction motor 1", "electric motor","SIM-IE3-11","Simulated Works","Line A",22,1475),
 ("M-002","Induction motor 2", "electric motor","SIM-IE3-15","Simulated Works","Line A",30,1480),
 ("M-003","Process motor 3", "electric motor","SIM-IE3-22","Simulated Works","Line B",37,1485),
 ("M-004","Cooling motor 4", "electric motor","SIM-IE3-07","Simulated Works","Line C",15,1460),
 ("M-005","Conveyor motor 5", "electric motor","SIM-IE3-18","Simulated Works","Line D",30,1470),
 ("P-001","Transfer pump 1", "pump","SIM-END-40","Simulated Works","Utility 1",18,2900),
 ("P-002","Cooling water pump 2", "pump","SIM-END-65","Simulated Works","Utility 2",22,2950),
 ("P-003","Washdown pump 3", "pump","SIM-CEN-32","Simulated Works","Utility 3",11,1450),
 ("G-001","Mixer gearbox 1", "gearbox","SIM-HELICAL-90","Simulated Works","Line B",15,1200),
 ("G-002","Conveyor gearbox 2", "gearbox","SIM-WORM-60","Simulated Works","Line D",7.5,900),
 ("G-003","Drive gearbox 3", "gearbox","SIM-HELICAL-70","Simulated Works","Line C",11,1000),
 ("S-001","Transfer shaft 1", "rotating shaft","SIM-SHAFT-45","Simulated Works","Line A",0,1480),
]
COMPONENTS = {"electric motor":["drive-end bearing","non-drive-end bearing","cooling fan","terminal box","coupling"], "pump":["impeller","mechanical seal","suction strainer","casing","coupling"], "gearbox":["input bearing","output bearing","gear mesh","oil seal","breather"], "rotating shaft":["coupling","journal bearing","keyway","alignment shims"]}
SYMPTOMS = [
 ("vibration","Bearing / alignment inspection","Trend overall vibration and compare at the same measurement point and operating condition. Inspect mounting, coupling alignment, bearing condition, and looseness; verify against the machine-specific limit before operation."),
 ("overheating","Thermal inspection","Record temperature with a calibrated instrument and compare with nameplate, ambient, load, and manufacturer limits. Check cooling airflow, load/current, bearing lubrication, and electrical connections after safe isolation."),
 ("lubrication","Lubrication inspection","Verify lubricant type, quantity, interval, contamination, and delivery path against the machine-specific maintenance instruction. Do not mix lubricants without compatibility confirmation."),
 ("noise","Noise and mechanical inspection","After safe isolation, inspect guards, fasteners, coupling, bearings, and gear contact. If noise changes suddenly or is accompanied by rising vibration or temperature, follow site escalation and shutdown procedures."),
 ("cavitation","Pump suction inspection","Check suction supply, strainer blockage, air ingress, fluid temperature, and operating point. Compare suction conditions with the pump data sheet; do not infer cavitation from sound alone."),
 ("misalignment","Alignment procedure","Verify soft foot and foundation condition, then measure coupling alignment using the approved instrument and tolerances for the coupled equipment. Isolate and lock out before guard removal or adjustment."),
 ("looseness","Mechanical looseness inspection","Inspect foundation, hold-down bolts, frame, bearing housing, and coupling after lockout. Use the approved torque values and inspection procedure; do not retighten energized equipment."),
 ("electrical supply","Electrical supply investigation","Have qualified electrical personnel check voltage balance, phase current, terminals, and protection settings against the nameplate and approved electrical procedure."),
 ("unbalance","Rotor balance investigation","Compare vibration direction and frequency components using the approved analyzer and machine baseline. Inspect deposits or damaged rotating parts only after verified isolation; use OEM balance criteria."),
 ("seal leakage","Seal leakage investigation","Record fluid, leakage rate and process condition. Check flush and seal arrangement against the pump OEM plan; isolate and depressurize before opening the system."),
 ("gear wear","Gear wear inspection","Trend sound, temperature, vibration and approved oil sample results. Internal tooth inspection and allowable wear must follow the gearbox OEM limits after isolation."),
 ("shaft damage","Shaft and coupling inspection","Check runout, keyway, coupling fit and bearing support using the approved instrument and OEM tolerances. Do not touch or turn a shaft until isolated."),
 ("contamination","Lubricant contamination check","Review sample and storage condition for water, particles, oxidation or wrong product. Use the approved sampling procedure and supplier analysis; do not infer contamination from color alone."),
 ("restricted cooling","Cooling airflow inspection","Check ventilation path, fan, guards and ambient conditions against the motor OEM arrangement. Inspect electrical and rotating components only after safe isolation."),
 ("mounting defect","Base and mounting inspection","Inspect foundation, soft foot, grout, anchor condition and pipe strain using approved procedures and values. Record as-found condition and do not make energized adjustments."),
]


def seed_database() -> None:
    with connect() as db:
        if db.execute("SELECT COUNT(*) FROM machines").fetchone()[0]:
            return
        for category in CATEGORIES:
            db.execute("INSERT INTO equipment_categories(name) VALUES(?)", (category,))
        category_ids = {r["name"]:r["id"] for r in db.execute("SELECT id,name FROM equipment_categories")}
        for idx, (mid,name,category,model,maker,location,power,rpm) in enumerate(MACHINES):
            installed = (date(2019,1,1) + timedelta(days=idx*71)).isoformat()
            db.execute("INSERT INTO machines(id,name,category_id,model,manufacturer,location,status,rated_power_kw,rated_speed_rpm,install_date) VALUES(?,?,?,?,?,?,?,?,?,?)",
                       (mid,name,category_ids[category],model,maker,location,"in service",power,rpm,installed))
            for component in COMPONENTS[category]:
                db.execute("INSERT INTO components(machine_id,name,model) VALUES(?,?,?)", (mid,component,"SIM-"+component.upper().replace(" ","-")))
            specs = [("Rated power",str(power),"kW"),("Rated speed",str(rpm),"rpm"),("Equipment model",model,"")]
            for spec,value,unit in specs:
                db.execute("INSERT INTO machine_specifications(machine_id,spec_name,spec_value,unit) VALUES(?,?,?,?)",(mid,spec,value,unit))
        for code,title,desc,category in [(f"SIM-{i+1:03d}",s[1],s[2],s[0]) for i,s in enumerate(SYMPTOMS)]:
            db.execute("INSERT INTO fault_codes(code,title,description,category) VALUES(?,?,?,?)",(code,title,desc,category))
        for i in range(24):
            mid,name,category,*_ = MACHINES[i % len(MACHINES)]
            symptom, title, guidance = SYMPTOMS[i % len(SYMPTOMS)]
            opened = date(2025,1,1) + timedelta(days=i*17)
            code = f"SIM-{SYMPTOMS.index(SYMPTOMS[i % len(SYMPTOMS)])+1:03d}"
            cause = f"simulated investigation record associated with {symptom}; not a real diagnosis"
            action = f"SIMULATED: {title.lower()} completed; verify condition against the equipment manual before return to service."
            cur = db.execute("INSERT INTO maintenance_records(machine_id,opened_at,closed_at,fault_category,symptom,root_cause,corrective_action,technician,downtime_minutes) VALUES(?,?,?,?,?,?,?,?,?)",
                (mid,opened.isoformat(),(opened+timedelta(days=1)).isoformat(),symptom,f"SIMULATED {symptom} report on {name}",cause,action,f"Technician {i%4+1:02d}",30+(i*13)%180))
            db.execute("INSERT INTO maintenance_activities(record_id,activity,result,performed_at) VALUES(?,?,?,?)",
                (cur.lastrowid,f"SIMULATED {title}",f"SIMULATED: {guidance}",opened.isoformat()))
            db.execute("INSERT INTO inspection_records(machine_id,inspected_at,component,finding,inspector) VALUES(?,?,?,?,?)",
                (mid,opened.isoformat(),COMPONENTS[category][i%len(COMPONENTS[category])],f"SIMULATED inspection related to {symptom}; verify using approved limits.",f"Inspector {i%3+1:02d}"))
            db.execute("INSERT INTO incidents(machine_id,occurred_at,category,description,resolution) VALUES(?,?,?,?,?)",
                (mid,opened.isoformat(),symptom,f"SIMULATED incident: {symptom} reported.",action))
            if i < len(SYMPTOMS):
                db.execute("INSERT OR IGNORE INTO machine_faults(machine_id,code,observed_at,severity,status,notes) VALUES(?,?,?,?,?,?)",
                    (mid,code,opened.isoformat(),"medium","closed",f"SIMULATED fault record: {title}"))
