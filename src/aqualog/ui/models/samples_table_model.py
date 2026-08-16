from __future__ import annotations

from PyQt6.QtCore import QAbstractTableModel, QModelIndex, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem

from aqualog.services.archive_query_service import ArchiveSampleRow
from aqualog.services.dashboard_query_service import RecentSampleRow
from aqualog.ui.theme.tokens import STATUS_COLORS, STATUS_LABELS, Colors

STATUS_ROLE = int(Qt.ItemDataRole.UserRole) + 1


class RecentSamplesTableModel(QAbstractTableModel):
    headers = ("شناسه", "منبع", "زمان", "دما", "pH", "DO", "EC", "وضعیت")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: tuple[RecentSampleRow, ...] = ()

    def set_rows(self, rows):
        self.beginResetModel()
        self.rows = tuple(rows)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        return (
            self.headers[section]
            if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole
            else None
        )

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        r = self.rows[index.row()]
        c = index.column()
        if role == STATUS_ROLE and c == 7:
            return r.operational_status
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return int(Qt.AlignmentFlag.AlignCenter)
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        vals = (
            r.sample_id,
            r.source_label,
            (r.date or "—")[:19],
            f"{r.temperature_c:.1f} °C",
            f"{r.ph:.2f}",
            f"{r.dissolved_oxygen_mg_l:.2f}",
            f"{r.ec_us_cm:,.0f}",
            STATUS_LABELS.get(r.operational_status, r.operational_status),
        )
        return vals[c]

    def sample_id_at(self, row: int) -> str | None:
        return self.rows[row].sample_id if 0 <= row < len(self.rows) else None


class ArchiveSamplesTableModel(QAbstractTableModel):
    headers = ("شناسه", "منبع", "محیط", "تاریخ/زمان", "دما", "pH", "DO", "EC", "انطباق", "وضعیت")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rows: tuple[ArchiveSampleRow, ...] = ()

    def set_rows(self, rows):
        self.beginResetModel()
        self.rows = tuple(rows)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return len(self.headers)

    def headerData(self, section, orientation, role=Qt.ItemDataRole.DisplayRole):
        return (
            self.headers[section]
            if orientation == Qt.Orientation.Horizontal and role == Qt.ItemDataRole.DisplayRole
            else None
        )

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        r = self.rows[index.row()]
        c = index.column()
        if role == STATUS_ROLE and c == 9:
            return r.operational_status
        if role == STATUS_ROLE and c == 8:
            return r.inso_compliance
        if role == Qt.ItemDataRole.TextAlignmentRole:
            return int(Qt.AlignmentFlag.AlignCenter)
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        env = {
            "fish_farm": "استخر پرورش ماهی",
            "river": "رودخانه",
            "groundwater": "آب زیرزمینی",
            "greenhouse": "گلخانه",
        }.get(r.environment_type, r.environment_type)
        vals = (
            r.sample_id,
            r.source_label,
            env,
            (r.date or "—")[:19],
            f"{r.temperature_c:.1f}",
            f"{r.ph:.2f}",
            f"{r.dissolved_oxygen_mg_l:.2f}",
            f"{r.ec_us_cm:,.0f}",
            STATUS_LABELS.get(r.inso_compliance, r.inso_compliance),
            STATUS_LABELS.get(r.operational_status, r.operational_status),
        )
        return vals[c]

    def sample_id_at(self, row: int) -> str | None:
        return self.rows[row].sample_id if 0 <= row < len(self.rows) else None


class StatusPillDelegate(QStyledItemDelegate):
    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index):
        status = index.data(STATUS_ROLE)
        if not status:
            return super().paint(painter, option, index)
        color = QColor(STATUS_COLORS.get(status, Colors.REVIEW))
        text = STATUS_LABELS.get(status, status)
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = option.rect.adjusted(10, 7, -10, -7)
        max_w = min(rect.width(), 118)
        x = rect.center().x() - max_w / 2
        pill = QRectF(x, rect.y(), max_w, rect.height())
        bg = QColor(color)
        bg.setAlpha(25)
        border = QColor(color)
        border.setAlpha(90)
        painter.setBrush(bg)
        painter.setPen(border)
        painter.drawRoundedRect(pill, 8, 8)
        painter.setPen(color)
        f = QFont(option.font)
        f.setPointSize(9)
        f.setBold(True)
        painter.setFont(f)
        painter.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(max(42, size.height()))
        return size
