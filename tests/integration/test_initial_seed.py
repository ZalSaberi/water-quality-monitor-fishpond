from pathlib import Path

from aqualog.data.database import SQLiteDatabase
from aqualog.services.analysis_service import AnalysisService
from aqualog.services.import_service import ImportService
from aqualog.services.seed_service import InitialDataService

CORE = (
    Path(__file__).resolve().parents[2] / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"
)


def test_initial_seed_populates_600_samples_once(tmp_path):
    db = SQLiteDatabase(tmp_path / "seed.sqlite3")
    db.initialize()
    initial = InitialDataService(db, ImportService(AnalysisService(db)))
    first = initial.ensure_seeded(CORE)
    second = initial.ensure_seeded(CORE)
    assert first.seeded and first.imported_rows == 600 and first.analyzed_rows == 600
    assert second.status == "already-populated"
