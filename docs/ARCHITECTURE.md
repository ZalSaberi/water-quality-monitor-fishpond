# Software Architecture

"
        "The application uses a layered desktop architecture with a PyQt6 interface, service layer, deterministic water-quality engine, repository layer, and local SQLite database.

"
        "## Active structure

"
        "```text
"
        "src/aqualog/
"
        "├── core/        # validation, normalization, INSO 8726 rules and analysis engine
"
        "├── data/        # database schema, importers and repositories
"
        "├── domain/      # domain models, enums and validation errors
"
        "├── services/    # application workflows and UI read models
"
        "├── ui/          # PyQt6 pages, widgets, dialogs, charts and RTL helpers
"
        "└── resources/   # application fonts and images
"
        "```

"
        "## Data flow

"
        "1. A sample is entered manually or loaded from CSV/XLSX.
"
        "2. Input validation rejects malformed values without treating standard violations as input errors.
"
        "3. Measurements are normalized to the internal units.
"
        "4. The active profile evaluates temperature, pH, dissolved oxygen and EC.
"
        "5. Compliance and operational status are derived independently.
"
        "6. Raw measurements and derived results are stored in SQLite.
"
        "7. Query services provide dashboard, archive and export data to the UI.

"
        "## Runtime data

"
        "The default development fixture is `data/fixtures/water_quality_rfp/core_600.csv`. Runtime SQLite files are local artifacts and are excluded from version control.

"
        "## Scientific boundary

"
        "The analysis engine does not depend on PyQt6 or SQLite. The current RFP build activates the warm-water fish-farm profile based on the project standard profile and keeps the architecture open for additional environment profiles later.
"
        