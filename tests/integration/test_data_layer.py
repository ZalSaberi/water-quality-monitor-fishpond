from aqualog.data.database import SQLiteDatabase
from aqualog.domain.models import WaterSample
from aqualog.services.analysis_service import AnalysisService


def test_sample_and_analysis_persist_round_trip(tmp_path):
    db = SQLiteDatabase(tmp_path / "test.sqlite3")
    db.initialize()
    service = AnalysisService(db)
    sample = WaterSample(
        sample_id="POND-1",
        source_id="P1",
        source_name="استخر ۱",
        sampled_at="2026-01-01T10:00:00",
        temperature_c=25,
        ph=7.4,
        dissolved_oxygen_mg_l=6.2,
        ec=850,
    )
    result = service.analyze(sample)
    stored = service.samples.get("POND-1")
    analysis = service.results.get_latest("POND-1")
    assert stored is not None
    assert float(stored.temperature_c) == 25
    assert analysis is not None
    assert analysis.operational_status == result.operational_status.value
    assert service.sources.count() == 1
