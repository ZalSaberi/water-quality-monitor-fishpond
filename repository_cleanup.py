from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path.cwd()


def require_project_root() -> None:
    required = [ROOT / "pyproject.toml", ROOT / "src" / "aqualog"]
    if not all(path.exists() for path in required):
        raise SystemExit(
            "Run this script from the repository root (the folder containing pyproject.toml)."
        )


def remove_path(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
        print(f"removed directory: {path.relative_to(ROOT)}")
    elif path.exists():
        path.unlink()
        print(f"removed file: {path.relative_to(ROOT)}")


def remove_generated_files() -> None:
    for path in sorted(ROOT.rglob("__pycache__"), reverse=True):
        remove_path(path)

    remove_path(ROOT / ".pytest_cache")

    for path in ROOT.glob("src/*.egg-info"):
        remove_path(path)

    backup_patterns = ("*.bak", "*.bak2", "*.before_*", "*.pre_*")
    for pattern in backup_patterns:
        for path in ROOT.rglob(pattern):
            remove_path(path)

    database_dir = ROOT / "data" / "database"
    if database_dir.exists():
        for path in database_dir.iterdir():
            if path.name != ".gitkeep":
                remove_path(path)


def remove_legacy_copies() -> None:
    # The previous irrigation project is kept in its own repository, so duplicated
    # snapshots are not needed in the active water-quality codebase.
    for relative in (
        "_source",
        "legacy_reference",
        "docs/legacy",
        "data/fixtures/rfp",
        "FILES.txt",
        "MIGRATION_BUILD.md",
    ):
        remove_path(ROOT / relative)

    for relative in (
        "src/aqualog/core/assessment.py",
        "src/aqualog/core/standards/fao.py",
        "src/aqualog/core/standards/wilcox.py",
    ):
        remove_path(ROOT / relative)


def rename_tests() -> None:
    renames = {
        ROOT / "tests/unit/test_fao.py": ROOT / "tests/unit/test_inso_8726.py",
        ROOT / "tests/unit/test_formulas.py": ROOT / "tests/unit/test_units.py",
    }
    for source, target in renames.items():
        if source.exists() and not target.exists():
            source.rename(target)
            print(f"renamed: {source.relative_to(ROOT)} -> {target.relative_to(ROOT)}")


def update_smoke_script() -> None:
    path = ROOT / "scripts" / "smoke_data_layer.py"
    if not path.exists():
        return

    text = path.read_text(encoding="utf-8")
    text = re.sub(
        r'DATA\s*=\s*ROOT\s*/\s*"data"\s*/\s*"fixtures"\s*/\s*"rfp"\s*/\s*"rfp_input_20_sources\.csv"',
        'DATA = ROOT / "data" / "fixtures" / "water_quality_rfp" / "core_600.csv"',
        text,
    )
    text = re.sub(
        r'DB\s*=\s*ROOT\s*/\s*"data"\s*/\s*"database"\s*/\s*"aqualog\.sqlite3"',
        'DB = ROOT / "data" / "database" / "water_quality.sqlite3"',
        text,
    )
    path.write_text(text, encoding="utf-8")


def clean_comments() -> None:
    replacements: dict[str, dict[str, str]] = {
        "src/aqualog/ui/pages/analysis_page.py": {
            "        # Result side\n": "",
            "        # Form side\n": "",
        },
        "src/aqualog/ui/main_window.py": {
            "        # Navigation fills the flexible middle section of the sidebar.\n": "",
            "        # Keep team information anchored near the bottom of the sidebar.\n": "",
            "        # Load the bundled Grovity mark when the image asset is available.\n": "",
            "            # Avoid reserving empty space when the logo asset is missing.\n": "",
        },
        "src/aqualog/ui/widgets/header_bar.py": {
            "        # Keep physical widget ordering LTR while the Persian title itself remains RTL.\n": "        # Keep controls physically left while Persian text remains RTL.\n",
            "        # Operational controls stay on the physical left side of the header.\n": "",
            "        # The header uses a fixed product descriptor across pages.\n": "        # The product title is intentionally shared across all pages.\n",
        },
        "src/aqualog/ui/widgets/metric_card.py": {
            "        # Use physical LTR ordering while the text block itself remains RTL.\n": "        # Keep the metric value on the left and Persian labels on the right.\n",
            "        # A single stretch keeps spacing predictable across card widths.\n": "",
        },
        "src/aqualog/ui/widgets/filter_bar.py": {
            "        # Let the native combo box handle clicks on the chevron.\n": "        # The chevron is visual only; the combo box handles pointer events.\n",
            "            # Open the popup when the user clicks the text area.\n": "",
            "            # Use a pointing cursor across the full interactive control.\n": "",
            "        # In RTL mode the chevron is placed on the physical left.\n": "        # RTL layout places the chevron on the physical left.\n",
        },
        "src/aqualog/ui/rtl_layout.py": {
            "    # Physical LTR ordering is deliberate here; Persian labels remain RTL.\n": "    # Preserve physical placement without changing Persian text direction.\n",
        },
        "src/aqualog/core/standards/inso_8726.py": {
            "    # INSO suitable range is 2–9 mg/L. The 5 mg/L preferred lower bound is\n"
            "    # used operationally based on the Iranian fishpond study discussed in the project sources.\n":
            "    # INSO defines 2–9 mg/L as suitable; 5 mg/L is the operational preferred lower bound.\n",
            "    # INSO table wording is \"preferably <3000\" and \"<8000\" for warm-water fish.\n":
            "    # Both EC upper bounds are strict, matching the wording of the standard table.\n",
        },
        "src/aqualog/core/engine.py": {
            "# Backwards-friendly import name for any external code that still imports the old class.\n":
            "# Temporary compatibility alias for code written against the previous engine name.\n",
        },
    }

    for relative, file_replacements in replacements.items():
        path = ROOT / relative
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8")
        for old, new in file_replacements.items():
            text = text.replace(old, new)

        # Remove decorative separator comments if any remain.
        lines = []
        for line in text.splitlines(keepends=True):
            stripped = line.strip()
            if re.fullmatch(r"#[\s\-=*_]{5,}", stripped):
                continue
            lines.append(line)
        path.write_text("".join(lines), encoding="utf-8")



def update_project_metadata() -> None:
    path = ROOT / "pyproject.toml"
    if not path.exists():
        return
    text = path.read_text(encoding="utf-8")
    text = text.replace('version = "0.2.0"', 'version = "0.2.1"')
    path.write_text(text, encoding="utf-8")


def update_project_docs() -> None:
    architecture = ROOT / "docs" / "ARCHITECTURE.md"
    architecture.write_text(
        """# Software Architecture\n\n"
        "The application uses a layered desktop architecture with a PyQt6 interface, service layer, deterministic water-quality engine, repository layer, and local SQLite database.\n\n"
        "## Active structure\n\n"
        "```text\n"
        "src/aqualog/\n"
        "├── core/        # validation, normalization, INSO 8726 rules and analysis engine\n"
        "├── data/        # database schema, importers and repositories\n"
        "├── domain/      # domain models, enums and validation errors\n"
        "├── services/    # application workflows and UI read models\n"
        "├── ui/          # PyQt6 pages, widgets, dialogs, charts and RTL helpers\n"
        "└── resources/   # application fonts and images\n"
        "```\n\n"
        "## Data flow\n\n"
        "1. A sample is entered manually or loaded from CSV/XLSX.\n"
        "2. Input validation rejects malformed values without treating standard violations as input errors.\n"
        "3. Measurements are normalized to the internal units.\n"
        "4. The active profile evaluates temperature, pH, dissolved oxygen and EC.\n"
        "5. Compliance and operational status are derived independently.\n"
        "6. Raw measurements and derived results are stored in SQLite.\n"
        "7. Query services provide dashboard, archive and export data to the UI.\n\n"
        "## Runtime data\n\n"
        "The default development fixture is `data/fixtures/water_quality_rfp/core_600.csv`. Runtime SQLite files are local artifacts and are excluded from version control.\n\n"
        "## Scientific boundary\n\n"
        "The analysis engine does not depend on PyQt6 or SQLite. The current RFP build activates the warm-water fish-farm profile based on the project standard profile and keeps the architecture open for additional environment profiles later.\n"
        """,
        encoding="utf-8",
    )

    migration = ROOT / "docs" / "MIGRATION_NOTES.md"
    migration.write_text(
        """# Migration Notes\n\n"
        "This repository started from the desktop architecture of the earlier irrigation-water project. The active runtime has been migrated to the water-quality RFP domain.\n\n"
        "Reused components include the PyQt6 shell, RTL styling, SQLite/repository layering, import workflow, dashboard patterns and worker infrastructure.\n\n"
        "The active scientific model now uses temperature, pH, dissolved oxygen and EC. Irrigation-specific FAO, SAR and infiltration logic is no longer part of this repository's runtime. Historical implementation details remain available in the previous project repository and Git history.\n"
        """,
        encoding="utf-8",
    )


def update_gitignore() -> None:
    path = ROOT / ".gitignore"
    text = """# Python\n__pycache__/\n*.py[cod]\n.pytest_cache/\n.coverage\nhtmlcov/\n*.egg-info/\n\n# Virtual environments\n.venv/\nvenv/\nenv/\n\n# IDE and OS files\n.idea/\n.vscode/\n.DS_Store\nThumbs.db\n\n# Build output\nbuild/\ndist/\n*.spec\n\n# Runtime data\ndata/database/*\n!data/database/.gitkeep\n*.db\n*.sqlite\n*.sqlite3\n*.sqlite3-*\n\n# Local exports and logs\nexports/\nlogs/\n*.log\n\n# Local backups and delivery artifacts\n*.zip\n*.bak\n*.bak2\n*.before_*\n*.pre_*\n_source/\n"""
    path.write_text(text, encoding="utf-8")


def main() -> None:
    require_project_root()
    remove_generated_files()
    remove_legacy_copies()
    rename_tests()
    update_smoke_script()
    clean_comments()
    update_project_metadata()
    update_project_docs()
    update_gitignore()
    print("\nRepository cleanup complete.")
    print("Review the changes with: git status && git diff")


if __name__ == "__main__":
    main()
