from __future__ import annotations

from aqualog.domain.enums import (
    ComplianceStatus,
    OperationalStatus,
    ParameterStatus,
    StandardProfile,
)
from aqualog.domain.models import AnalysisResult, WaterSample

from .standards.inso_8726 import assess, get_rules
from .units import normalize_sample
from .validation import validate_sample


class WaterQualityAnalysisEngine:
    VERSION = "2.0.0"
    STANDARD_PROFILE = StandardProfile.WARM_WATER_RFP.value

    def analyze(self, sample: WaterSample) -> AnalysisResult:
        validate_sample(sample)
        normalized = normalize_sample(sample)
        rules = get_rules(normalized.profile_code)
        if normalized.profile_code is StandardProfile.COLD_WATER_REFERENCE and "ec" not in rules:
            raise ValueError(
                "ColdWater_reference does not define a numeric EC range in the uploaded INSO table; it is reference-only in this build."
            )

        temperature = assess(
            normalized.temperature_c, rules["temperature"], title_fa="دما", title_en="Temperature"
        )
        ph = assess(normalized.ph, rules["ph"], title_fa="pH", title_en="pH")
        dissolved_oxygen = assess(
            normalized.dissolved_oxygen_mg_l,
            rules["dissolved_oxygen"],
            title_fa="اکسیژن محلول",
            title_en="Dissolved Oxygen",
        )
        ec = assess(
            normalized.ec_us_cm,
            rules["ec"],
            title_fa="هدایت الکتریکی",
            title_en="Electrical Conductivity",
        )
        items = (temperature, ph, dissolved_oxygen, ec)

        outside = {ParameterStatus.BELOW_RANGE, ParameterStatus.ABOVE_RANGE}
        noncompliant_count = sum(item.status in outside for item in items)
        compliance = (
            ComplianceStatus.NON_COMPLIANT if noncompliant_count else ComplianceStatus.COMPLIANT
        )

        hard_alert = (
            temperature.status in outside
            or ph.status in outside
            or dissolved_oxygen.status is ParameterStatus.BELOW_RANGE
            or ec.status is ParameterStatus.ABOVE_RANGE
        )
        if hard_alert:
            operational = OperationalStatus.ALERT
            color = "red"
        elif (
            any(item.status is ParameterStatus.SUITABLE for item in items)
            or dissolved_oxygen.status is ParameterStatus.ABOVE_RANGE
        ):
            operational = OperationalStatus.REVIEW
            color = "yellow"
        else:
            operational = OperationalStatus.NORMAL
            color = "green"

        alerts: list[str] = []
        mapping = {
            "temperature": "دما",
            "ph": "pH",
            "dissolved_oxygen": "اکسیژن محلول",
            "ec": "EC",
        }
        for item in items:
            if item.status is ParameterStatus.BELOW_RANGE:
                alerts.append(f"{mapping[item.parameter]} پایین‌تر از دامنه مناسب است")
            elif item.status is ParameterStatus.ABOVE_RANGE:
                if item.parameter == "dissolved_oxygen":
                    alerts.append(
                        "اکسیژن محلول بالاتر از دامنه درج‌شده در جدول استاندارد است؛ بررسی شرایط استخر توصیه می‌شود"
                    )
                else:
                    alerts.append(f"{mapping[item.parameter]} بالاتر از دامنه مناسب است")
        alert_text = "؛ ".join(alerts)

        warnings: list[str] = []
        if operational is OperationalStatus.REVIEW:
            warnings.append("حداقل یک پارامتر خارج از محدوده ترجیحی است و نیاز به بررسی دارد.")
        if operational is OperationalStatus.ALERT:
            warnings.append("حداقل یک پارامتر در وضعیت هشدار قرار دارد.")
        if dissolved_oxygen.status is ParameterStatus.ABOVE_RANGE:
            warnings.append(
                "DO بالا به‌صورت هشدار تطابق ثبت می‌شود، اما در شدت عملیاتی به‌تنهایی وضعیت Review ایجاد می‌کند."
            )

        return AnalysisResult(
            sample=normalized,
            temperature=temperature,
            ph=ph,
            dissolved_oxygen=dissolved_oxygen,
            ec=ec,
            compliance=compliance,
            operational_status=operational,
            overall_color=color,
            alert_text=alert_text,
            noncompliant_count=noncompliant_count,
            standard_profile=normalized.profile_code,
            engine_version=self.VERSION,
            warnings=tuple(warnings),
        )
