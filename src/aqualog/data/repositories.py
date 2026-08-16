from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from enum import Enum
from typing import Any

from aqualog.domain.enums import ECUnit
from aqualog.domain.models import AnalysisResult, WaterSample

from .database import SQLiteDatabase


def _enum_value(value: object) -> str:
    return str(value.value) if isinstance(value, Enum) else str(value)


def _optional_float(value: object) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return float(value)


@dataclass(frozen=True, slots=True)
class StoredAnalysis:
    sample_id: str
    engine_version: str
    standard_profile: str
    analyzed_at: str
    temperature_code: str
    ph_code: str
    do_code: str
    ec_code: str
    inso_compliance: str
    operational_status: str
    overall_color: str
    alert_text: str
    warnings: tuple[str, ...]


class _Repository:
    def __init__(self, database: SQLiteDatabase):
        self.database = database


class WaterSourceRepository(_Repository):
    def upsert_from_sample(
        self, sample: WaterSample, *, connection: sqlite3.Connection | None = None
    ) -> None:
        if not sample.source_id:
            return
        query = """
        INSERT INTO water_sources(source_id, source_name, source_type, environment_type)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(source_id) DO UPDATE SET
            source_name = COALESCE(excluded.source_name, water_sources.source_name),
            source_type = COALESCE(excluded.source_type, water_sources.source_type),
            environment_type = COALESCE(excluded.environment_type, water_sources.environment_type),
            updated_at = CURRENT_TIMESTAMP
        """
        params = (
            sample.source_id,
            sample.source_name,
            sample.source_type,
            _enum_value(sample.environment_type),
        )
        if connection is not None:
            connection.execute(query, params)
        else:
            with self.database.transaction() as conn:
                conn.execute(query, params)

    def count(self) -> int:
        with self.database.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM water_sources").fetchone()[0])


class WaterSampleRepository(_Repository):
    def upsert(self, sample: WaterSample, *, connection: sqlite3.Connection | None = None) -> None:
        from aqualog.core.units import normalize_sample

        s = normalize_sample(sample)
        query = """
        INSERT INTO samples(
            sample_id, source_id, sampled_at, environment_type, profile_code,
            temperature_c, ph, dissolved_oxygen_mg_l, ec_us_cm,
            turbidity_ntu, tds_mg_l, orp_mv, source_class, source_url,
            weather_condition, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(sample_id) DO UPDATE SET
            source_id=excluded.source_id,
            sampled_at=excluded.sampled_at,
            environment_type=excluded.environment_type,
            profile_code=excluded.profile_code,
            temperature_c=excluded.temperature_c,
            ph=excluded.ph,
            dissolved_oxygen_mg_l=excluded.dissolved_oxygen_mg_l,
            ec_us_cm=excluded.ec_us_cm,
            turbidity_ntu=excluded.turbidity_ntu,
            tds_mg_l=excluded.tds_mg_l,
            orp_mv=excluded.orp_mv,
            source_class=excluded.source_class,
            source_url=excluded.source_url,
            weather_condition=excluded.weather_condition,
            notes=excluded.notes,
            updated_at=CURRENT_TIMESTAMP
        """
        params = (
            s.sample_id,
            s.source_id,
            s.sampled_at,
            s.environment_type.value,
            s.profile_code.value,
            s.temperature_c,
            s.ph,
            s.dissolved_oxygen_mg_l,
            s.ec_us_cm,
            s.turbidity_ntu,
            s.tds_mg_l,
            s.orp_mv,
            s.source_class,
            s.source_url,
            s.weather_condition,
            s.notes,
        )
        if connection is not None:
            connection.execute(query, params)
        else:
            with self.database.transaction() as conn:
                conn.execute(query, params)

    def get(self, sample_id: str) -> WaterSample | None:
        with self.database.connect() as conn:
            row = conn.execute(
                """
                SELECT s.*, ws.source_name, ws.source_type
                FROM samples s LEFT JOIN water_sources ws ON ws.source_id=s.source_id
                WHERE s.sample_id=?
                """,
                (sample_id,),
            ).fetchone()
        return None if row is None else self._from_row(row)

    def list_all(self, *, limit: int | None = None, offset: int = 0) -> list[WaterSample]:
        sql = """
        SELECT s.*, ws.source_name, ws.source_type
        FROM samples s LEFT JOIN water_sources ws ON ws.source_id=s.source_id
        ORDER BY COALESCE(s.sampled_at,''), s.sample_id
        """
        params: tuple[Any, ...] = ()
        if limit is not None:
            sql += " LIMIT ? OFFSET ?"
            params = (limit, offset)
        with self.database.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [self._from_row(row) for row in rows]

    def count(self) -> int:
        with self.database.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM samples").fetchone()[0])

    def delete(self, sample_id: str) -> bool:
        with self.database.transaction() as conn:
            cursor = conn.execute("DELETE FROM samples WHERE sample_id=?", (sample_id,))
            return cursor.rowcount > 0

    @staticmethod
    def _from_row(row: sqlite3.Row) -> WaterSample:
        return WaterSample(
            sample_id=str(row["sample_id"]),
            source_id=row["source_id"],
            source_name=row["source_name"],
            source_type=row["source_type"],
            sampled_at=row["sampled_at"],
            environment_type=row["environment_type"],
            profile_code=row["profile_code"],
            temperature_c=row["temperature_c"],
            ph=row["ph"],
            dissolved_oxygen_mg_l=row["dissolved_oxygen_mg_l"],
            ec=row["ec_us_cm"],
            ec_unit=ECUnit.US_CM,
            turbidity_ntu=row["turbidity_ntu"],
            tds_mg_l=row["tds_mg_l"],
            orp_mv=row["orp_mv"],
            source_class=row["source_class"],
            source_url=row["source_url"],
            weather_condition=row["weather_condition"],
            notes=row["notes"],
        )


class AnalysisResultRepository(_Repository):
    def upsert(
        self,
        result: AnalysisResult,
        *,
        engine_version: str,
        standard_profile: str,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        query = """
        INSERT INTO analysis_results(
            sample_id, engine_version, standard_profile,
            temperature_code, temperature_status, ph_code, ph_status,
            do_code, do_status, ec_code, ec_status,
            noncompliant_count, inso_compliance, operational_status,
            overall_color, alert_text, warnings_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(sample_id, engine_version, standard_profile) DO UPDATE SET
            analyzed_at=CURRENT_TIMESTAMP,
            temperature_code=excluded.temperature_code,
            temperature_status=excluded.temperature_status,
            ph_code=excluded.ph_code, ph_status=excluded.ph_status,
            do_code=excluded.do_code, do_status=excluded.do_status,
            ec_code=excluded.ec_code, ec_status=excluded.ec_status,
            noncompliant_count=excluded.noncompliant_count,
            inso_compliance=excluded.inso_compliance,
            operational_status=excluded.operational_status,
            overall_color=excluded.overall_color,
            alert_text=excluded.alert_text,
            warnings_json=excluded.warnings_json
        """
        params = (
            result.sample.sample_id,
            engine_version,
            standard_profile,
            result.temperature.code,
            result.temperature.status.value,
            result.ph.code,
            result.ph.status.value,
            result.dissolved_oxygen.code,
            result.dissolved_oxygen.status.value,
            result.ec.code,
            result.ec.status.value,
            result.noncompliant_count,
            result.compliance.value,
            result.operational_status.value,
            result.overall_color,
            result.alert_text,
            json.dumps(result.warnings, ensure_ascii=False),
        )
        if connection is not None:
            connection.execute(query, params)
        else:
            with self.database.transaction() as conn:
                conn.execute(query, params)

    def get_latest(self, sample_id: str) -> StoredAnalysis | None:
        with self.database.connect() as conn:
            row = conn.execute(
                "SELECT * FROM analysis_results WHERE sample_id=? ORDER BY datetime(analyzed_at) DESC,id DESC LIMIT 1",
                (sample_id,),
            ).fetchone()
        if row is None:
            return None
        return StoredAnalysis(
            sample_id=str(row["sample_id"]),
            engine_version=str(row["engine_version"]),
            standard_profile=str(row["standard_profile"]),
            analyzed_at=str(row["analyzed_at"]),
            temperature_code=str(row["temperature_code"]),
            ph_code=str(row["ph_code"]),
            do_code=str(row["do_code"]),
            ec_code=str(row["ec_code"]),
            inso_compliance=str(row["inso_compliance"]),
            operational_status=str(row["operational_status"]),
            overall_color=str(row["overall_color"]),
            alert_text=str(row["alert_text"] or ""),
            warnings=tuple(json.loads(row["warnings_json"])),
        )

    def count(self) -> int:
        with self.database.connect() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM analysis_results").fetchone()[0])
