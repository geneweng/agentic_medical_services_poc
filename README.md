# Agentic Medical Services — DMCommunity Apr-2026 Challenge

A submission for the [DMCommunity April 2026 challenge](https://dmcommunity.org/challenge-apr-2026/), built as a set of **Claude Code skills**.

The challenge asks for an "agentic" medical-therapy advisor in which an LLM orchestrates **three loosely-coupled rule-based decision services**:

1. **Medication & Dosing Rules** — pick antibiotic + dose from age, allergy, renal status
2. **Creatinine Clearance** — Cockcroft–Gault calculation
3. **Drug Interaction Check** — lookup against `ConflictingMedications.csv`

This solution implements each service as its own self-contained **Claude Code skill** under `.claude/skills/`. A fourth orchestrator skill, `medical-therapy-advisor`, composes them. The LLM (Claude Code itself) is the agent: it reads the user's patient scenario, loads the orchestrator skill on demand, and follows the documented call sequence.

> **Disclaimer.** This is a proof-of-concept. The drug data is illustrative, not clinically authoritative. Do not use it for actual patient care.

---

## Architecture

```
User scenario  →  medical-therapy-advisor (orchestrator skill)
                        │
                        ├─► creatinine-clearance        (calc.py)
                        ├─► medication-dosing           (decide.py)
                        └─► drug-interaction-check      (check.py + ConflictingMedications.csv)
                        │
                        ▼
                 Therapy plan + warnings
```

Each rule service is a small Python script invoked via `Bash`. The orchestrator skill never re-implements rules — it only knows the call sequence and how to assemble the final answer. This keeps the three services genuinely loosely coupled: each can be invoked, tested, or swapped in isolation.

### Why skills?

- **Loaded on demand.** Skills don't bloat every conversation; Claude only loads `medical-therapy-advisor` when the user actually describes a patient case.
- **The agent loop is built in.** Claude Code is the orchestrator runtime — no separate Anthropic SDK harness required to demonstrate "agentic" behavior.
- **Reviewable as code.** Each service's rules live in a SKILL.md (intent) and a Python script (deterministic execution). A reviewer can audit either independently.

---

## Encoded rules (with explicit precedence)

The challenge spec lists rules as a flat bullet list, which leaves two precedence questions ambiguous. We resolve them as follows and document the choices in the skill files:

### Drug selection — **penicillin allergy is a hard constraint**

| # | Condition | Drug |
|---|-----------|------|
| 1 | `penicillin_allergy == true` | **Levofloxacin** |
| 2 | else if `age < 18` | **Cefuroxime** |
| 3 | else (`age >= 18`) | **Amoxicillin** |

Rationale: an allergy is a safety constraint, so it overrides the adult-vs-child default. Without this precedence, a 16-y/o penicillin-allergic patient would have two candidate drugs (Cefuroxime and Levofloxacin) and no rule to disambiguate.

### Dose — **renal impairment overrides the age-band default**

| # | Condition | Dose | Schedule |
|---|-----------|------|----------|
| 1 | `CCr < 50` **and** `PCr > 1.4` | **200 mg** | every 24 h × 14 d |
| 2 | else if `15 ≤ age ≤ 60` | **500 mg** | every 24 h × 14 d |
| 3 | else | **200 mg** | every 24 h × 14 d |

Rationale: the renal-impairment rule is a safety adjustment and is always the more conservative choice, so it must win over the higher age-band dose.

---

## Worked example (the challenge's scenario)

> *A 58-year-old patient weighing 78 kg with creatinine level of 1.85, penicillin allergy, currently taking Coumadin.*

```
PATIENT
  Age: 58     LBW: 78 kg     PCr: 1.85     Penicillin allergy: yes
  Current meds: Coumadin

RENAL FUNCTION
  CCr = ((140-58) * 78) / (1.85 * 72) = 48.02 ml/min   (Cockcroft-Gault)

THERAPY
  Levofloxacin 200 mg every 24 h x 14 d
  Why:
    - penicillin-allergic -> Levofloxacin
    - renal override (CCr 48.02 < 50 AND PCr 1.85 > 1.4) -> 200 mg q24h x 14 d

INTERACTIONS
  !! MAJOR INTERACTION WARNING !!
  Major   Levofloxacin x Coumadin
          Levofloxacin may potentiate the anticoagulant effect of warfarin
          (Coumadin); monitor INR closely and adjust dose as needed.
```

---

## How to run

### Inside Claude Code

```bash
cd agentic_medical_services_poc
claude
```

Then type something like:

> *I have a 58-year-old patient, 78 kg, serum creatinine 1.85, penicillin-allergic, currently on Coumadin. What antibiotic therapy do you recommend?*

Claude will auto-load `medical-therapy-advisor` (its description matches the request), then invoke the three sibling skills in order and present the therapy plan above.

### Standalone (no Claude required)

```bash
bash examples/run_demo.sh
```

Runs all three services with the challenge's example inputs and prints each step's JSON output.

You can also invoke any single service directly:

```bash
python .claude/skills/creatinine-clearance/calc.py --age 58 --lbw 78 --pcr 1.85
python .claude/skills/medication-dosing/decide.py --age 58 --pen-allergy true --ccr 48.02 --pcr 1.85
python .claude/skills/drug-interaction-check/check.py --proposed Levofloxacin --current Coumadin
```

### Tests

```bash
pip install pytest
pytest tests/
```

Covers each rule branch, both age boundaries, the renal-override interaction, and the interaction-lookup edge cases (case-insensitive, order-independent, multi-med).

---

## Repository layout

```
agentic_medical_services_poc/
├── README.md                                # this file
├── examples/
│   ├── patient_example.json                 # the challenge's 58 y/o case
│   └── run_demo.sh                          # end-to-end CLI demo
├── tests/
│   └── test_services.py                     # pytest suite
└── .claude/
    └── skills/
        ├── medical-therapy-advisor/         # orchestrator (no script)
        │   └── SKILL.md
        ├── medication-dosing/
        │   ├── SKILL.md
        │   └── decide.py
        ├── creatinine-clearance/
        │   ├── SKILL.md
        │   └── calc.py
        └── drug-interaction-check/
            ├── SKILL.md
            ├── check.py
            └── ConflictingMedications.csv
```

---

## Requirements

- Python 3.10+ (uses PEP 604 type hints and `TypedDict`)
- pytest (only for running tests)
- Claude Code (only if you want to run it as an agentic skill chain)

No third-party Python packages are required at runtime.
