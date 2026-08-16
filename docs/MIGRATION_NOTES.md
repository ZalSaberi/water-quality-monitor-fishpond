# Migration Notes

This repository started from the desktop architecture of the earlier irrigation-water project. The active runtime has been migrated to the water-quality domain required by project 6172.

## Reused architecture

The migration kept the PyQt6 application shell, RTL styling, SQLite/repository layering, import workflow, dashboard patterns, worker infrastructure and test structure.

## Replaced domain logic

The active scientific model now uses temperature, pH, dissolved oxygen and electrical conductivity. Irrigation-specific FAO, SAR, TDS assessment and EC-SAR infiltration logic are not part of this repository's runtime.

Historical irrigation implementation details remain available in the previous repository and in Git history. They are intentionally not duplicated in the active source tree.

## Current runtime scope

Only the warm-water fish-farm profile is enabled. Environment values such as greenhouse, river and groundwater are retained for future expansion, but backend validation rejects them until an approved profile is implemented.
