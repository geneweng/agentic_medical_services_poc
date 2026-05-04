---
name: medical-therapy-advisor
description: End-to-end antibiotic-therapy advisor for an adult or pediatric patient. Use when the user describes a patient case (age, weight, serum creatinine, allergies, current medications) and asks for a recommended drug, dose, schedule, and any drug-interaction warnings. Orchestrates the creatinine-clearance, medication-dosing, and drug-interaction-check skills.
---

# Medical Therapy Advisor (orchestrator)

This skill is the entry point for the DMCommunity Apr-2026 "Agentic Medical Services" challenge. It does **not** contain rules itself — it composes three sibling decision services in a fixed order.

## Workflow

### 1. Parse the patient scenario into structured fields

Required:
- `age` (years)
- `lean_body_weight_kg`
- `pcr` (serum creatinine, mg/dL)
- `penicillin_allergy` (true/false)
- `current_medications` (list, possibly empty)

If the user's description is missing any required field, ask them for it before proceeding. Do not invent values.

### 2. Compute creatinine clearance

Invoke the `creatinine-clearance` skill:

```bash
python .claude/skills/creatinine-clearance/calc.py \
  --age <age> --lbw <lean_body_weight_kg> --pcr <pcr>
```

Capture `ccr_ml_per_min` from the JSON output.

### 3. Choose drug + dose

Invoke the `medication-dosing` skill with the CCr from step 2:

```bash
python .claude/skills/medication-dosing/decide.py \
  --age <age> --pen-allergy <true|false> --ccr <ccr_ml_per_min> --pcr <pcr>
```

Capture `drug`, `dose_mg`, `interval_hours`, `duration_days`, and the `reasoning` array.

### 4. Check for drug interactions

Invoke the `drug-interaction-check` skill with the chosen drug and the patient's current meds:

```bash
python .claude/skills/drug-interaction-check/check.py \
  --proposed <drug> --current <med1> <med2> ...
```

If `current_medications` is empty, you may skip this step and report "no current medications listed".

### 5. Present the final therapy plan

Format the response as:

```
PATIENT
  Age: <age>     LBW: <kg>     PCr: <pcr>     Penicillin allergy: <yes|no>
  Current meds: <comma list or "none">

RENAL FUNCTION
  CCr = <value> ml/min  (Cockcroft-Gault)

THERAPY
  <Drug> <dose> mg every <interval> h x <duration> d
  Why:
    - <reasoning[0]>
    - <reasoning[1]>

INTERACTIONS
  [if conflicts exist, list each: SEVERITY  proposed x current — note]
  [if empty: "No known interactions found in the local dataset."]
  [if any Major: prefix block with "!! MAJOR INTERACTION WARNING !!"]
```

## Important

- This is a proof-of-concept built for the DMCommunity Apr-2026 challenge. The drug data is illustrative, not clinically authoritative. Always remind the user to defer to a licensed clinician.
- Do **not** re-implement any of the rules in this orchestrator — always call the sibling skills so the rule logic stays in one place.
