import csv
from pathlib import Path

import pytest

from aqualog.core.engine import WaterQualityAnalysisEngine
from aqualog.domain.errors import WaterSampleValidationError
from aqualog.domain.models import WaterSample

FIXTURE = (
    Path(__file__).resolve().parents[2]
    / "data"
    / "fixtures"
    / "water_quality_rfp"
    / "boundary_tests.csv"
)


def _status(v: str) -> str:
    return v.strip().lower().replace("-", "_")


def test_all_master_boundary_cases_match_engine():
    engine = WaterQualityAnalysisEngine()
    with FIXTURE.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 21
    for row in rows:
        result = engine.analyze(
            WaterSample(
                sample_id=row["case_id"],
                temperature_c=row["temp_C"],
                ph=row["pH"],
                dissolved_oxygen_mg_l=row["do_mgL"],
                ec=row["ec_uScm"],
            )
        )
        assert result.temperature.status.value == _status(row["temp_status"]), row["case_id"]
        assert result.ph.status.value == _status(row["ph_status"]), row["case_id"]
        assert result.dissolved_oxygen.status.value == _status(row["do_status"]), row["case_id"]
        assert result.ec.status.value == _status(row["ec_status"]), row["case_id"]
        assert result.compliance.value == _status(row["inso_compliance"]), row["case_id"]
        assert result.operational_status.value == _status(row["operational_status"]), row["case_id"]


def test_source_class_does_not_change_application_result():
    engine = WaterQualityAnalysisEngine()
    base = dict(sample_id="A", temperature_c=25, ph=7.5, dissolved_oxygen_mg_l=7, ec=1000)
    a = engine.analyze(WaterSample(**base, source_class="Severe"))
    b = engine.analyze(WaterSample(**{**base, "sample_id": "B"}, source_class="Normal"))
    assert a.operational_status == b.operational_status
    assert a.compliance == b.compliance


def test_rejects_profile_for_unsupported_environment():
    engine = WaterQualityAnalysisEngine()
    sample = WaterSample(
        sample_id="GREENHOUSE-001",
        environment_type="greenhouse",
        profile_code="WarmWater_RFP",
        temperature_c=25,
        ph=7.5,
        dissolved_oxygen_mg_l=6,
        ec=1000,
    )

    with pytest.raises(WaterSampleValidationError) as exc_info:
        engine.analyze(sample)

    assert any(issue.code == "PROFILE_NOT_AVAILABLE" for issue in exc_info.value.issues)
