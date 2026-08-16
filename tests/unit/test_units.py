from aqualog.core.units import ec_to_us_cm, normalize_sample
from aqualog.domain.models import WaterSample


def test_ec_ds_m_is_normalized_to_us_cm():
    assert ec_to_us_cm(1.2, "dS/m") == 1200.0


def test_optional_multisensor_values_are_preserved():
    sample = normalize_sample(
        WaterSample(
            sample_id="X",
            temperature_c=25,
            ph=7,
            dissolved_oxygen_mg_l=6,
            ec=500,
            turbidity_ntu=12.5,
            tds_mg_l=280,
            orp_mv=210,
        )
    )
    assert sample.turbidity_ntu == 12.5
    assert sample.tds_mg_l == 280
    assert sample.orp_mv == 210
