from __future__ import annotations

from aqualog.domain.enums import EnvironmentType, StandardProfile

SUPPORTED_ENVIRONMENT_PROFILES: dict[EnvironmentType, frozenset[StandardProfile]] = {
    EnvironmentType.FISH_FARM: frozenset({StandardProfile.WARM_WATER_RFP}),
}


def is_environment_profile_supported(
    environment: EnvironmentType,
    profile: StandardProfile,
) -> bool:
    return profile in SUPPORTED_ENVIRONMENT_PROFILES.get(environment, frozenset())
