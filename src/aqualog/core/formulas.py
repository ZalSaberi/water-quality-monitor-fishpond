from __future__ import annotations


def calculate_tds_ec_factor(*, tds_mg_l: float, ec_us_cm: float) -> float:
    """Optional QA helper retained for multisensor/river data provenance checks."""
    if ec_us_cm <= 0:
        raise ValueError("EC must be greater than zero.")
    return tds_mg_l / ec_us_cm
