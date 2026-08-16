from __future__ import annotations

from enum import Enum


class ECUnit(str, Enum):
    US_CM = "µS/cm"
    DS_M = "dS/m"


class ParameterStatus(str, Enum):
    PREFERRED = "preferred"
    SUITABLE = "suitable"
    BELOW_RANGE = "below_range"
    ABOVE_RANGE = "above_range"


class ComplianceStatus(str, Enum):
    COMPLIANT = "compliant"
    NON_COMPLIANT = "non_compliant"


class OperationalStatus(str, Enum):
    NORMAL = "normal"
    REVIEW = "review"
    ALERT = "alert"


class EnvironmentType(str, Enum):
    FISH_FARM = "fish_farm"
    RIVER = "river"
    GROUNDWATER = "groundwater"
    GREENHOUSE = "greenhouse"
    OTHER = "other"


class StandardProfile(str, Enum):
    WARM_WATER_RFP = "WarmWater_RFP"
    COLD_WATER_REFERENCE = "ColdWater_reference"
