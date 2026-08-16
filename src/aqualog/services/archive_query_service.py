from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from aqualog.data.database import SQLiteDatabase
from aqualog.data.repositories import WaterSampleRepository
from aqualog.domain.models import WaterSample


@dataclass(frozen=True, slots=True)
class ArchiveFilters:
    search: str | None = None
    source_id: str | None = None
    status: str | None = None
    compliance: str | None = None
    date_from: date | str | None = None
    date_to: date | str | None = None
    limit: int = 500
    offset: int = 0


@dataclass(frozen=True, slots=True)
class ArchiveSampleRow:
    sample_id: str
    source_id: str | None
    source_label: str
    source_type: str | None
    environment_type: str
    date: str | None
    temperature_c: float
    ph: float
    dissolved_oxygen_mg_l: float
    ec_us_cm: float
    inso_compliance: str
    operational_status: str
    overall_color: str


@dataclass(frozen=True, slots=True)
class ArchivePageData:
    rows: tuple[ArchiveSampleRow, ...]
    total_count: int


class ArchiveQueryService:
    LATEST_ANALYSIS_CTE = """
    WITH latest_analysis AS (
        SELECT * FROM (
            SELECT ar.*,ROW_NUMBER() OVER (PARTITION BY ar.sample_id ORDER BY datetime(ar.analyzed_at) DESC,ar.id DESC) rn
            FROM analysis_results ar
        ) ranked WHERE rn=1
    )
    """

    def __init__(self, database: SQLiteDatabase):
        self.database = database
        self.samples = WaterSampleRepository(database)

    @staticmethod
    def _date_text(v: date | str | None) -> str | None:
        if v is None:
            return None
        return v.isoformat() if isinstance(v, date) else str(v)[:10]

    @classmethod
    def _where(cls, f: ArchiveFilters) -> tuple[str, list[object]]:
        c: list[str] = []
        p: list[object] = []
        if f.search and f.search.strip():
            needle = f"%{f.search.strip()}%"
            c.append("(s.sample_id LIKE ? OR s.source_id LIKE ? OR ws.source_name LIKE ?)")
            p.extend([needle, needle, needle])
        if f.source_id:
            c.append("s.source_id=?")
            p.append(f.source_id)
        if f.status:
            c.append("la.operational_status=?")
            p.append(f.status)
        if f.compliance:
            c.append("la.inso_compliance=?")
            p.append(f.compliance)
        if f.date_from:
            c.append("date(s.sampled_at)>=date(?)")
            p.append(cls._date_text(f.date_from))
        if f.date_to:
            c.append("date(s.sampled_at)<=date(?)")
            p.append(cls._date_text(f.date_to))
        return (" AND ".join(c) if c else "1=1"), p

    def list_sources(self) -> list[tuple[str, str]]:
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT source_id,COALESCE(NULLIF(source_name,''),source_id) label FROM water_sources ORDER BY label COLLATE NOCASE"
            ).fetchall()
        return [(str(r["source_id"]), str(r["label"])) for r in rows]

    def list_samples(self, filters: ArchiveFilters | None = None) -> ArchivePageData:
        f = filters or ArchiveFilters()
        where, params = self._where(f)
        base = "FROM samples s LEFT JOIN water_sources ws ON ws.source_id=s.source_id LEFT JOIN latest_analysis la ON la.sample_id=s.sample_id"
        with self.database.connect() as conn:
            total = int(
                conn.execute(
                    self.LATEST_ANALYSIS_CTE + f"SELECT COUNT(*) {base} WHERE {where}", params
                ).fetchone()[0]
            )
            rows = conn.execute(
                self.LATEST_ANALYSIS_CTE
                + f"""
                SELECT s.sample_id,s.source_id,s.sampled_at,s.environment_type,s.temperature_c,s.ph,s.dissolved_oxygen_mg_l,s.ec_us_cm,
                ws.source_type,COALESCE(NULLIF(ws.source_name,''),s.source_id,'—') source_label,
                COALESCE(la.inso_compliance,'unknown') inso_compliance,
                COALESCE(la.operational_status,'unknown') operational_status,
                COALESCE(la.overall_color,'gray') overall_color
                {base} WHERE {where}
                ORDER BY datetime(s.sampled_at) DESC,s.sample_id DESC LIMIT ? OFFSET ?
            """,
                [*params, max(1, f.limit), max(0, f.offset)],
            ).fetchall()
        return ArchivePageData(
            tuple(
                ArchiveSampleRow(
                    str(r["sample_id"]),
                    r["source_id"],
                    str(r["source_label"]),
                    r["source_type"],
                    str(r["environment_type"]),
                    r["sampled_at"],
                    float(r["temperature_c"]),
                    float(r["ph"]),
                    float(r["dissolved_oxygen_mg_l"]),
                    float(r["ec_us_cm"]),
                    str(r["inso_compliance"]),
                    str(r["operational_status"]),
                    str(r["overall_color"]),
                )
                for r in rows
            ),
            total,
        )

    def get_sample(self, sample_id: str) -> WaterSample | None:
        return self.samples.get(sample_id)
