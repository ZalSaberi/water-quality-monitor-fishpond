from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from aqualog.data.database import SQLiteDatabase
from aqualog.services import (
    AnalysisService,
    ArchiveQueryService,
    DashboardQueryService,
    ExportService,
    ImportService,
    InitialDataService,
)


@dataclass(frozen=True, slots=True)
class ApplicationServices:
    database: SQLiteDatabase
    analysis: AnalysisService
    importer: ImportService
    dashboard: DashboardQueryService
    archive: ArchiveQueryService
    exporter: ExportService


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def default_database_path() -> Path:
    override = os.getenv("GROVITY_WATER_DB")
    return (
        Path(override).expanduser()
        if override
        else project_root() / "data" / "database" / "water_quality.sqlite3"
    )


def default_seed_data_path() -> Path:
    override = os.getenv("GROVITY_WATER_SEED_DATA")
    return (
        Path(override).expanduser()
        if override
        else project_root() / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"
    )


def _auto_seed_enabled() -> bool:
    value = (os.getenv("GROVITY_WATER_AUTO_SEED") or "1").strip().lower()
    return value not in {"0", "false", "no", "off"}


def build_services(database_path: str | Path | None = None) -> ApplicationServices:
    use_default = database_path is None
    db = SQLiteDatabase(database_path or default_database_path())
    db.initialize()
    analysis = AnalysisService(db)
    importer = ImportService(analysis)
    archive = ArchiveQueryService(db)
    if use_default and _auto_seed_enabled():
        InitialDataService(db, importer).ensure_seeded(default_seed_data_path())
    return ApplicationServices(
        db, analysis, importer, DashboardQueryService(db), archive, ExportService(archive)
    )
