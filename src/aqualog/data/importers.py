from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from aqualog.core.validation import validate_sample
from aqualog.domain.models import WaterSample

from .errors import ImportRowError, ImportSchemaError, UnsupportedImportFormatError


@dataclass(frozen=True, slots=True)
class ImportIssue:
    row_number: int
    sample_id: str | None
    message: str


@dataclass(frozen=True, slots=True)
class ImportBatch:
    samples: tuple[WaterSample, ...]
    issues: tuple[ImportIssue, ...]
    total_rows: int

    @property
    def valid_rows(self) -> int:
        return len(self.samples)

    @property
    def failed_rows(self) -> int:
        return len(self.issues)


class TabularWaterSampleImporter:
    """Import the RFP four core measurements while accepting common column aliases."""

    ALIASES = {
        "sample_id": {"sample_id", "sampleid", "id"},
        "sampled_at": {"timestamp", "sampled_at", "sample_date", "date", "datetime"},
        "temperature_c": {"temperature_c", "temperature", "temp_c", "tempc", "temp"},
        "ph": {"ph"},
        "dissolved_oxygen_mg_l": {
            "dissolved_oxygen_mg_l",
            "dissolved_oxygen",
            "do_mgl",
            "do_mg_l",
            "domgl",
            "do",
        },
        "ec": {"ec_uscm", "ec_u_scm", "ec_value", "electrical_conductivity", "ec"},
        "ec_unit": {"ec_unit"},
        "source_id": {"source_id", "site_id", "pond_id"},
        "source_name": {"source_name", "site_name", "pond_name"},
        "source_type": {"source_type"},
        "environment_type": {"environment_type", "environment"},
        "profile_code": {"profile_code", "standard_profile", "profile"},
        "turbidity_ntu": {"turbidity_ntu", "turbidity"},
        "tds_mg_l": {"tds_mgl", "tds_mg_l", "tds"},
        "orp_mv": {"orp_mv", "orp"},
        "source_class": {"source_class", "class"},
        "source_url": {"source_url"},
        "weather_condition": {"weather_condition", "weather"},
        "notes": {"notes", "note"},
    }
    REQUIRED = {"sample_id", "temperature_c", "ph", "dissolved_oxygen_mg_l", "ec"}

    @staticmethod
    def _clean_column(value: object) -> str:
        text = str(value).replace("\ufeff", "").strip().lower()
        text = text.replace("µ", "u").replace("μ", "u")
        text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")
        return text

    @classmethod
    def _canonical_columns(cls, columns) -> dict[str, str]:
        reverse: dict[str, str] = {}
        for canonical, aliases in cls.ALIASES.items():
            for alias in aliases:
                reverse[cls._clean_column(alias)] = canonical
        result: dict[str, str] = {}
        for original in columns:
            clean = cls._clean_column(original)
            result[str(original)] = reverse.get(clean, clean)
        return result

    def load(self, path: str | Path, *, continue_on_error: bool = True) -> ImportBatch:
        path = Path(path)
        dataframe = self._read(path)
        dataframe = dataframe.rename(columns=self._canonical_columns(dataframe.columns))
        missing = sorted(self.REQUIRED.difference(dataframe.columns))
        if missing:
            raise ImportSchemaError("Missing required column(s): " + ", ".join(missing))

        samples: list[WaterSample] = []
        issues: list[ImportIssue] = []
        seen_ids: set[str] = set()
        for zero_index, row in dataframe.iterrows():
            row_number = int(zero_index) + 2
            sid = self._text(row.get("sample_id"))
            try:
                sample = self._row_to_sample(row)
                if sample.sample_id in seen_ids:
                    raise ImportRowError(
                        f"Duplicate sample_id inside import file: {sample.sample_id}"
                    )
                validate_sample(sample)
                seen_ids.add(sample.sample_id)
                samples.append(sample)
            except Exception as exc:
                issues.append(ImportIssue(row_number, sid, str(exc)))
                if not continue_on_error:
                    raise ImportRowError(f"Import failed at row {row_number}: {exc}") from exc
        return ImportBatch(tuple(samples), tuple(issues), len(dataframe))

    def _read(self, path: Path) -> pd.DataFrame:
        suffix = path.suffix.lower()
        if suffix == ".csv":
            return pd.read_csv(path, encoding="utf-8-sig")
        if suffix in {".xlsx", ".xlsm"}:
            return pd.read_excel(path, engine="openpyxl")
        raise UnsupportedImportFormatError(
            f"Unsupported import format {suffix!r}; use .csv, .xlsx or .xlsm"
        )

    @staticmethod
    def _clean_value(value: Any) -> Any:
        if value is None:
            return None
        try:
            if pd.isna(value):
                return None
        except (TypeError, ValueError):
            pass
        if isinstance(value, str):
            value = value.strip()
            return value if value else None
        return value

    @classmethod
    def _text(cls, value: Any) -> str | None:
        v = cls._clean_value(value)
        return None if v is None else str(v).strip()

    @classmethod
    def _datetime(cls, value: Any) -> datetime | date | str | None:
        v = cls._clean_value(value)
        if v is None:
            return None
        if isinstance(v, pd.Timestamp):
            return v.to_pydatetime()
        if isinstance(v, (datetime, date)):
            return v
        return str(v).strip()

    def _row_to_sample(self, row: pd.Series) -> WaterSample:
        return WaterSample(
            sample_id=self._text(row.get("sample_id")) or "",
            sampled_at=self._datetime(row.get("sampled_at")),
            source_id=self._text(row.get("source_id")),
            source_name=self._text(row.get("source_name")),
            source_type=self._text(row.get("source_type")),
            environment_type=self._text(row.get("environment_type")) or "fish_farm",
            profile_code=self._text(row.get("profile_code")) or "WarmWater_RFP",
            temperature_c=self._clean_value(row.get("temperature_c")),
            ph=self._clean_value(row.get("ph")),
            dissolved_oxygen_mg_l=self._clean_value(row.get("dissolved_oxygen_mg_l")),
            ec=self._clean_value(row.get("ec")),
            ec_unit=self._text(row.get("ec_unit")) or "µS/cm",
            turbidity_ntu=self._clean_value(row.get("turbidity_ntu")),
            tds_mg_l=self._clean_value(row.get("tds_mg_l")),
            orp_mv=self._clean_value(row.get("orp_mv")),
            source_class=self._text(row.get("source_class")),
            source_url=self._text(row.get("source_url")),
            weather_condition=self._text(row.get("weather_condition")),
            notes=self._text(row.get("notes")),
        )
