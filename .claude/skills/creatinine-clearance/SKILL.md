---
name: creatinine-clearance
description: Compute Cockcroft-Gault creatinine clearance (CCr, ml/min) from age (years), lean body weight (kg), and serum creatinine PCr (mg/dL). Use whenever a patient's renal function is needed - typically before deciding antibiotic dosing.
allowed-tools: Bash
---

# Creatinine Clearance Service

Implements the formula from the challenge:

```
CCr [ml/min] = ((140 - age) * LeanBodyWeight[kg]) / (PCr * 72)
```

## How to invoke

Run the bundled script and parse the JSON output:

```bash
python .claude/skills/creatinine-clearance/calc.py --age <years> --lbw <kg> --pcr <mg/dL>
```

Output shape:

```json
{"ccr_ml_per_min": 48.02, "formula": "((140 - age) * lbw) / (pcr * 72)", "inputs": {"age": 58, "lbw": 78.0, "pcr": 1.85}}
```

## When you have the result

Pass `ccr_ml_per_min` (and the original PCr) to the `medication-dosing` skill so it can apply the renal-impairment override rule.

## Notes

- The formula as stated in the challenge is the male Cockcroft-Gault form. A real clinical implementation would multiply by 0.85 for female patients; this POC uses the formula verbatim from the challenge spec.
- All inputs must be positive numbers. The script will exit non-zero with an error message otherwise.
