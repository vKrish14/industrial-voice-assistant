from __future__ import annotations

from app.config.settings import DOCS_ROOT

SAMPLES={
"motor_overheating.md":'''# Electric motor troubleshooting — overheating

## Scope and authority
Original project-authored simulated training guidance for a generic rotating-equipment demo. It is not an OEM manual and supplies no manufacturer limit. Confirm motor nameplate, the actual OEM manual, site procedures, and qualified electrical review before action. Public safety reference: U.S. OSHA 29 CFR 1910.147, Control of hazardous energy, https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147 (U.S. government regulation; current online text; public government work).

## Possible contributors
Overheating can be associated with blocked ventilation, high mechanical load, supply voltage imbalance, poor electrical connection, an unsuitable duty cycle, bearing friction, incorrect lubricant, or elevated ambient temperature. These are possible contributors, not a diagnosis. Compare measurements with the actual motor nameplate, OEM limits, and site history; this corpus contains no live readings.

## Inspection sequence
Record ambient and motor surface temperature using an approved instrument and repeatable location. Check load and phase current against nameplate and approved limits using qualified electrical personnel. Check cooling fan, guards and airflow. Review bearing lubrication type, quantity and interval against the OEM schedule. After isolating and verifying absence of hazardous energy, inspect bearings, terminals, mounting and coupling as allowed by site procedure. Escalate abnormal current, rapid temperature rise, smoke, smell, or worsening vibration under the site's emergency procedure.

## Safety boundary
Do not remove guards or touch terminals or rotating parts while energized. Apply the site's lockout/tagout procedure and verify isolation before maintenance. This document never authorizes continued operation or a return to service.
''',
"bearing_inspection.md":'''# Rolling-element bearing inspection

## Scope and authority
Project-authored simulated generic checklist; not an OEM maintenance instruction. Obtain bearing identification, fit, clearance, lubricant, and replacement criteria from the equipment manufacturer. Safety reference: OSHA 29 CFR 1910.147, https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147.

## Symptoms and possible causes
Noise, temperature rise, vibration, grease leakage, discoloration, contamination, and roughness can be associated with bearing distress. Similar symptoms can come from misalignment, looseness, unbalance, electrical issues, or process changes. A symptom alone does not confirm bearing failure.

## Inspection procedure
Trend vibration at a documented bearing location and operating condition. Record temperature, load, lubrication history, and any change from baseline. Look for leakage, contamination, damaged seals, loose mounting, and abnormal sound from a safe distance. For internal inspection or contact, isolate and verify zero energy following the site procedure. Record bearing designation and photographs; compare fits and damage patterns with OEM guidance. Do not wash, repack, or replace a bearing without confirming the approved lubricant and installation procedure.

## Interpretation
Escalate rapid deterioration, metal debris, severe noise, or a rising vibration trend. Apply machine-specific alert and trip limits from approved documentation; none are supplied here.
''',
"lubrication_guidelines.md":'''# Rotating equipment lubrication checks

## Scope and authority
Simulated project guidance only. Lubricant type, quantity, compatibility, relubrication interval, and oil level must come from the machine and bearing OEM documents. No universal quantity or interval is asserted.

## Check sequence
Identify the exact asset, bearing or gearbox designation, lubricant product, and last service record. Inspect for leakage, water ingress, dirt, discoloration, foaming, and blocked delivery lines. Verify storage, cleanliness, and dispensing equipment. Compare the quantity and interval with the machine-specific schedule; excess grease can also cause heat. Do not mix products or substitute lubricant unless compatibility is confirmed by the supplier or OEM.

## Records
Record product and batch when available, quantity, method, date, technician, and observations. Trend temperature and vibration before and after service under comparable operating conditions. Treat changed noise or temperature as a finding to investigate, not proof that lubrication caused the issue.

## Safety
Use the site's isolation and hazardous-energy procedure before removing guards, opening housings, or reaching near moving equipment. Never lubricate through a point that requires unsafe access.
''',
"vibration_and_alignment.md":'''# Vibration, looseness, and coupling alignment

## Scope
Project-authored generic reference for the simulated facility. Applicable acceptance limits and alignment tolerances must be obtained from the coupled equipment OEMs and site standards. There are no live sensor measurements in this application.

## Vibration troubleshooting
Trend vibration using the same instrument, location, direction, mounting method, and operating condition. Record speed, load, and process state. Check for a changed operating point, unbalance, misalignment, looseness, bearing condition, resonance, and coupling condition. These are hypotheses; corroborate with measurements and inspection rather than diagnosing from an overall number alone.

## Mechanical looseness
After approved isolation, inspect foundation condition, hold-down fasteners, grout, bearing housings, guards, and coupling hardware. Use only documented torque values. Do not retighten energized equipment or remove a guard while the shaft can rotate.

## Alignment
Confirm soft foot and foundation condition, then use the approved alignment method and instrument. Include thermal growth and pipe strain only when the OEM procedure specifies them. Record as-found and as-left values and the applicable tolerance source. Verify coupling guards are restored before authorized return to service.

## Escalation
Rapidly increasing vibration, severe rubbing, loose rotating parts, or unusual impacts require escalation under site operating procedures. Follow approved shutdown/escalation authority; this assistant does not control machinery.
''',
"pump_cavitation_and_maintenance.md":'''# Centrifugal pump troubleshooting and inspection

## Scope and authority
Simulated generic pump guidance, not a pump OEM manual. Confirm pump curve, allowable operating range, NPSH data, seal plan, fluid compatibility, and limits with the actual supplier documentation.

## Cavitation-like symptoms
Crackling or gravel-like sound, unstable discharge, vibration, and impeller damage can be associated with cavitation, but are not sufficient to confirm it. Check suction pressure and temperature, liquid level, suction strainer condition, valve lineup, air ingress, fluid properties, speed, and operating flow. Compare with pump data and system design. Do not invent an NPSH margin or a pressure threshold.

## Inspection and maintenance
Record flow/pressure readings with units and instrument identification. Check leakage, seal flush, coupling guard, base fasteners, bearing lubrication, and abnormal temperature. Before opening the casing, removing the guard, or contacting the impeller, isolate electrical and process energy, depressurize, drain, and verify safe condition under the site's approved procedure. Inspect wear rings and impeller only to the pump OEM limits.

## Return to service
Use the authorized startup procedure, confirm guards and process connections, and monitor for leakage and abnormal vibration. Only qualified site personnel may authorize operation.
''',
"gearbox_and_safety.md":'''# Gearbox inspection and hazardous-energy control

## Scope
Simulated generic inspection steps, not an OEM gearbox manual. Gear type, lubricant, oil level, backlash, tooth wear limits, and service intervals are model-specific; obtain them from the gearbox manufacturer.

## Gearbox checks
Record load, speed, ambient and housing temperature, leakage, oil sight level where provided, breather condition, and sound. Check for contamination or metal particles using the approved sampling method. Compare vibration and temperature trends at repeatable points. Inspect coupling, mount, and alignment as possible contributing systems. Do not identify a gear fault solely from sound.

## Safety and isolation
OSHA 29 CFR 1910.147 describes hazardous-energy control requirements in the United States: https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147. Follow applicable local law and the facility's written energy-control procedure. Identify and isolate all energy sources, address stored energy, apply assigned locks/tags, and verify isolation before work. Do not bypass guards or interlocks. Only authorized personnel may perform the facility's lockout/tagout steps.

## Site boundary
Never use this assistant as the controlling procedure for a real asset. Refer to the site-approved method statement, OEM manual, and qualified supervisor.
''',
"preventive_maintenance.md":'''# Preventive maintenance planning for rotating assets

## Scope
This is an original simulated planning checklist, not a recommended interval or OEM schedule. Set frequencies from asset criticality, duty, environment, failure history, applicable regulation, and equipment supplier instructions.

## Routine record fields
For each motor, pump, gearbox, and shaft train record asset ID, date/time, operating hours if available, technician, operating condition, inspection location, instrument identification, measured value with units, applicable limit and source, findings, action, and approval. Mark unknown fields as unavailable; do not estimate them.

## Inspection topics
Review vibration and temperature trends, leakage, noise, guards, mounting, coupling condition, lubrication product and service history, cooling airflow, and process conditions. Use consistent measurement locations and methods. Escalate changed trends according to approved site alarm and work-order processes.

## Safety and scheduling
Separate visual observations from work requiring access. Any guard removal, contact with rotating parts, electrical enclosure access, or opening a pressurized system requires the site's authorization, hazardous-energy control and task-specific procedure. The assistant cannot set service intervals or authorize work without OEM and site data.
''',
"operating_procedures.md":'''# Generic rotating-equipment operating and inspection procedure boundary

## Authority
This project-authored outline is for simulated training only. It is not a startup, shutdown, or maintenance procedure for any real plant. Obtain the approved OEM and site procedures, permissives, limits, and operator authorization for the exact equipment.

## Before a supervised start
Confirm the asset identity and approved operating instruction. Check that guards and covers are installed, work permits are cleared, the area is safe, and the responsible operator has authorized the start. Confirm utilities, valves, lubrication and cooling only as specified by the actual site procedure. Never bypass an interlock or safety device.

## During operation
Observe only from safe positions. Record actual speed, load, temperatures, pressures, flow, vibration and instrument units only when available from approved instruments. Compare with manufacturer/site limits; this demo has no live telemetry.

## Abnormal condition
For unusual noise, smoke, rapid temperature rise, severe vibration, leakage or a safety concern, follow the site's alarm and escalation procedure. This assistant cannot direct a real shutdown or authorize continued operation.

## Maintenance boundary
Before work requiring access, use the facility's written hazardous-energy control procedure, identify all energy sources, isolate and verify safe state, and use trained authorized personnel. Reference: U.S. OSHA 29 CFR 1910.147, https://www.osha.gov/laws-regs/regulations/standardnumber/1910/1910.147.
'''
}


def ensure_sample_documents() -> int:
    DOCS_ROOT.mkdir(parents=True,exist_ok=True)
    count=0
    for name,body in SAMPLES.items():
        path=DOCS_ROOT / name
        if not path.exists():
            path.write_text(body,encoding="utf-8")
            count+=1
    return count
