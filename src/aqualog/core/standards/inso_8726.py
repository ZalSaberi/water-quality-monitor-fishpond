from __future__ import annotations

from dataclasses import dataclass

from aqualog.domain.enums import ParameterStatus, StandardProfile
from aqualog.domain.models import ParameterAssessment

STANDARD_NAME = "INSO 8726 (uploaded 1st edition)"


@dataclass(frozen=True, slots=True)
class ParameterRule:
    parameter: str
    unit: str
    preferred_min: float | None
    preferred_max: float | None
    suitable_min: float | None
    suitable_max: float | None
    preferred_min_inclusive: bool = True
    preferred_max_inclusive: bool = True
    suitable_min_inclusive: bool = True
    suitable_max_inclusive: bool = True


WARM_WATER_RULES: dict[str, ParameterRule] = {
    "temperature": ParameterRule("temperature", "°C", 20.0, 28.0, 16.0, 30.0),
    "ph": ParameterRule("ph", "-", 6.5, 8.5, 6.5, 9.5),
    # INSO defines 2–9 mg/L as suitable; 5 mg/L is the operational preferred lower bound.
    "dissolved_oxygen": ParameterRule("dissolved_oxygen", "mg/L", 5.0, 9.0, 2.0, 9.0),
    # Both EC upper bounds are strict, matching the wording of the standard table.
    "ec": ParameterRule(
        "ec",
        "µS/cm",
        0.0,
        3000.0,
        0.0,
        8000.0,
        preferred_max_inclusive=False,
        suitable_max_inclusive=False,
    ),
}

COLD_WATER_REFERENCE_RULES: dict[str, ParameterRule] = {
    "temperature": ParameterRule("temperature", "°C", 12.0, 16.0, 9.0, 17.0),
    "ph": ParameterRule("ph", "-", 6.5, 8.0, 6.5, 8.0),
    "dissolved_oxygen": ParameterRule("dissolved_oxygen", "mg/L", 6.0, 12.0, 6.0, 12.0),
}


def get_rules(profile: StandardProfile) -> dict[str, ParameterRule]:
    if profile is StandardProfile.WARM_WATER_RFP:
        return WARM_WATER_RULES
    if profile is StandardProfile.COLD_WATER_REFERENCE:
        return COLD_WATER_REFERENCE_RULES
    raise ValueError(f"Unsupported standard profile: {profile}")


def _inside(
    value: float,
    minimum: float | None,
    maximum: float | None,
    *,
    min_inclusive: bool,
    max_inclusive: bool,
) -> bool:
    lower = True if minimum is None else (value >= minimum if min_inclusive else value > minimum)
    upper = True if maximum is None else (value <= maximum if max_inclusive else value < maximum)
    return lower and upper


def assess(
    value: float, rule: ParameterRule, *, title_fa: str, title_en: str
) -> ParameterAssessment:
    preferred = _inside(
        value,
        rule.preferred_min,
        rule.preferred_max,
        min_inclusive=rule.preferred_min_inclusive,
        max_inclusive=rule.preferred_max_inclusive,
    )
    suitable = _inside(
        value,
        rule.suitable_min,
        rule.suitable_max,
        min_inclusive=rule.suitable_min_inclusive,
        max_inclusive=rule.suitable_max_inclusive,
    )

    if preferred:
        status = ParameterStatus.PREFERRED
        code = "PREFERRED"
        note_fa = "مقدار در محدوده ترجیحی پروفایل قرار دارد."
        note_en = "The value is within the preferred profile range."
    elif suitable:
        status = ParameterStatus.SUITABLE
        code = "SUITABLE"
        note_fa = "مقدار در محدوده مناسب استاندارد است، اما خارج از محدوده ترجیحی قرار دارد."
        note_en = "The value is suitable but outside the preferred range."
    else:
        below = rule.suitable_min is not None and value < rule.suitable_min
        status = ParameterStatus.BELOW_RANGE if below else ParameterStatus.ABOVE_RANGE
        code = "BELOW_RANGE" if below else "ABOVE_RANGE"
        note_fa = "مقدار خارج از دامنه مناسب تعریف‌شده برای این پروفایل است."
        note_en = "The value is outside the suitable range defined for this profile."

    return ParameterAssessment(
        parameter=rule.parameter,
        value=value,
        unit=rule.unit,
        status=status,
        code=code,
        title_fa=title_fa,
        title_en=title_en,
        standard=STANDARD_NAME,
        preferred_min=rule.preferred_min,
        preferred_max=rule.preferred_max,
        suitable_min=rule.suitable_min,
        suitable_max=rule.suitable_max,
        preferred_min_inclusive=rule.preferred_min_inclusive,
        preferred_max_inclusive=rule.preferred_max_inclusive,
        suitable_min_inclusive=rule.suitable_min_inclusive,
        suitable_max_inclusive=rule.suitable_max_inclusive,
        note_fa=note_fa,
        note_en=note_en,
    )
