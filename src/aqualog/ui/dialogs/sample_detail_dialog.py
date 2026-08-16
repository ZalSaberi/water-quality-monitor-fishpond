from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QDialogButtonBox, QGridLayout, QHBoxLayout, QLabel, QVBoxLayout

from aqualog.domain.models import AnalysisResult
from aqualog.ui.widgets.card import Card
from aqualog.ui.widgets.status_pill import StatusPill


class SampleDetailDialog(QDialog):
    def __init__(self, result: AnalysisResult, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"جزئیات نمونه {result.sample.sample_id}")
        self.setMinimumSize(700, 620)
        self.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        root = QVBoxLayout(self)
        root.setContentsMargins(22, 22, 22, 22)
        root.setSpacing(12)
        top = QHBoxLayout()
        top.addWidget(StatusPill(result.operational_status.value))
        top.addWidget(StatusPill(result.compliance.value))
        top.addStretch(1)
        title = QLabel(f"نمونه {result.sample.sample_id}")
        title.setObjectName("PageTitle")
        top.addWidget(title)
        root.addLayout(top)
        meta = Card(soft=True)
        grid = QGridLayout(meta)
        grid.setContentsMargins(16, 14, 16, 14)
        fields = [
            ("منبع", result.sample.source_id or "—"),
            ("زمان ثبت", result.sample.sampled_at or "—"),
            ("محیط", result.sample.environment_type.value),
            ("پروفایل", result.standard_profile.value),
            ("نسخه موتور", result.engine_version),
            ("استاندارد", result.ec.standard),
        ]
        for i, (k, v) in enumerate(fields):
            key = QLabel(k)
            key.setObjectName("Muted")
            val = QLabel(str(v))
            val.setWordWrap(True)
            val.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            grid.addWidget(key, i, 0)
            grid.addWidget(val, i, 1)
        root.addWidget(meta)
        results = Card()
        rg = QGridLayout(results)
        rg.setContentsMargins(16, 14, 16, 14)
        rg.setSpacing(12)
        items = [
            ("دما", result.temperature),
            ("pH", result.ph),
            ("اکسیژن محلول", result.dissolved_oxygen),
            ("EC", result.ec),
        ]
        for i, (name, item) in enumerate(items):
            box = Card(soft=True)
            b = QVBoxLayout(box)
            b.setContentsMargins(12, 10, 12, 10)
            n = QLabel(name)
            n.setObjectName("Muted")
            val = QLabel(f"{item.value:,.2f} {item.unit if item.unit != '-' else ''}".strip())
            val.setStyleSheet("font-size:17px;font-weight:700;")
            desc = QLabel(item.note_fa)
            desc.setWordWrap(True)
            desc.setObjectName("Muted")
            b.addWidget(n)
            b.addWidget(val)
            b.addWidget(StatusPill(item.status.value))
            b.addWidget(desc)
            rg.addWidget(box, i // 2, i % 2)
        root.addWidget(results)
        alert = Card(soft=True)
        ab = QVBoxLayout(alert)
        t = QLabel("هشدار متنی")
        t.setObjectName("SectionTitle")
        ab.addWidget(t)
        text = QLabel(result.alert_text or "هشدار فعالی ثبت نشده است.")
        text.setWordWrap(True)
        text.setObjectName("Muted")
        ab.addWidget(text)
        root.addWidget(alert)
        root.addStretch(1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        root.addWidget(buttons)
