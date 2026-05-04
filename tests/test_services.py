"""Pytest suite for the three medical decision services.

Each service is imported from its skill directory by appending the skill path to sys.path.
"""
import importlib.util
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILLS = REPO_ROOT / ".claude" / "skills"


def _load(module_name: str, file_path: Path):
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


calc = _load("ccr_calc", SKILLS / "creatinine-clearance" / "calc.py")
decide = _load("dose_decide", SKILLS / "medication-dosing" / "decide.py")
check = _load("interaction_check", SKILLS / "drug-interaction-check" / "check.py")


# ---------- creatinine-clearance ----------

class TestCreatinineClearance:
    def test_challenge_example(self):
        # 58 y/o, 78 kg, PCr 1.85 -> ~48.02
        assert round(calc.creatinine_clearance(58, 78, 1.85), 2) == 48.02

    def test_known_value(self):
        # 30 y/o, 70 kg, PCr 1.0 -> ((140-30)*70)/(1.0*72) = 7700/72 = 106.94
        assert round(calc.creatinine_clearance(30, 70, 1.0), 2) == 106.94

    def test_zero_or_negative_inputs_raise(self):
        with pytest.raises(ValueError):
            calc.creatinine_clearance(0, 70, 1.0)
        with pytest.raises(ValueError):
            calc.creatinine_clearance(50, -1, 1.0)
        with pytest.raises(ValueError):
            calc.creatinine_clearance(50, 70, 0)


# ---------- medication-dosing: drug selection ----------

class TestDrugSelection:
    def test_adult_no_allergy_gets_amoxicillin(self):
        drug, _ = decide.select_drug(40, penicillin_allergy=False)
        assert drug == "Amoxicillin"

    def test_child_no_allergy_gets_cefuroxime(self):
        drug, _ = decide.select_drug(10, penicillin_allergy=False)
        assert drug == "Cefuroxime"

    def test_adult_with_allergy_gets_levofloxacin(self):
        drug, _ = decide.select_drug(58, penicillin_allergy=True)
        assert drug == "Levofloxacin"

    def test_child_with_allergy_gets_levofloxacin_allergy_overrides_age(self):
        drug, _ = decide.select_drug(10, penicillin_allergy=True)
        assert drug == "Levofloxacin"

    def test_age_18_boundary_is_adult(self):
        drug, _ = decide.select_drug(18, penicillin_allergy=False)
        assert drug == "Amoxicillin"


# ---------- medication-dosing: dose selection ----------

class TestDoseSelection:
    def test_adult_in_band_normal_renal_gets_500(self):
        dose, _ = decide.select_dose(age=40, ccr=100, pcr=0.9)
        assert dose == 500

    def test_age_15_lower_band_edge_gets_500(self):
        dose, _ = decide.select_dose(age=15, ccr=100, pcr=0.9)
        assert dose == 500

    def test_age_60_upper_band_edge_gets_500(self):
        dose, _ = decide.select_dose(age=60, ccr=100, pcr=0.9)
        assert dose == 500

    def test_age_14_below_band_gets_200(self):
        dose, _ = decide.select_dose(age=14, ccr=100, pcr=0.9)
        assert dose == 200

    def test_age_61_above_band_gets_200(self):
        dose, _ = decide.select_dose(age=61, ccr=100, pcr=0.9)
        assert dose == 200

    def test_renal_override_drops_500_to_200(self):
        # In-band age would be 500, but renal override wins
        dose, reason = decide.select_dose(age=40, ccr=48.02, pcr=1.85)
        assert dose == 200
        assert "renal override" in reason

    def test_renal_override_needs_both_conditions_low_ccr_alone_not_enough(self):
        dose, _ = decide.select_dose(age=40, ccr=40, pcr=1.0)  # PCr not > 1.4
        assert dose == 500

    def test_renal_override_needs_both_conditions_high_pcr_alone_not_enough(self):
        dose, _ = decide.select_dose(age=40, ccr=100, pcr=2.0)  # CCr not < 50
        assert dose == 500


# ---------- medication-dosing: end-to-end decide() ----------

class TestDecideE2E:
    def test_challenge_example(self):
        result = decide.decide(age=58, penicillin_allergy=True, ccr=48.02, pcr=1.85)
        assert result["drug"] == "Levofloxacin"
        assert result["dose_mg"] == 200
        assert result["interval_hours"] == 24
        assert result["duration_days"] == 14
        assert len(result["reasoning"]) == 2


# ---------- drug-interaction-check ----------

class TestInteractionCheck:
    @pytest.fixture
    def rows(self):
        return check.load_interactions()

    def test_levofloxacin_coumadin_is_major(self, rows):
        conflicts = check.find_conflicts("Levofloxacin", ["Coumadin"], rows)
        assert len(conflicts) == 1
        assert conflicts[0]["severity"] == "Major"

    def test_case_insensitive(self, rows):
        conflicts = check.find_conflicts("LEVOFLOXACIN", ["coumadin"], rows)
        assert len(conflicts) == 1

    def test_order_independent(self, rows):
        # Coumadin proposed, Levofloxacin current — same row should match
        conflicts = check.find_conflicts("Coumadin", ["Levofloxacin"], rows)
        assert len(conflicts) == 1

    def test_no_conflict_returns_empty(self, rows):
        conflicts = check.find_conflicts("Amoxicillin", ["Lisinopril"], rows)
        assert conflicts == []

    def test_multiple_current_meds_returns_only_conflicts(self, rows):
        conflicts = check.find_conflicts("Levofloxacin", ["Coumadin", "Lisinopril", "Metformin"], rows)
        assert len(conflicts) == 1
        assert conflicts[0]["current"] == "Coumadin"

    def test_empty_current_list(self, rows):
        assert check.find_conflicts("Levofloxacin", [], rows) == []
