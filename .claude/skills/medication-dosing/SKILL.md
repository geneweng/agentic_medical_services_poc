---
name: medication-dosing
description: Choose the antibiotic and dosing regimen for a patient given age (years), penicillin-allergy flag, serum creatinine PCr (mg/dL), and creatinine clearance CCr (ml/min). Use after CCr has been computed by the creatinine-clearance skill.
allowed-tools: Bash
---

# Medication & Dosing Service

Encodes the rule set from the DMCommunity Apr-2026 challenge. The challenge spec lists rules as a flat list; this service applies an **explicit precedence** because the rules can otherwise conflict.

## Drug selection (penicillin allergy is a hard constraint)

1. If `penicillin_allergy` is true → **Levofloxacin**
2. Else if `age < 18` → **Cefuroxime**
3. Else (age ≥ 18) → **Amoxicillin**

## Dose & schedule

All regimens are once daily for 14 days; only the dose differs.

- **Default by age band**:
  - 15 ≤ age ≤ 60 → **500 mg** every 24 h × 14 d
  - age < 15 or age > 60 → **200 mg** every 24 h × 14 d
- **Renal-impairment override** (always wins): if `CCr < 50` **and** `PCr > 1.4` → **200 mg** every 24 h × 14 d

## How to invoke

```bash
python .claude/skills/medication-dosing/decide.py \
  --age <years> --pen-allergy <true|false> --ccr <ml/min> --pcr <mg/dL>
```

Output shape:

```json
{
  "drug": "Levofloxacin",
  "dose_mg": 200,
  "interval_hours": 24,
  "duration_days": 14,
  "reasoning": [
    "penicillin-allergic -> Levofloxacin",
    "renal override (CCr 48.02 < 50 AND PCr 1.85 > 1.4) -> 200 mg q24h x 14 d"
  ]
}
```

The `reasoning` array makes the rule trace explicit so a reviewer can audit the decision.

## When you have the result

Pass the chosen `drug` plus the patient's current medications to the `drug-interaction-check` skill before presenting the final therapy plan.
