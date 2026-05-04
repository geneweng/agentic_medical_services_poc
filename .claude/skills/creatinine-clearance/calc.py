#!/usr/bin/env python3
"""Cockcroft-Gault creatinine clearance, per the DMCommunity Apr-2026 challenge spec."""
import argparse
import json
import sys


def creatinine_clearance(age: float, lbw_kg: float, pcr: float) -> float:
    if age <= 0 or lbw_kg <= 0 or pcr <= 0:
        raise ValueError("age, lbw, and pcr must all be positive")
    return ((140 - age) * lbw_kg) / (pcr * 72)


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--age", type=float, required=True, help="Patient age in years")
    p.add_argument("--lbw", type=float, required=True, help="Lean body weight in kg")
    p.add_argument("--pcr", type=float, required=True, help="Serum creatinine in mg/dL")
    args = p.parse_args()

    try:
        ccr = creatinine_clearance(args.age, args.lbw, args.pcr)
    except ValueError as e:
        print(json.dumps({"error": str(e)}), file=sys.stderr)
        return 2

    result = {
        "ccr_ml_per_min": round(ccr, 2),
        "formula": "((140 - age) * lbw) / (pcr * 72)",
        "inputs": {"age": args.age, "lbw": args.lbw, "pcr": args.pcr},
    }
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
