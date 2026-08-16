from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from aqualog.data.database import SQLiteDatabase


@dataclass(frozen=True, slots=True)
class DashboardFilters:
    source_id: str | None = None
    status: str | None = None
    date_from: date | str | None = None
    date_to: date | str | None = None
    date_preset: str | None = None
    parameter: str = "ec"


@dataclass(frozen=True, slots=True)
class TrendPoint:
    date: str
    value: float
    source_id: str | None
    sample_id: str


@dataclass(frozen=True, slots=True)
class RecentSampleRow:
    sample_id: str
    source_id: str | None
    source_label: str
    date: str | None
    temperature_c: float
    ph: float
    dissolved_oxygen_mg_l: float
    ec_us_cm: float
    operational_status: str
    overall_color: str


@dataclass(frozen=True, slots=True)
class StatusDistribution:
    normal: int = 0
    review: int = 0
    alert: int = 0

    @property
    def total(self) -> int:
        return self.normal + self.review + self.alert


@dataclass(frozen=True, slots=True)
class DashboardSnapshot:
    total_samples: int
    source_count: int
    normal_count: int
    review_count: int
    alert_count: int
    attention_count: int
    compliant_count: int
    compliance_rate: float
    latest_sample_date: str | None
    status_distribution: StatusDistribution
    trend_points: tuple[TrendPoint, ...]
    recent_samples: tuple[RecentSampleRow, ...]
    last_updated: str | None


class DashboardQueryService:
    LATEST_ANALYSIS_CTE = """
    WITH latest_analysis AS (
        SELECT * FROM (
            SELECT ar.*, ROW_NUMBER() OVER (
                PARTITION BY ar.sample_id ORDER BY datetime(ar.analyzed_at) DESC, ar.id DESC
            ) AS rn FROM analysis_results ar
        ) ranked WHERE rn=1
    )
    """

    def __init__(self, database: SQLiteDatabase):
        self.database = database

    @staticmethod
    def _date_text(value: date | str | None) -> str | None:
        if value is None:
            return None
        return value.isoformat() if isinstance(value, date) else str(value)[:10]

    @classmethod
    def _where(cls, f: DashboardFilters) -> tuple[str, list[object]]:
        conditions: list[str] = []
        params: list[object] = []
        if f.source_id:
            conditions.append("s.source_id=?")
            params.append(f.source_id)
        if f.status:
            conditions.append("la.operational_status=?")
            params.append(f.status)
        if f.date_from:
            conditions.append("date(s.sampled_at)>=date(?)")
            params.append(cls._date_text(f.date_from))
        if f.date_to:
            conditions.append("date(s.sampled_at)<=date(?)")
            params.append(cls._date_text(f.date_to))
        if not f.date_from and f.date_preset in {"6m", "12m"}:
            months = -6 if f.date_preset == "6m" else -12
            conditions.append("date(s.sampled_at)>=date((SELECT MAX(sampled_at) FROM samples), ?)")
            params.append(f"{months} months")
        return (" AND ".join(conditions) if conditions else "1=1"), params

    def list_sources(self) -> list[tuple[str, str]]:
        with self.database.connect() as conn:
            rows = conn.execute(
                "SELECT source_id,COALESCE(NULLIF(source_name,''),source_id) label FROM water_sources ORDER BY label COLLATE NOCASE"
            ).fetchall()
        return [(str(r["source_id"]), str(r["label"])) for r in rows]

    def get_snapshot(
        self,
        filters: DashboardFilters | None = None,
        *,
        recent_limit: int = 5,
        trend_limit: int = 600,
    ) -> DashboardSnapshot:
        f = filters or DashboardFilters()
        where, params = self._where(f)
        parameter = (f.parameter or "ec").lower()
        exprs = {
            "temperature": "s.temperature_c",
            "ph": "s.ph",
            "do": "s.dissolved_oxygen_mg_l",
            "ec": "s.ec_us_cm",
        }
        if parameter not in exprs:
            parameter = "ec"
        expr = exprs[parameter]
        base = "FROM samples s LEFT JOIN water_sources ws ON ws.source_id=s.source_id LEFT JOIN latest_analysis la ON la.sample_id=s.sample_id"
        with self.database.connect() as conn:
            counts = conn.execute(
                self.LATEST_ANALYSIS_CTE
                + f"""
                SELECT COUNT(*) total,
                COUNT(DISTINCT CASE WHEN s.source_id IS NOT NULL THEN s.source_id END) sources,
                SUM(CASE WHEN la.operational_status='normal' THEN 1 ELSE 0 END) normal,
                SUM(CASE WHEN la.operational_status='review' THEN 1 ELSE 0 END) review,
                SUM(CASE WHEN la.operational_status='alert' THEN 1 ELSE 0 END) alert,
                SUM(CASE WHEN la.inso_compliance='compliant' THEN 1 ELSE 0 END) compliant,
                MAX(s.sampled_at) latest_sample_date
                {base} WHERE {where}
            """,
                params,
            ).fetchone()
            trend_rows = conn.execute(
                self.LATEST_ANALYSIS_CTE
                + f"""
                SELECT s.sample_id,s.source_id,s.sampled_at,{expr} value {base}
                WHERE {where} AND s.sampled_at IS NOT NULL
                ORDER BY datetime(s.sampled_at),s.sample_id LIMIT ?
            """,
                [*params, trend_limit],
            ).fetchall()
            recent_rows = conn.execute(
                self.LATEST_ANALYSIS_CTE
                + f"""
                SELECT s.sample_id,s.source_id,s.sampled_at,s.temperature_c,s.ph,s.dissolved_oxygen_mg_l,s.ec_us_cm,
                COALESCE(NULLIF(ws.source_name,''),s.source_id,'—') source_label,
                COALESCE(la.operational_status,'unknown') operational_status,
                COALESCE(la.overall_color,'gray') overall_color
                {base} WHERE {where}
                ORDER BY datetime(s.sampled_at) DESC,s.sample_id DESC LIMIT ?
            """,
                [*params, recent_limit],
            ).fetchall()
            last_updated = conn.execute("SELECT MAX(analyzed_at) FROM analysis_results").fetchone()[
                0
            ]
        total = int(counts["total"] or 0)
        normal = int(counts["normal"] or 0)
        review = int(counts["review"] or 0)
        alert = int(counts["alert"] or 0)
        compliant = int(counts["compliant"] or 0)
        distribution = StatusDistribution(normal, review, alert)
        trend = tuple(
            TrendPoint(str(r["sampled_at"]), float(r["value"]), r["source_id"], str(r["sample_id"]))
            for r in trend_rows
            if r["value"] is not None
        )
        recent = tuple(
            RecentSampleRow(
                str(r["sample_id"]),
                r["source_id"],
                str(r["source_label"]),
                r["sampled_at"],
                float(r["temperature_c"]),
                float(r["ph"]),
                float(r["dissolved_oxygen_mg_l"]),
                float(r["ec_us_cm"]),
                str(r["operational_status"]),
                str(r["overall_color"]),
            )
            for r in recent_rows
        )
        return DashboardSnapshot(
            total,
            int(counts["sources"] or 0),
            normal,
            review,
            alert,
            review + alert,
            compliant,
            (compliant / total * 100.0 if total else 0.0),
            counts["latest_sample_date"],
            distribution,
            trend,
            recent,
            last_updated,
        )
