from pathlib import Path

from aqualog.data.database import SQLiteDatabase
from aqualog.services.analysis_service import AnalysisService
from aqualog.services.archive_query_service import ArchiveFilters, ArchiveQueryService
from aqualog.services.dashboard_query_service import DashboardFilters, DashboardQueryService
from aqualog.services.import_service import ImportService

CORE = (
    Path(__file__).resolve().parents[2] / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"
)


def _seed(tmp_path):
    db = SQLiteDatabase(tmp_path / "query.sqlite3")
    db.initialize()
    ImportService(AnalysisService(db)).import_and_analyze(CORE)
    return db


def test_dashboard_matches_balanced_qa_fixture(tmp_path):
    db = _seed(tmp_path)
    snap = DashboardQueryService(db).get_snapshot(DashboardFilters(parameter="do"))
    assert snap.total_samples == 600
    assert (snap.normal_count, snap.review_count, snap.alert_count) == (200, 200, 200)
    assert len(snap.trend_points) == 600


def test_archive_can_filter_alerts(tmp_path):
    db = _seed(tmp_path)
    data = ArchiveQueryService(db).list_samples(ArchiveFilters(status="alert", limit=1000))
    assert data.total_count == 200
    assert all(r.operational_status == "alert" for r in data.rows)
