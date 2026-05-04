#!/usr/bin/env bash
# End-to-end demo of the three medical decision services for the DMCommunity Apr-2026 challenge.
# Patient: 58 y/o, 78 kg LBW, PCr 1.85, penicillin-allergic, on Coumadin.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SKILLS="$REPO_ROOT/.claude/skills"
PY="${PYTHON:-python3}"

echo "=== 1. Creatinine clearance ==="
CCR_JSON=$("$PY" "$SKILLS/creatinine-clearance/calc.py" --age 58 --lbw 78 --pcr 1.85)
echo "$CCR_JSON"
CCR=$("$PY" -c "import json,sys; print(json.loads(sys.stdin.read())['ccr_ml_per_min'])" <<< "$CCR_JSON")

echo
echo "=== 2. Medication & dosing (CCr=$CCR) ==="
DOSE_JSON=$("$PY" "$SKILLS/medication-dosing/decide.py" \
  --age 58 --pen-allergy true --ccr "$CCR" --pcr 1.85)
echo "$DOSE_JSON"
DRUG=$("$PY" -c "import json,sys; print(json.loads(sys.stdin.read())['drug'])" <<< "$DOSE_JSON")

echo
echo "=== 3. Drug interaction check ($DRUG vs Coumadin) ==="
"$PY" "$SKILLS/drug-interaction-check/check.py" \
  --proposed "$DRUG" --current Coumadin
