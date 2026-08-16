from aqualog.core.standards.inso_8726 import WARM_WATER_RULES


def test_warm_water_profile_matches_master_rules():
    assert (
        WARM_WATER_RULES["temperature"].suitable_min,
        WARM_WATER_RULES["temperature"].suitable_max,
    ) == (16.0, 30.0)
    assert (WARM_WATER_RULES["ph"].suitable_min, WARM_WATER_RULES["ph"].suitable_max) == (6.5, 9.5)
    assert (
        WARM_WATER_RULES["dissolved_oxygen"].suitable_min,
        WARM_WATER_RULES["dissolved_oxygen"].suitable_max,
    ) == (2.0, 9.0)
    assert WARM_WATER_RULES["ec"].preferred_max == 3000.0
    assert WARM_WATER_RULES["ec"].suitable_max == 8000.0
    assert not WARM_WATER_RULES["ec"].preferred_max_inclusive
    assert not WARM_WATER_RULES["ec"].suitable_max_inclusive
