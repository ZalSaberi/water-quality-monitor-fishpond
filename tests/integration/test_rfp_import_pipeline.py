from pathlib import Path

from aqualog.data.database import SQLiteDatabase
from aqualog.services.analysis_service import AnalysisService
from aqualog.services.import_service import ImportService

CORE = (
    Path(__file__).resolve().parents[2] / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"
)


def test_core_600_imports_without_errors(tmp_path):
    db = SQLiteDatabase(tmp_path / "import.sqlite3")
    db.initialize()
    report = ImportService(AnalysisService(db)).import_and_analyze(CORE, persist=True)
    assert report.total_rows == 600
    assert report.imported_rows == 600
    assert report.successful_rows == 600
    assert report.failed_rows == 0
