import csv
from pathlib import Path

from aqualog.core.engine import WaterQualityAnalysisEngine
from aqualog.domain.models import WaterSample

STUDY = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "fixtures"
    / "water_quality_rfp"
    / "iran_study_validation.csv"
)


def test_iranian_fishpond_study_rows_follow_same_rule_engine():
    engine = WaterQualityAnalysisEngine()
    with STUDY.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 8
    for i, row in enumerate(rows, 1):
        result = engine.analyze(
            WaterSample(
                sample_id=f"IR-{i}",
                temperature_c=row["temp_mean_C"],
                ph=row["pH_mean"],
                dissolved_oxygen_mg_l=row["DO_mean_mgL"],
                ec=row["EC_mean_uScm"],
            )
        )
        assert result.temperature.status.value == row["temp_status"].lower()
        assert result.ph.status.value == row["ph_status"].lower()
        assert result.dissolved_oxygen.status.value == row["do_status"].lower()
        assert result.ec.status.value == row["ec_status"].lower()
        assert result.operational_status.value == row["operational_status"].lower()
