from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
import sqlite3

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS water_sources (
    source_id TEXT PRIMARY KEY,
    source_name TEXT,
    source_type TEXT,
    environment_type TEXT,
    location TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS samples (
    sample_id TEXT PRIMARY KEY,
    source_id TEXT,
    sampled_at TEXT,
    environment_type TEXT NOT NULL,
    profile_code TEXT NOT NULL,
    temperature_c REAL NOT NULL,
    ph REAL NOT NULL,
    dissolved_oxygen_mg_l REAL NOT NULL,
    ec_us_cm REAL NOT NULL,
    turbidity_ntu REAL,
    tds_mg_l REAL,
    orp_mv REAL,
    source_class TEXT,
    source_url TEXT,
    weather_condition TEXT,
    notes TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (source_id) REFERENCES water_sources(source_id)
        ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS analysis_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sample_id TEXT NOT NULL,
    engine_version TEXT NOT NULL,
    standard_profile TEXT NOT NULL,
    analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    temperature_code TEXT NOT NULL,
    temperature_status TEXT NOT NULL,
    ph_code TEXT NOT NULL,
    ph_status TEXT NOT NULL,
    do_code TEXT NOT NULL,
    do_status TEXT NOT NULL,
    ec_code TEXT NOT NULL,
    ec_status TEXT NOT NULL,
    noncompliant_count INTEGER NOT NULL,
    inso_compliance TEXT NOT NULL,
    operational_status TEXT NOT NULL,
    overall_color TEXT NOT NULL,
    alert_text TEXT NOT NULL,
    warnings_json TEXT NOT NULL,
    FOREIGN KEY (sample_id) REFERENCES samples(sample_id)
        ON UPDATE CASCADE ON DELETE CASCADE,
    UNIQUE(sample_id, engine_version, standard_profile)
);

CREATE INDEX IF NOT EXISTS idx_samples_source_time
    ON samples(source_id, sampled_at);
CREATE INDEX IF NOT EXISTS idx_samples_environment
    ON samples(environment_type, profile_code);
CREATE INDEX IF NOT EXISTS idx_analysis_sample
    ON analysis_results(sample_id, analyzed_at);
CREATE INDEX IF NOT EXISTS idx_analysis_operational
    ON analysis_results(operational_status, inso_compliance);
"""


class SQLiteDatabase:
    def __init__(self, path: str | Path):
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def initialize(self) -> None:
        with self.transaction() as connection:
            connection.executescript(SCHEMA_SQL)

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()
