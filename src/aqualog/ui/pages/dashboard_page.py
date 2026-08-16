from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QStackedWidget,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from aqualog.services.dashboard_query_service import DashboardFilters, DashboardQueryService
from aqualog.ui.charts import StatusDonutChart, TrendChart
from aqualog.ui.models import RecentSamplesTableModel, StatusPillDelegate
from aqualog.ui.services_types import DashboardFilterState
from aqualog.ui.theme.tokens import Colors
from aqualog.ui.widgets import Card, DashboardFilterBar, MetricCard, StatePanel


class DashboardPage(QWidget):
    open_analysis_requested = pyqtSignal()
    open_archive_requested = pyqtSignal()
    sample_detail_requested = pyqtSignal(str)
    snapshot_updated = pyqtSignal(object)
    toast_requested = pyqtSignal(str, str)
    query_failed = pyqtSignal(str)

    def __init__(self, service: DashboardQueryService, parent=None):
        super().__init__(parent)
        self.service = service
        self._build()

    def _build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(12)
        self.filters = DashboardFilterBar()
        self.filters.filters_changed.connect(self.refresh)
        root.addWidget(self.filters)
        self.stack = QStackedWidget()
        root.addWidget(self.stack, 1)
        data = QWidget()
        body = QVBoxLayout(data)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(12)
        kpis = QHBoxLayout()
        kpis.setSpacing(10)
        self.k_alert = MetricCard(
            "هشدار", icon_name="fa5s.exclamation-triangle", accent=Colors.DANGER
        )
        self.k_review = MetricCard("نیازمند بررسی", icon_name="fa5s.search", accent=Colors.CAUTION)
        self.k_compliance = MetricCard(
            "درصد انطباق", subtitle="INSO 8726", icon_name="fa5s.check", accent=Colors.SUCCESS
        )
        self.k_total = MetricCard("کل نمونه‌ها", icon_name="fa5s.layer-group", accent=Colors.ACCENT)
        for card in (self.k_alert, self.k_review, self.k_compliance, self.k_total):
            kpis.addWidget(card, 1)
        body.addLayout(kpis)

        charts = QHBoxLayout()
        charts.setSpacing(10)
        status_card = Card()
        status_card.setMinimumHeight(310)
        sb = QVBoxLayout(status_card)
        sb.setContentsMargins(14, 12, 14, 12)
        title = QLabel("وضعیت عملیاتی")
        title.setObjectName("SectionTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        subtitle = QLabel("توزیع Normal / Review / Alert")
        subtitle.setObjectName("Muted")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        sb.addWidget(title)
        sb.addWidget(subtitle)
        self.donut = StatusDonutChart()
        sb.addWidget(self.donut, 1)
        self.legend_counts = {}
        legend = QVBoxLayout()
        for label, key, color in [
            ("عادی", "normal", Colors.SUCCESS),
            ("نیازمند بررسی", "review", Colors.CAUTION),
            ("هشدار", "alert", Colors.DANGER),
        ]:
            row = QHBoxLayout()
            count = QLabel("0")
            count.setStyleSheet("font-weight:700;")
            text = QLabel(label)
            text.setObjectName("Muted")
            dot = QLabel("●")
            dot.setStyleSheet(f"color:{color};font-size:12px;")
            row.addWidget(count)
            row.addStretch(1)
            row.addWidget(text)
            row.addWidget(dot)
            legend.addLayout(row)
            self.legend_counts[key] = count
        sb.addLayout(legend)
        charts.addWidget(status_card, 1)

        trend_card = Card()
        trend_card.setMinimumHeight(310)
        tb = QVBoxLayout(trend_card)
        tb.setContentsMargins(14, 12, 14, 12)
        head = QHBoxLayout()
        self.parameter = QComboBox()
        self.parameter.addItem("EC", "ec")
        self.parameter.addItem("DO", "do")
        self.parameter.addItem("pH", "ph")
        self.parameter.addItem("دما", "temperature")
        self.parameter.currentIndexChanged.connect(self.refresh)
        head.addWidget(self.parameter)
        head.addStretch(1)
        titles = QVBoxLayout()
        self.trend_title = QLabel("روند EC")
        self.trend_title.setObjectName("SectionTitle")
        self.trend_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.trend_subtitle = QLabel("تغییرات هدایت الکتریکی در طول زمان")
        self.trend_subtitle.setObjectName("Muted")
        self.trend_subtitle.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
        )
        titles.addWidget(self.trend_title)
        titles.addWidget(self.trend_subtitle)
        head.addLayout(titles)
        tb.addLayout(head)
        self.trend = TrendChart()
        tb.addWidget(self.trend, 1)
        charts.addWidget(trend_card, 2)
        body.addLayout(charts)

        recent = Card()
        rb = QVBoxLayout(recent)
        rb.setContentsMargins(14, 12, 14, 12)
        rh = QHBoxLayout()
        all_btn = QPushButton("مشاهده همه")
        all_btn.setProperty("variant", "ghost")
        all_btn.clicked.connect(self.open_archive_requested)
        rh.addWidget(all_btn)
        rh.addStretch(1)
        rt = QLabel("آخرین نمونه‌ها")
        rt.setObjectName("SectionTitle")
        rh.addWidget(rt)
        rb.addLayout(rh)
        self.model = RecentSamplesTableModel(self)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.setItemDelegateForColumn(7, StatusPillDelegate(self.table))
        self.table.doubleClicked.connect(self._open_row)
        self.table.setFixedHeight(210)
        rb.addWidget(self.table)
        body.addWidget(recent)
        self.stack.addWidget(data)
        self.empty = StatePanel(
            "هنوز نمونه‌ای ثبت نشده است",
            "برای شروع، اولین نمونه را تحلیل کنید یا Core 600 را وارد نمایید.",
            icon_name="fa5s.tint",
            action_text="تحلیل اولین نمونه",
        )
        self.empty.action_clicked.connect(self.open_analysis_requested)
        self.stack.addWidget(self.empty)
        self.no_results = StatePanel(
            "نتیجه‌ای پیدا نشد",
            "نمونه‌ای با فیلترهای فعلی وجود ندارد.",
            icon_name="fa5s.search",
            action_text="پاک کردن فیلترها",
        )
        self.no_results.action_clicked.connect(self.filters.reset)
        self.stack.addWidget(self.no_results)
        self.error = StatePanel(
            "دریافت اطلاعات انجام نشد",
            "در خواندن اطلاعات داشبورد مشکلی رخ داده است.",
            icon_name="fa5s.exclamation-triangle",
            action_text="تلاش مجدد",
        )
        self.error.action_clicked.connect(self.refresh)
        self.stack.addWidget(self.error)

    def _open_row(self, index):
        sid = self.model.sample_id_at(index.row())
        if sid:
            self.sample_detail_requested.emit(sid)

    def _filters_state(self) -> DashboardFilterState:
        return self.filters.state()

    def _make_filters(self) -> DashboardFilters:
        s = self._filters_state()
        return DashboardFilters(
            source_id=s.source_id,
            status=s.status,
            date_from=s.date_from,
            date_to=s.date_to,
            date_preset=s.date_preset,
            parameter=self.parameter.currentData() or "ec",
        )

    def refresh(self):
        try:
            self.filters.set_sources(self.service.list_sources())
            snapshot = self.service.get_snapshot(self._make_filters())
            self._apply(snapshot)
            self.snapshot_updated.emit(snapshot)
        except Exception as exc:
            self.stack.setCurrentWidget(self.error)
            self.toast_requested.emit(f"خطا در بروزرسانی داشبورد: {exc}", "error")
            self.query_failed.emit(str(exc))

    def _apply(self, s):
        if s.total_samples == 0:
            f = self._filters_state()
            has_filter = bool(f.source_id or f.status or f.date_preset or f.date_from or f.date_to)
            self.stack.setCurrentWidget(self.no_results if has_filter else self.empty)
            return
        self.stack.setCurrentIndex(0)
        self.k_total.set_value(s.total_samples)
        self.k_compliance.set_value(f"{s.compliance_rate:.0f}%")
        self.k_review.set_value(s.review_count)
        self.k_alert.set_value(s.alert_count)
        mapping = {
            "ec": ("روند EC", "تغییرات هدایت الکتریکی بر حسب µS/cm"),
            "do": ("روند اکسیژن محلول", "تغییرات DO بر حسب mg/L"),
            "ph": ("روند pH", "تغییرات اسیدیته آب"),
            "temperature": ("روند دمای آب", "تغییرات دما بر حسب درجه سلسیوس"),
        }
        param = self.parameter.currentData() or "ec"
        title, sub = mapping[param]
        self.trend_title.setText(title)
        self.trend_subtitle.setText(sub)
        self.trend.set_data(s.trend_points, param)
        self.donut.set_counts(
            s.status_distribution.normal, s.status_distribution.review, s.status_distribution.alert
        )
        self.legend_counts["normal"].setText(str(s.status_distribution.normal))
        self.legend_counts["review"].setText(str(s.status_distribution.review))
        self.legend_counts["alert"].setText(str(s.status_distribution.alert))
        self.model.set_rows(s.recent_samples[:5])
