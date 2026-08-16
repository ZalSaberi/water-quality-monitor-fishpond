import csv
from pathlib import Path

from aqualog.core.engine import WaterQualityAnalysisEngine
from aqualog.domain.models import WaterSample

CORE = (
    Path(__file__).resolve().parents[2] / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"
)


def test_all_600_master_expected_outputs_match_python_engine():
    engine = WaterQualityAnalysisEngine()
    with CORE.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 600
    for row in rows:
        result = engine.analyze(
            WaterSample(
                sample_id=row["sample_id"],
                sampled_at=row["timestamp"],
                environment_type=row["environment_type"],
                profile_code=row["profile_code"],
                temperature_c=row["temp_C"],
                ph=row["pH"],
                dissolved_oxygen_mg_l=row["do_mgL"],
                ec=row["ec_uScm"],
                turbidity_ntu=row["turbidity_NTU"],
                tds_mg_l=row["tds_mgL"],
                orp_mv=row["orp_mV"],
                source_class=row["source_class"],
                source_url=row["source_url"],
            )
        )
        assert result.temperature.status.value == row["temp_status"].lower(), row["sample_id"]
        assert result.ph.status.value == row["ph_status"].lower(), row["sample_id"]
        assert result.dissolved_oxygen.status.value == row["do_status"].lower(), row["sample_id"]
        assert result.ec.status.value == row["ec_status"].lower(), row["sample_id"]
        assert result.compliance.value == row["inso_compliance"].lower().replace("-", "_"), row[
            "sample_id"
        ]
        assert result.operational_status.value == row["operational_status"].lower(), row[
            "sample_id"
        ]
