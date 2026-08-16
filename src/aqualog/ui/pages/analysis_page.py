from __future__ import annotations

from datetime import datetime
from pathlib import Path
from uuid import uuid4

from PyQt6.QtCore import QDateTime, Qt, QThreadPool, pyqtSignal
from PyQt6.QtGui import QDoubleValidator
from PyQt6.QtWidgets import (
    QComboBox,
    QDateTimeEdit,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressDialog,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from aqualog.data.importers import TabularWaterSampleImporter
from aqualog.domain.errors import WaterSampleValidationError
from aqualog.domain.models import AnalysisResult, ParameterAssessment, WaterSample
from aqualog.services.analysis_service import AnalysisService
from aqualog.services.import_service import ImportService
from aqualog.ui.dialogs import ImportPreviewDialog, ImportResultDialog
from aqualog.ui.widgets import Card, StatePanel, StatusPill
from aqualog.ui.workers import FunctionWorker


FISH_FARM_GUIDE = {
    "form_title": "ثبت و تحلیل نمونه استخر پرورش ماهی",
    "intro": "چهار پارامتر اصلی RFP را ثبت کنید یا فایل CSV/Excel استاندارد را وارد نمایید.",
    "help_title": "راهنمای ورود مقادیر برای استخر پرورش ماهی",
    "help_summary": (
        "این راهنما فعلاً بر اساس پروفایل ماهیان گرم آبی در استاندارد INSO 8726 تنظیم شده است. "
        "در توسعه های بعدی می توان برای هر محیط، بازه های اختصاصی خودش را جایگزین کرد."
    ),
    "profiles": [("ماهی گرم آبی — INSO 8726", "WarmWater_RFP")],
    "rows": [
        (
            "دمای آب",
            "20 تا 28 °C",
            "16 تا 30 °C",
            "کمتر از 16 یا بیشتر از 30: هشدار",
        ),
        (
            "اکسیژن محلول",
            "5 تا 9 mg/L",
            "2 تا 9 mg/L",
            "کمتر از 2: هشدار | بیشتر از 9: نیازمند بررسی",
        ),
        (
            "pH",
            "6.5 تا 8.5",
            "6.5 تا 9.5",
            "کمتر از 6.5 یا بیشتر از 9.5: هشدار",
        ),
        (
            "EC",
            "کمتر از 3000 µS/cm",
            "کمتر از 8000 µS/cm",
            "8000 و بالاتر: هشدار",
        ),
    ],
    "notes": [
        "ورود داده خارج از بازه مناسب مجاز است؛ سیستم آن را به عنوان هشدار تحلیلی ثبت می کند.",
        "برای نمونه های ماهی، اگر DO بالاتر از 9 باشد معمولاً وضعیت Review می گیرد، هرچند از جدول استاندارد خارج است.",
        "بهتر است شناسه منبع/استخر را ثابت نگه دارید تا تحلیل های روندی و آرشیو قابل اتکا بمانند.",
    ],
}

DEFAULT_GUIDE = {
    "form_title": "ثبت و تحلیل نمونه کیفیت آب",
    "intro": "مقادیر را وارد کنید تا نمونه بر اساس پروفایل فعال تحلیل شود.",
    "help_title": "راهنمای ورود مقادیر",
    "help_summary": "برای این محیط هنوز راهنمای اختصاصی تعریف نشده است.",
    "profiles": [("پروفایل پیش فرض", "WarmWater_RFP")],
    "rows": [],
    "notes": ["در نسخه فعلی فقط استخر پرورش ماهی به صورت کامل پیاده سازی شده است."],
}

ENVIRONMENT_GUIDES = {
    "fish_farm": FISH_FARM_GUIDE,
}


class ParameterResultCard(Card):
    def __init__(self, name: str, parent=None):
        super().__init__(soft=True, parent=parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumHeight(180)

        body = QVBoxLayout(self)
        body.setContentsMargins(14, 12, 14, 12)
        body.setSpacing(8)

        self.name = QLabel(name)
        self.name.setObjectName("Muted")
        self.name.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.value = QLabel("—")
        self.value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.value.setStyleSheet("font-size: 18px; font-weight: 700;")

        self.pill = StatusPill()
        self.desc = QLabel("")
        self.desc.setObjectName("Muted")
        self.desc.setWordWrap(True)
        self.desc.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignAbsolute
            | Qt.AlignmentFlag.AlignTop
        )

        self.ranges = QLabel("")
        self.ranges.setObjectName("Dim")
        self.ranges.setWordWrap(True)
        self.ranges.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute
        )

        body.addWidget(self.name)
        body.addWidget(self.value)
        body.addWidget(self.pill, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        body.addWidget(self.desc)
        body.addWidget(self.ranges)
        body.addStretch(1)

    @staticmethod
    def _range_text(item: ParameterAssessment) -> str:
        def fmt(a, b, a_inc=True, b_inc=True):
            if a is None and b is None:
                return "—"
            if a is None:
                return f"<{'=' if b_inc else ''}{b:g}"
            if b is None:
                return f">{'=' if a_inc else ''}{a:g}"
            return f"{a:g} تا {b:g}"

        preferred = fmt(
            item.preferred_min,
            item.preferred_max,
            item.preferred_min_inclusive,
            item.preferred_max_inclusive,
        )
        suitable = fmt(
            item.suitable_min,
            item.suitable_max,
            item.suitable_min_inclusive,
            item.suitable_max_inclusive,
        )
        unit_suffix = f" {item.unit}" if item.unit != "-" else ""
        return f"ترجیحی: {preferred}{unit_suffix}\nمناسب: {suitable}{unit_suffix}".strip()

    def set_result(self, item: ParameterAssessment):
        unit_suffix = f" {item.unit}" if item.unit != "-" else ""
        self.value.setText(f"{item.value:,.2f}{unit_suffix}")
        self.pill.set_status(item.status.value)
        self.desc.setText(item.note_fa)
        self.ranges.setText(self._range_text(item))


class EnvironmentHelpCard(Card):
    def __init__(self, parent=None):
        super().__init__(soft=True, parent=parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        self.title = QLabel("راهنمای ورود مقادیر")
        self.title.setObjectName("SectionTitle")
        self.title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.summary = QLabel("")
        self.summary.setObjectName("Muted")
        self.summary.setWordWrap(True)
        self.summary.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.table = QLabel("")
        self.table.setObjectName("HelpRichText")
        self.table.setWordWrap(True)
        self.table.setTextFormat(Qt.TextFormat.RichText)
        self.table.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.notes = QLabel("")
        self.notes.setObjectName("Muted")
        self.notes.setWordWrap(True)
        self.notes.setTextFormat(Qt.TextFormat.RichText)
        self.notes.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignAbsolute
            | Qt.AlignmentFlag.AlignTop
        )

        layout.addWidget(self.title)
        layout.addWidget(self.summary)
        layout.addWidget(self.table)
        layout.addWidget(self.notes)
        layout.addStretch(1)

    def set_help(self, guide: dict) -> None:
        self.title.setText(guide.get("help_title", "راهنمای ورود مقادیر"))
        self.summary.setText(guide.get("help_summary", ""))

        rows = guide.get("rows", [])
        if rows:
            table_rows = [
                "<table width='100%' cellspacing='0' cellpadding='6' "
                "style='border-collapse:collapse; color:#F1F6FA;'>",
                "<tr>"
                "<th align='right' style='border-bottom:1px solid #24415C; color:#B8C7D5;'>برداشت عملیاتی</th>"
                "<th align='right' style='border-bottom:1px solid #24415C; color:#B8C7D5;'>بازه مناسب</th>"
                "<th align='right' style='border-bottom:1px solid #24415C; color:#B8C7D5;'>بازه ترجیحی</th>"
                "<th align='center' style='border-bottom:1px solid #24415C; color:#B8C7D5; text-align:center;'>پارامتر</th>"
                "</tr>",
            ]
            for param, preferred, suitable, note in rows:
                table_rows.append(
                    "<tr>"
                    f"<td style='border-bottom:1px solid #193149; color:#B8C7D5;'>{note}</td>"
                    f"<td style='border-bottom:1px solid #193149; color:#FFF0BF;'>{suitable}</td>"
                    f"<td style='border-bottom:1px solid #193149; color:#D6FFF0;'>{preferred}</td>"
                    f"<td align='center' style='border-bottom:1px solid #193149; text-align:center;'><b>{param}</b></td>"
                    "</tr>"
                )
            table_rows.append("</table>")
            self.table.setText("".join(table_rows))
        else:
            self.table.setText("<i>هنوز بازه راهنمایی برای این محیط تعریف نشده است.</i>")

        notes = guide.get("notes", [])
        if notes:
            notes_html = "<br/>".join(f"• {item}" for item in notes)
            self.notes.setText(f"<b>نکات:</b><br/>{notes_html}")
        else:
            self.notes.setText("")


class AnalysisPage(QWidget):
    data_changed = pyqtSignal()
    toast_requested = pyqtSignal(str, str)

    def __init__(
        self,
        analysis_service: AnalysisService,
        import_service: ImportService,
        parent=None,
    ):
        super().__init__(parent)
        self.analysis_service = analysis_service
        self.import_service = import_service
        self.importer = TabularWaterSampleImporter()
        self.pool = QThreadPool.globalInstance()
        self._workers = set()
        self.errors: dict[str, QLabel] = {}
        self._build()
        self._wire()
        self._apply_environment_context()

    def _wire(self) -> None:
        self.environment.currentIndexChanged.connect(self._apply_environment_context)

    def _make_field(self, title_text: str, widget, key: str | None = None):
        wrap = QWidget()
        layout = QVBoxLayout(wrap)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        title = QLabel(title_text)
        title.setObjectName("FieldLabel")
        title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        layout.addWidget(title)
        layout.addWidget(widget)

        if key:
            err = QLabel("")
            err.setObjectName("ErrorText")
            err.setWordWrap(True)
            err.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
            err.hide()
            layout.addWidget(err)
            self.errors[key] = err
        return wrap

    def _build(self):
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(16)
        root.setDirection(QHBoxLayout.Direction.LeftToRight)

        self.result_card = Card()
        result_body = QVBoxLayout(self.result_card)
        result_body.setContentsMargins(18, 16, 18, 16)
        result_body.setSpacing(12)

        result_title = QLabel("نتیجه تحلیل کیفیت آب")
        result_title.setObjectName("SectionTitle")
        result_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        result_body.addWidget(result_title)

        self.result_stack = QStackedWidget()
        self.result_stack.addWidget(
            StatePanel(
                "هنوز تحلیلی انجام نشده است",
                "دما، pH، اکسیژن محلول و EC را وارد کنید.",
                icon_name="fa5s.flask",
            )
        )

        result_page = QWidget()
        result_layout = QVBoxLayout(result_page)
        result_layout.setContentsMargins(0, 0, 0, 0)
        result_layout.setSpacing(12)

        hero = Card(soft=True)
        hero_body = QHBoxLayout(hero)
        hero_body.setContentsMargins(14, 12, 14, 12)
        hero_body.setSpacing(10)

        self.overall_pill = StatusPill()
        hero_text = QVBoxLayout()
        hero_text.setSpacing(4)

        hero_title = QLabel("وضعیت عملیاتی")
        hero_title.setObjectName("SectionTitle")
        hero_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.overall_note = QLabel("")
        self.overall_note.setObjectName("Muted")
        self.overall_note.setWordWrap(True)
        self.overall_note.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        hero_text.addWidget(hero_title)
        hero_text.addWidget(self.overall_note)
        hero_body.addWidget(self.overall_pill, 0, Qt.AlignmentFlag.AlignTop)
        hero_body.addLayout(hero_text, 1)
        result_layout.addWidget(hero)

        compliance = Card(soft=True)
        compliance_body = QHBoxLayout(compliance)
        compliance_body.setContentsMargins(14, 12, 14, 12)
        compliance_body.setSpacing(10)

        self.compliance_pill = StatusPill()
        compliance_title = QLabel("انطباق با استاندارد INSO 8726")
        compliance_title.setObjectName("SectionTitle")
        compliance_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        compliance_body.addWidget(self.compliance_pill, 0, Qt.AlignmentFlag.AlignTop)
        compliance_body.addWidget(compliance_title, 1)
        result_layout.addWidget(compliance)

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        self.cards = {name: ParameterResultCard(name) for name in ("pH", "دما", "EC", "اکسیژن محلول")}
        grid.addWidget(self.cards["pH"], 0, 0)
        grid.addWidget(self.cards["دما"], 0, 1)
        grid.addWidget(self.cards["EC"], 1, 0)
        grid.addWidget(self.cards["اکسیژن محلول"], 1, 1)
        result_layout.addLayout(grid)

        alert_card = Card(soft=True)
        alert_body = QVBoxLayout(alert_card)
        alert_body.setContentsMargins(14, 12, 14, 12)
        alert_body.setSpacing(6)

        alert_title = QLabel("هشدار و توضیح")
        alert_title.setObjectName("SectionTitle")
        self.alert_text = QLabel("")
        self.alert_text.setObjectName("Muted")
        self.alert_text.setWordWrap(True)
        self.alert_text.setAlignment(
            Qt.AlignmentFlag.AlignRight
            | Qt.AlignmentFlag.AlignAbsolute
            | Qt.AlignmentFlag.AlignTop
        )

        alert_body.addWidget(alert_title)
        alert_body.addWidget(self.alert_text)
        result_layout.addWidget(alert_card)
        result_layout.addStretch(1)

        self.result_stack.addWidget(result_page)
        result_body.addWidget(self.result_stack, 1)
        root.addWidget(self.result_card, 1)

        form = Card()
        form_body = QVBoxLayout(form)
        form_body.setContentsMargins(18, 16, 18, 16)
        form_body.setSpacing(12)

        self.form_title = QLabel("ثبت و تحلیل نمونه کیفیت آب")
        self.form_title.setObjectName("SectionTitle")
        self.form_title.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        self.form_intro = QLabel("")
        self.form_intro.setObjectName("Muted")
        self.form_intro.setWordWrap(True)
        self.form_intro.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)

        form_body.addWidget(self.form_title)
        form_body.addWidget(self.form_intro)

        self.sample_id = QLineEdit()
        self.sample_id.setPlaceholderText("خالی بگذارید تا خودکار ساخته شود")

        self.source_id = QLineEdit()
        self.source_id.setPlaceholderText("مثلاً Pond-01")

        self.sampled_at = QDateTimeEdit(QDateTime.currentDateTime())
        self.sampled_at.setCalendarPopup(True)
        self.sampled_at.setDisplayFormat("HH:mm dd-MM-yyyy")

        self.environment = QComboBox()
        self.environment.addItem("استخر پرورش ماهی", "fish_farm")

        self.profile = QComboBox()

        self.temperature = QLineEdit()
        self.ph = QLineEdit()
        self.do = QLineEdit()
        self.ec = QLineEdit()
        for widget in (self.temperature, self.ph, self.do, self.ec):
            widget.setValidator(QDoubleValidator(-1000000.0, 1000000.0, 4, widget))
            widget.setLayoutDirection(Qt.LayoutDirection.LeftToRight)

        self.ec_unit = QComboBox()
        self.ec_unit.addItems(["µS/cm", "dS/m"])

        fields = QGridLayout()
        fields.setOriginCorner(Qt.Corner.TopRightCorner)
        fields.setHorizontalSpacing(14)
        fields.setVerticalSpacing(8)
        fields.setColumnStretch(0, 1)
        fields.setColumnStretch(1, 1)

        fields.addWidget(self._make_field("شناسه نمونه", self.sample_id, "sample_id"), 0, 0)
        fields.addWidget(self._make_field("منبع/استخر", self.source_id), 0, 1)
        fields.addWidget(self._make_field("تاریخ و زمان ثبت", self.sampled_at), 1, 0)
        fields.addWidget(self._make_field("نوع محیط", self.environment), 1, 1)
        fields.addWidget(self._make_field("پروفایل استاندارد", self.profile, "profile_code"), 2, 0)
        fields.addWidget(self._make_field("دمای آب (°C)", self.temperature, "temperature_c"), 2, 1)
        fields.addWidget(self._make_field("pH", self.ph, "ph"), 3, 0)
        fields.addWidget(self._make_field("اکسیژن محلول (mg/L)", self.do, "dissolved_oxygen_mg_l"), 3, 1)
        fields.addWidget(self._make_field("EC", self.ec, "ec"), 4, 0)
        fields.addWidget(self._make_field("واحد EC", self.ec_unit, "ec_unit"), 4, 1)

        form_body.addLayout(fields)

        self.help_card = EnvironmentHelpCard()
        form_body.addWidget(self.help_card, 1)

        actions = QHBoxLayout()
        import_button = QPushButton("ورود از فایل")
        import_button.clicked.connect(self._select_import)

        clear_button = QPushButton("پاک کردن فرم")
        clear_button.setProperty("variant", "ghost")
        clear_button.clicked.connect(self.clear_form)

        analyze_button = QPushButton("تحلیل و ذخیره")
        analyze_button.setProperty("variant", "primary")
        analyze_button.setDefault(True)
        analyze_button.clicked.connect(self._analyze)

        actions.addWidget(import_button)
        actions.addWidget(clear_button)
        actions.addStretch(1)
        actions.addWidget(analyze_button)
        form_body.addLayout(actions)

        root.addWidget(form, 1)

    def _apply_environment_context(self) -> None:
        env_code = self.environment.currentData()
        guide = ENVIRONMENT_GUIDES.get(env_code, DEFAULT_GUIDE)

        self.form_title.setText(guide.get("form_title", DEFAULT_GUIDE["form_title"]))
        self.form_intro.setText(guide.get("intro", DEFAULT_GUIDE["intro"]))
        self.help_card.set_help(guide)

        profile_options = guide.get("profiles", DEFAULT_GUIDE["profiles"])
        current = self.profile.currentData()
        self.profile.blockSignals(True)
        self.profile.clear()
        for label, code in profile_options:
            self.profile.addItem(label, code)
        if current is not None:
            idx = self.profile.findData(current)
            if idx >= 0:
                self.profile.setCurrentIndex(idx)
        self.profile.blockSignals(False)

    def _sample(self) -> WaterSample:
        sample_id = self.sample_id.text().strip() or (
            f"WQ-{datetime.now().strftime('%Y%m%d')}-{uuid4().hex[:6].upper()}"
        )
        return WaterSample(
            sample_id=sample_id,
            source_id=self.source_id.text().strip() or None,
            sampled_at=self.sampled_at.dateTime().toPyDateTime(),
            environment_type=self.environment.currentData(),
            profile_code=self.profile.currentData(),
            temperature_c=self.temperature.text(),
            ph=self.ph.text(),
            dissolved_oxygen_mg_l=self.do.text(),
            ec=self.ec.text(),
            ec_unit=self.ec_unit.currentText(),
        )

    def _clear_errors(self) -> None:
        for err in self.errors.values():
            err.clear()
            err.hide()

    def _analyze(self) -> None:
        self._clear_errors()
        try:
            result = self.analysis_service.analyze(self._sample(), persist=True)
        except WaterSampleValidationError as exc:
            for issue in exc.issues:
                if issue.field in self.errors:
                    self.errors[issue.field].setText(issue.message_fa)
                    self.errors[issue.field].show()
            self.toast_requested.emit("لطفاً خطاهای فرم را اصلاح کنید.", "warning")
            return
        except Exception as exc:
            self.toast_requested.emit(f"ذخیره نمونه انجام نشد: {exc}", "error")
            return

        self.sample_id.setText(result.sample.sample_id)
        self._show_result(result)
        self.data_changed.emit()
        self.toast_requested.emit("نمونه با موفقیت تحلیل و ذخیره شد.", "success")

    def _show_result(self, result: AnalysisResult) -> None:
        self.result_stack.setCurrentIndex(1)
        self.overall_pill.set_status(result.operational_status.value)

        notes = {
            "normal": "همه پارامترهای اصلی در محدوده ترجیحی قرار دارند.",
            "review": "حداقل یک پارامتر نیازمند بررسی است.",
            "alert": "حداقل یک پارامتر از دامنه عملیاتی مناسب خارج شده است.",
        }
        self.overall_note.setText(notes.get(result.operational_status.value, ""))
        self.compliance_pill.set_status(result.compliance.value)

        self.cards["دما"].set_result(result.temperature)
        self.cards["pH"].set_result(result.ph)
        self.cards["اکسیژن محلول"].set_result(result.dissolved_oxygen)
        self.cards["EC"].set_result(result.ec)

        messages: list[str] = []
        if result.alert_text:
            messages.append(result.alert_text)
        messages.extend(result.warnings)
        self.alert_text.setText(
            "\n".join(f"• {message}" for message in messages)
            if messages
            else "هشدار فعالی برای این نمونه ثبت نشده است."
        )

    def clear_form(self) -> None:
        for widget in (
            self.sample_id,
            self.source_id,
            self.temperature,
            self.ph,
            self.do,
            self.ec,
        ):
            widget.clear()
        self.ec_unit.setCurrentIndex(0)
        self.sampled_at.setDateTime(QDateTime.currentDateTime())
        self._clear_errors()
        self.result_stack.setCurrentIndex(0)

    def _select_import(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "انتخاب فایل داده",
            "",
            "Data files (*.csv *.xlsx *.xlsm)",
        )
        if not path:
            return
        self.toast_requested.emit("در حال خواندن فایل…", "info")
        worker = FunctionWorker(self.importer.load, path)
        worker.signals.result.connect(lambda batch, p=path: self._show_preview(p, batch))
        worker.signals.error.connect(
            lambda error: self.toast_requested.emit(f"فایل قابل پردازش نیست: {error}", "error")
        )
        self._start_worker(worker)

    def _show_preview(self, path, batch) -> None:
        dialog = ImportPreviewDialog(batch, Path(path).name, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        self.progress = QProgressDialog(
            "در حال تحلیل و ذخیره داده ها…",
            "",
            0,
            max(1, batch.valid_rows),
            self,
        )
        self.progress.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress.setCancelButton(None)
        self.progress.setMinimumDuration(0)
        self.progress.setValue(0)

        worker = FunctionWorker(self.import_service.import_and_analyze, path, progress=True)
        worker.signals.progress.connect(lambda current, total: self.progress.setValue(current))
        worker.signals.result.connect(self._import_done)
        worker.signals.error.connect(
            lambda error: (
                self.progress.close(),
                self.toast_requested.emit(f"ورود داده انجام نشد: {error}", "error"),
            )
        )
        self._start_worker(worker)

    def _start_worker(self, worker) -> None:
        self._workers.add(worker)
        worker.signals.finished.connect(lambda w=worker: self._workers.discard(w))
        self.pool.start(worker)

    def _import_done(self, report) -> None:
        self.progress.close()
        ImportResultDialog(report, self).exec()
        self.data_changed.emit()
        self.toast_requested.emit(
            f"{report.successful_rows} نمونه با موفقیت وارد شد.",
            "success" if report.failed_rows == 0 else "warning",
        )
