# Data Dictionary v0.2

## Required sample fields

| Field | Type | Unit | Purpose |
|---|---|---|---|
| `sample_id` | text | — | unique sample identifier |
| `sampled_at` | datetime/text | — | registration / sampling date-time |
| `temperature_c` | float | °C | RFP core parameter |
| `ph` | float | — | RFP core parameter |
| `dissolved_oxygen_mg_l` | float | mg/L | RFP core parameter |
| `ec` / persisted `ec_us_cm` | float | µS/cm or dS/m input | RFP core parameter |
| `environment_type` | text | — | defaults to `fish_farm` |
| `profile_code` | text | — | defaults to `WarmWater_RFP` |

## Optional sample fields

`turbidity_ntu`, `tds_mg_l`, `orp_mv`, `source_class`, `source_url`, `source_id`, `source_name`, `source_type`, `weather_condition`, `notes`.

## Derived analysis fields

For each core parameter: `preferred`, `suitable`, `below_range`, or `above_range`.

Global outputs:

- `inso_compliance`: `compliant` / `non_compliant`
- `operational_status`: `normal` / `review` / `alert`
- `alert_text`
- `noncompliant_count`
- `engine_version`
- `standard_profile`
