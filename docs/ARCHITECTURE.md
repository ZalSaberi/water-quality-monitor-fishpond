# Software Architecture

The application follows a layered desktop architecture. PyQt6 owns presentation, application services coordinate workflows, the water-quality engine performs deterministic analysis, repositories handle persistence, and SQLite stores local runtime data.

## Active structure

```text
src/aqualog/
├── core/        # validation, unit normalization, profile compatibility and INSO rules
├── data/        # SQLite schema, importers and repositories
├── domain/      # domain models, enums and validation errors
├── services/    # analysis, import, dashboard, archive, seed and export workflows
├── ui/          # PyQt6 pages, widgets, dialogs, charts and RTL helpers
└── resources/   # bundled fonts and images
```

## Data flow

1. A sample is entered manually or imported from CSV/XLSX.
2. Input validation checks required fields, numeric sanity, units, environment and profile compatibility.
3. Measurements are normalized to the internal units.
4. The active standard profile evaluates temperature, pH, dissolved oxygen and EC.
5. Compliance and operational status are derived independently.
6. Raw measurements and analysis results are stored in SQLite.
7. Query services provide dashboard, archive and export data to the UI.

## Environment and profile boundary

The current prototype enables only `fish_farm + WarmWater_RFP`. Other environment enum values are reserved for future product expansion and are rejected by backend validation until a reviewed standard profile is implemented for them.

## Runtime data

The default development fixture is `data/fixtures/water_quality_rfp/core_600.csv`. Runtime SQLite files and local exports are excluded from version control.

## Scientific boundary

The analysis engine has no dependency on PyQt6 or SQLite. Scientific rules remain isolated from presentation and persistence so future environment profiles can be added without replacing the application shell.
