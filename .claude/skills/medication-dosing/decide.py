#!/usr/bin/env python3
"""Antibiotic selection and dosing per the DMCommunity Apr-2026 challenge spec.

Rule precedence (the spec is ambiguous; we make it explicit here):
  Drug:  penicillin allergy > age band
  Dose:  renal-impairment override > age band default
"""
import argparse
import json
import sys
from typing import TypedDict


class Decision(TypedDict):
    drug: str
    dose_mg: int
    interval_hours: int
    duration_days: int
    reasoning: list[str]


def _parse_bool(s: str) -> bool:
    if s.lower() in ("true", "t", "yes", "y", "1"):
        return True
    if s.lower() in ("false", "f", "no", "n", "0"):
        return False
    raise argparse.ArgumentTypeError(f"expected boolean, got {s!r}")


def select_drug(age: float, penicillin_allergy: bool) -> tuple[str, str]:
    if penicillin_allergy:
        return "Levofloxacin", "penicillin-allergic -> Levofloxacin"
    if age < 18:
        return "Cefuroxime", f"age {age} < 18 -> Cefuroxime"
    return "Amoxicillin", f"age {age} >= 18 (adult) -> Amoxicillin"


def select_dose(age: float, ccr: float, pcr: float) -> tuple[int, str]:
    if ccr < 50 and pcr > 1.4:
        return 200, f"renal override (CCr {ccr} < 50 AND PCr {pcr} > 1.4) -> 200 mg q24h x 14 d"
    if 15 <= age <= 60:
        return 500, f"age {age} in [15, 60] -> 500 mg q24h x 14 d"
    return 200, f"age {age} outside [15, 60] -> 200 mg q24h x 14 d"


def decide(age: float, penicillin_allergy: bool, ccr: float, pcr: float) -> Decision:
    drug, drug_reason = select_drug(age, penicillin_allergy)
    dose, dose_reason = select_dose(age, ccr, pcr)
    return Decision(
        drug=drug,
        dose_mg=dose,
        interval_hours=24,
        duration_days=14,
        reasoning=[drug_reason, dose_reason],
    )


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--age", type=float, required=True)
    p.add_argument("--pen-allergy", type=_parse_bool, required=True,
                   help="Penicillin allergy: true|false")
    p.add_argument("--ccr", type=float, required=True, help="Creatinine clearance, ml/min")
    p.add_argument("--pcr", type=float, required=True, help="Serum creatinine, mg/dL")
    args = p.parse_args()

    if args.age <= 0 or args.ccr <= 0 or args.pcr <= 0:
        print(json.dumps({"error": "age, ccr, and pcr must all be positive"}), file=sys.stderr)
        return 2

    print(json.dumps(decide(args.age, args.pen_allergy, args.ccr, args.pcr), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
