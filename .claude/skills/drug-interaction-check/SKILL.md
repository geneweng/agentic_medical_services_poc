---
name: drug-interaction-check
description: Check a proposed medication against the patient's current medications for clinically significant interactions. Returns severity (Major/Moderate/Minor) plus a clinical note for each conflict found. Use after the medication-dosing skill has chosen a drug.
allowed-tools: Bash
---

# Drug Interaction Service

Looks up the proposed antibiotic against each of the patient's current medications in the local `ConflictingMedications.csv` data file.

- Lookups are **case-insensitive** and **order-independent** — `(A, B)` and `(B, A)` match the same row.
- Empty result list means no known interactions in the local dataset (does **not** prove safety; this POC ships an illustrative dataset).

## Data file

`ConflictingMedications.csv`, sibling of this `SKILL.md`. Columns:

```
drug_a,drug_b,severity,note
```

Severity values: `Major` | `Moderate` | `Minor`.

## How to invoke

```bash
python .claude/skills/drug-interaction-check/check.py \
  --proposed <drug-name> \
  --current <drug1> <drug2> ...
```

Output shape:

```json
[
  {
    "proposed": "Levofloxacin",
    "current": "Coumadin",
    "severity": "Major",
    "note": "Levofloxacin may potentiate warfarin's anticoagulant effect; monitor INR closely."
  }
]
```

## When you have the result

Always present **Major** conflicts prominently in the final therapy plan. Surface Moderate/Minor as advisories. If the list is empty, state "no known interactions found in the local dataset" rather than implying safety.
