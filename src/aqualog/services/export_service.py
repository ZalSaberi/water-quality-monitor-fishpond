from __future__ import annotations

from pathlib import Path

import xlsxwriter

from .archive_query_service import ArchiveFilters, ArchiveQueryService


class ExportService:
    """Create the Excel deliverable required by the RFP from the current archive view."""

    def __init__(self, archive: ArchiveQueryService):
        self.archive = archive

    def export_xlsx(self, path: str | Path, filters: ArchiveFilters | None = None) -> Path:
        target = Path(path)
        if target.suffix.lower() != ".xlsx":
            target = target.with_suffix(".xlsx")
        data = self.archive.list_samples(filters or ArchiveFilters(limit=100000))
        workbook = xlsxwriter.Workbook(target)
        sheet = workbook.add_worksheet("Water Quality")
        header = workbook.add_format(
            {
                "bold": True,
                "bg_color": "#115E59",
                "font_color": "#FFFFFF",
                "align": "center",
                "border": 1,
            }
        )
        normal = workbook.add_format({"bg_color": "#DCFCE7"})
        review = workbook.add_format({"bg_color": "#FEF3C7"})
        alert = workbook.add_format({"bg_color": "#FEE2E2"})
        headers = [
            "Sample ID",
            "Source",
            "Environment",
            "Sampled At",
            "Temperature (°C)",
            "pH",
            "DO (mg/L)",
            "EC (µS/cm)",
            "INSO Compliance",
            "Operational Status",
        ]
        for col, name in enumerate(headers):
            sheet.write(0, col, name, header)
        for row_idx, row in enumerate(data.rows, start=1):
            values = [
                row.sample_id,
                row.source_label,
                row.environment_type,
                row.date or "",
                row.temperature_c,
                row.ph,
                row.dissolved_oxygen_mg_l,
                row.ec_us_cm,
                row.inso_compliance,
                row.operational_status,
            ]
            fmt = {"normal": normal, "review": review, "alert": alert}.get(row.operational_status)
            for col, value in enumerate(values):
                sheet.write(row_idx, col, value, fmt if col == 9 else None)
        sheet.freeze_panes(1, 0)
        sheet.autofilter(0, 0, max(1, len(data.rows)), len(headers) - 1)
        widths = [18, 22, 16, 22, 18, 10, 14, 16, 18, 18]
        for col, width in enumerate(widths):
            sheet.set_column(col, col, width)
        workbook.close()
        return target
