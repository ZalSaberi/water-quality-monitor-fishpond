from aqualog.data.database import SQLiteDatabase
from aqualog.domain.models import WaterSample
from aqualog.services.analysis_service import AnalysisService
from aqualog.services.archive_query_service import ArchiveQueryService
from aqualog.services.export_service import ExportService


def test_excel_export_is_created(tmp_path):
    db = SQLiteDatabase(tmp_path / "export.sqlite3")
    db.initialize()
    AnalysisService(db).analyze(
        WaterSample(
            sample_id="E1",
            sampled_at="2026-01-01",
            temperature_c=25,
            ph=7.5,
            dissolved_oxygen_mg_l=6,
            ec=900,
        )
    )
    path = ExportService(ArchiveQueryService(db)).export_xlsx(tmp_path / "out.xlsx")
    assert path.exists() and path.stat().st_size > 1000
