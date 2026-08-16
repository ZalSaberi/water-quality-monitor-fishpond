from __future__ import annotations

from PyQt6.QtCore import QDate, pyqtSignal
from PyQt6.QtWidgets import (
    QCheckBox,
    QDateEdit,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from aqualog.services.archive_query_service import ArchiveFilters, ArchiveQueryService
from aqualog.services.export_service import ExportService
from aqualog.ui.models import ArchiveSamplesTableModel, StatusPillDelegate
from aqualog.ui.widgets import Card, StatePanel
from aqualog.ui.widgets.filter_bar import FilterComboBox


class SamplesPage(QWidget):
    sample_detail_requested = pyqtSignal(str)
    toast_requested = pyqtSignal(str, str)

    def __init__(self, service: ArchiveQueryService, exporter: ExportService, parent=None):
        super().__init__(parent)
        self.service = service
        self.exporter = exporter
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        bar = QHBoxLayout()
        bar.setDirection(QHBoxLayout.Direction.RightToLeft)
        bar.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText("جستجو بر اساس شناسه یا منبع…")
        self.search.setMinimumWidth(220)
        self.source = FilterComboBox()
        self.source.addItem("همه منابع", None)
        self.status = FilterComboBox()
        self.status.addItem("همه وضعیت‌ها", None)
        self.status.addItem("عادی", "normal")
        self.status.addItem("نیازمند بررسی", "review")
        self.status.addItem("هشدار", "alert")
        self.compliance = FilterComboBox()
        self.compliance.addItem("همه انطباق‌ها", None)
        self.compliance.addItem("منطبق", "compliant")
        self.compliance.addItem("عدم انطباق", "non_compliant")
        self.use_dates = QCheckBox("بازه تاریخ")
        self.date_from = QDateEdit(QDate.currentDate().addYears(-1))
        self.date_to = QDateEdit(QDate.currentDate())
        for d in (self.date_from, self.date_to):
            d.setCalendarPopup(True)
            d.setDisplayFormat("yyyy-MM-dd")
            d.setVisible(False)
        clear = QPushButton("پاک کردن فیلترها")
        clear.setProperty("variant", "ghost")
        clear.clicked.connect(self.reset_filters)
        export = QPushButton("خروجی Excel")
        export.clicked.connect(self._export)
        bar.addWidget(self.search, 1)
        bar.addWidget(self.source)
        bar.addWidget(self.status)
        bar.addWidget(self.compliance)
        bar.addWidget(self.use_dates)
        bar.addWidget(self.date_from)
        bar.addWidget(self.date_to)
        bar.addWidget(export)
        bar.addWidget(clear)
        root.addLayout(bar)
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        card = Card()
        cb = QVBoxLayout(card)
        cb.setContentsMargins(16, 14, 16, 14)
        head = QHBoxLayout()
        self.count = QLabel("")
        self.count.setObjectName("Muted")
        head.addWidget(self.count)
        head.addStretch(1)
        title = QLabel("آرشیو نمونه‌های کیفیت آب")
        title.setObjectName("SectionTitle")
        head.addWidget(title)
        cb.addLayout(head)
        self.model = ArchiveSamplesTableModel(self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setItemDelegateForColumn(8, StatusPillDelegate(self.table))
        self.table.setItemDelegateForColumn(9, StatusPillDelegate(self.table))
        self.table.doubleClicked.connect(self._double_click)
        cb.addWidget(self.table, 1)
        self.stack.addWidget(card)
        empty = StatePanel(
            "نتیجه‌ای پیدا نشد",
            "نمونه‌ای با فیلترهای فعلی وجود ندارد.",
            icon_name="fa5s.search",
            action_text="پاک کردن فیلترها",
        )
        empty.action_clicked.connect(self.reset_filters)
        self.stack.addWidget(empty)
        self.error = StatePanel(
            "دریافت آرشیو انجام نشد",
            "در خواندن داده‌ها مشکلی رخ داده است.",
            icon_name="fa5s.exclamation-triangle",
            action_text="تلاش مجدد",
        )
        self.error.action_clicked.connect(self.refresh)
        self.stack.addWidget(self.error)
        self.search.returnPressed.connect(self.refresh)
        self.source.currentIndexChanged.connect(self.refresh)
        self.status.currentIndexChanged.connect(self.refresh)
        self.compliance.currentIndexChanged.connect(self.refresh)
        self.use_dates.toggled.connect(self._toggle_dates)
        self.date_from.dateChanged.connect(self.refresh)
        self.date_to.dateChanged.connect(self.refresh)

    def _toggle_dates(self, on):
        self.date_from.setVisible(on)
        self.date_to.setVisible(on)
        self.refresh()

    def _filters(self, limit=1000):
        return ArchiveFilters(
            search=self.search.text().strip() or None,
            source_id=self.source.currentData(),
            status=self.status.currentData(),
            compliance=self.compliance.currentData(),
            date_from=self.date_from.date().toPyDate() if self.use_dates.isChecked() else None,
            date_to=self.date_to.date().toPyDate() if self.use_dates.isChecked() else None,
            limit=limit,
        )

    def refresh(self):
        try:
            current = self.source.currentData()
            sources = self.service.list_sources()
            self.source.blockSignals(True)
            self.source.clear()
            self.source.addItem("همه منابع", None)
            for sid, label in sources:
                self.source.addItem(label if label != sid else sid, sid)
            idx = self.source.findData(current)
            self.source.setCurrentIndex(max(0, idx))
            self.source.blockSignals(False)
            data = self.service.list_samples(self._filters())
            self.model.set_rows(data.rows)
            self.count.setText(f"{data.total_count} نمونه")
            self.stack.setCurrentIndex(0 if data.total_count else 1)
        except Exception as exc:
            self.stack.setCurrentWidget(self.error)
            self.toast_requested.emit(f"خطا در آرشیو: {exc}", "error")

    def reset_filters(self):
        self.search.clear()
        self.source.setCurrentIndex(0)
        self.status.setCurrentIndex(0)
        self.compliance.setCurrentIndex(0)
        self.use_dates.setChecked(False)
        self.refresh()

    def _double_click(self, index):
        sid = self.model.sample_id_at(index.row())
        if sid:
            self.sample_detail_requested.emit(sid)

    def _export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "ذخیره خروجی Excel", "water-quality-export.xlsx", "Excel (*.xlsx)"
        )
        if not path:
            return
        try:
            target = self.exporter.export_xlsx(path, self._filters(limit=100000))
            self.toast_requested.emit(f"خروجی Excel ذخیره شد: {target.name}", "success")
        except Exception as exc:
            self.toast_requested.emit(f"خروجی Excel ساخته نشد: {exc}", "error")
