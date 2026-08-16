from __future__ import annotations

import math

from aqualog.domain.errors import ValidationIssue, WaterSampleValidationError
from aqualog.domain.models import WaterSample

from .profile_registry import is_environment_profile_supported
from .units import parse_ec_unit, parse_environment, parse_profile


def _number(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str) and not value.strip():
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def validate_sample(sample: WaterSample) -> None:
    issues: list[ValidationIssue] = []
    if not isinstance(sample.sample_id, str) or not sample.sample_id.strip():
        issues.append(
            ValidationIssue(
                "sample_id", "REQUIRED", "شناسه نمونه الزامی است.", "Sample ID is required."
            )
        )

    values = {
        "temperature_c": _number(sample.temperature_c),
        "ph": _number(sample.ph),
        "dissolved_oxygen_mg_l": _number(sample.dissolved_oxygen_mg_l),
        "ec": _number(sample.ec),
    }
    labels = {
        "temperature_c": "دما",
        "ph": "pH",
        "dissolved_oxygen_mg_l": "اکسیژن محلول",
        "ec": "EC",
    }
    for field, value in values.items():
        original = getattr(sample, field)
        if original is None or (isinstance(original, str) and not original.strip()):
            issues.append(
                ValidationIssue(
                    field, "REQUIRED", f"مقدار {labels[field]} الزامی است.", f"{field} is required."
                )
            )
        elif value is None:
            issues.append(
                ValidationIssue(
                    field,
                    "NOT_NUMERIC",
                    f"مقدار {labels[field]} باید عددی و متناهی باشد.",
                    f"{field} must be a finite number.",
                )
            )

    ph = values["ph"]
    if ph is not None and not 0.0 <= ph <= 14.0:
        issues.append(
            ValidationIssue(
                "ph",
                "OUT_OF_RANGE",
                "مقدار pH باید بین ۰ و ۱۴ باشد.",
                "pH must be between 0 and 14.",
            )
        )
    do = values["dissolved_oxygen_mg_l"]
    if do is not None and do < 0:
        issues.append(
            ValidationIssue(
                "dissolved_oxygen_mg_l",
                "NEGATIVE",
                "اکسیژن محلول نمی‌تواند منفی باشد.",
                "Dissolved oxygen cannot be negative.",
            )
        )
    ec = values["ec"]
    if ec is not None and ec < 0:
        issues.append(
            ValidationIssue("ec", "NEGATIVE", "EC نمی‌تواند منفی باشد.", "EC cannot be negative.")
        )
    temp = values["temperature_c"]
    if temp is not None and not -10.0 <= temp <= 60.0:
        issues.append(
            ValidationIssue(
                "temperature_c",
                "IMPLAUSIBLE",
                "دمای آب خارج از بازه فیزیکی قابل قبول برای ورود داده است.",
                "Water temperature is outside the accepted input sanity range.",
            )
        )

    try:
        parse_ec_unit(sample.ec_unit)
    except ValueError:
        issues.append(
            ValidationIssue(
                "ec_unit",
                "UNSUPPORTED_UNIT",
                "واحد EC باید µS/cm یا dS/m باشد.",
                "EC unit must be µS/cm or dS/m.",
            )
        )
    environment = None
    profile = None

    try:
        environment = parse_environment(sample.environment_type)
    except ValueError:
        issues.append(
            ValidationIssue(
                "environment_type",
                "UNSUPPORTED",
                "نوع محیط پشتیبانی نمی‌شود.",
                "Unsupported environment type.",
            )
        )

    try:
        profile = parse_profile(sample.profile_code)
    except ValueError:
        issues.append(
            ValidationIssue(
                "profile_code",
                "UNSUPPORTED",
                "پروفایل استاندارد پشتیبانی نمی‌شود.",
                "Unsupported standard profile.",
            )
        )

    if (
        environment is not None
        and profile is not None
        and not is_environment_profile_supported(environment, profile)
    ):
        issues.append(
            ValidationIssue(
                "profile_code",
                "PROFILE_NOT_AVAILABLE",
                "برای محیط انتخاب‌شده هنوز پروفایل استاندارد فعال نشده است.",
                "The selected standard profile is not implemented for this environment.",
            )
        )

    if issues:
        raise WaterSampleValidationError(issues)
