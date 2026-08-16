from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from .enums import (
    ComplianceStatus,
    ECUnit,
    EnvironmentType,
    OperationalStatus,
    ParameterStatus,
    StandardProfile,
)

NumericInput = float | int | str | None
DateTimeInput = datetime | date | str | None


@dataclass(frozen=True, slots=True)
class WaterSample:
    """Raw measurement accepted by the RFP water-quality application."""

    sample_id: str
    temperature_c: NumericInput
    ph: NumericInput
    dissolved_oxygen_mg_l: NumericInput
    ec: NumericInput
    ec_unit: ECUnit | str = ECUnit.US_CM
    sampled_at: DateTimeInput = None
    source_id: str | None = None
    source_name: str | None = None
    source_type: str | None = None
    environment_type: EnvironmentType | str = EnvironmentType.FISH_FARM
    profile_code: StandardProfile | str = StandardProfile.WARM_WATER_RFP
    turbidity_ntu: NumericInput = None
    tds_mg_l: NumericInput = None
    orp_mv: NumericInput = None
    source_class: str | None = None
    source_url: str | None = None
    weather_condition: str | None = None
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class NormalizedWaterSample:
    sample_id: str
    temperature_c: float
    ph: float
    dissolved_oxygen_mg_l: float
    ec_us_cm: float
    sampled_at: str | None = None
    source_id: str | None = None
    source_name: str | None = None
    source_type: str | None = None
    environment_type: EnvironmentType = EnvironmentType.FISH_FARM
    profile_code: StandardProfile = StandardProfile.WARM_WATER_RFP
    turbidity_ntu: float | None = None
    tds_mg_l: float | None = None
    orp_mv: float | None = None
    source_class: str | None = None
    source_url: str | None = None
    weather_condition: str | None = None
    notes: str | None = None


@dataclass(frozen=True, slots=True)
class ParameterAssessment:
    parameter: str
    value: float
    unit: str
    status: ParameterStatus
    code: str
    title_fa: str
    title_en: str
    standard: str
    preferred_min: float | None = None
    preferred_max: float | None = None
    suitable_min: float | None = None
    suitable_max: float | None = None
    preferred_min_inclusive: bool = True
    preferred_max_inclusive: bool = True
    suitable_min_inclusive: bool = True
    suitable_max_inclusive: bool = True
    note_fa: str = ""
    note_en: str = ""


@dataclass(frozen=True, slots=True)
class AnalysisResult:
    sample: NormalizedWaterSample
    temperature: ParameterAssessment
    ph: ParameterAssessment
    dissolved_oxygen: ParameterAssessment
    ec: ParameterAssessment
    compliance: ComplianceStatus
    operational_status: OperationalStatus
    overall_color: str
    alert_text: str
    noncompliant_count: int
    standard_profile: StandardProfile
    engine_version: str
    warnings: tuple[str, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return {
            "sample_id": self.sample.sample_id,
            "temperature_status": self.temperature.status.value,
            "ph_status": self.ph.status.value,
            "do_status": self.dissolved_oxygen.status.value,
            "ec_status": self.ec.status.value,
            "inso_compliance": self.compliance.value,
            "operational_status": self.operational_status.value,
            "overall_color": self.overall_color,
            "alert_text": self.alert_text,
            "noncompliant_count": self.noncompliant_count,
            "standard_profile": self.standard_profile.value,
            "engine_version": self.engine_version,
        }
