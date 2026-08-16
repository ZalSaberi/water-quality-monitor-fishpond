# Water Quality RFP Fixtures

This directory is generated from `6172_Water_Quality_Master_Dataset.xlsx` prepared for the project.

- `core_600.csv`: 600 real freshwater-fishpond sensor samples selected for software QA. It is deliberately balanced by the **application** status (200 Normal / 200 Review / 200 Alert), so it must not be used to estimate real-world prevalence.
- `boundary_tests.csv`: boundary fixtures for Temperature, pH, DO and EC.
- `iran_study_validation.csv`: extracted mean measurements from the Iranian warm-water fishpond study used as a local validation reference.
- `standard_profiles.csv`: tabular copy of the profile ranges used by the project.

The source dataset class (`source_class`) is preserved as provenance metadata only. Application status is recomputed by the Python rule engine and is not copied from the source label.
