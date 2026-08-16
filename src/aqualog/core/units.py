from __future__ import annotations

from datetime import date, datetime

from aqualog.domain.enums import ECUnit, EnvironmentType, StandardProfile
from aqualog.domain.models import NormalizedWaterSample, WaterSample

_EC_ALIASES = {
    "µs/cm": ECUnit.US_CM,
    "μs/cm": ECUnit.US_CM,
    "us/cm": ECUnit.US_CM,
    "uscm": ECUnit.US_CM,
    "µscm": ECUnit.US_CM,
    "μscm": ECUnit.US_CM,
    "ds/m": ECUnit.DS_M,
    "dsm": ECUnit.DS_M,
}


def _clean(value: object) -> str:
    return str(value).strip().lower().replace(" ", "")


def parse_ec_unit(value: ECUnit | str) -> ECUnit:
    if isinstance(value, ECUnit):
        return value
    try:
        return _EC_ALIASES[_clean(value)]
    except KeyError as exc:
        raise ValueError(f"Unsupported EC unit: {value!r}") from exc


def ec_to_us_cm(value: float, unit: ECUnit | str) -> float:
    return value * 1000.0 if parse_ec_unit(unit) is ECUnit.DS_M else value


def parse_environment(value: EnvironmentType | str) -> EnvironmentType:
    if isinstance(value, EnvironmentType):
        return value
    text = str(value or "").strip().lower()
    aliases = {
        "fish_farm": EnvironmentType.FISH_FARM,
        "fishfarm": EnvironmentType.FISH_FARM,
        "fish pond": EnvironmentType.FISH_FARM,
        "fishpond": EnvironmentType.FISH_FARM,
        "river": EnvironmentType.RIVER,
        "groundwater": EnvironmentType.GROUNDWATER,
        "greenhouse": EnvironmentType.GREENHOUSE,
        "other": EnvironmentType.OTHER,
    }
    try:
        return aliases[text]
    except KeyError as exc:
        raise ValueError(f"Unsupported environment type: {value!r}") from exc


def parse_profile(value: StandardProfile | str) -> StandardProfile:
    if isinstance(value, StandardProfile):
        return value
    text = str(value or "").strip()
    for profile in StandardProfile:
        if text.lower() == profile.value.lower():
            return profile
    raise ValueError(f"Unsupported standard profile: {value!r}")


def _optional_float(value: object) -> float | None:
    if value is None or (isinstance(value, str) and not value.strip()):
        return None
    return float(value)


def _datetime_text(value: datetime | date | str | None) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.isoformat(timespec="seconds")
    if isinstance(value, date):
        return datetime.combine(value, datetime.min.time()).isoformat(timespec="seconds")
    text = str(value).strip()
    return text or None


def normalize_sample(sample: WaterSample) -> NormalizedWaterSample:
    return NormalizedWaterSample(
        sample_id=sample.sample_id.strip(),
        temperature_c=float(sample.temperature_c),
        ph=float(sample.ph),
        dissolved_oxygen_mg_l=float(sample.dissolved_oxygen_mg_l),
        ec_us_cm=ec_to_us_cm(float(sample.ec), sample.ec_unit),
        sampled_at=_datetime_text(sample.sampled_at),
        source_id=sample.source_id,
        source_name=sample.source_name,
        source_type=sample.source_type,
        environment_type=parse_environment(sample.environment_type),
        profile_code=parse_profile(sample.profile_code),
        turbidity_ntu=_optional_float(sample.turbidity_ntu),
        tds_mg_l=_optional_float(sample.tds_mg_l),
        orp_mv=_optional_float(sample.orp_mv),
        source_class=sample.source_class,
        source_url=sample.source_url,
        weather_condition=sample.weather_condition,
        notes=sample.notes,
    )
