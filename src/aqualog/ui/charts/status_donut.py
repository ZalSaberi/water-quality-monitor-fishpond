from __future__ import annotations

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget

from aqualog.ui.theme.tokens import Colors


class StatusDonutChart(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(180, 180)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.values = (0, 0, 0)
        self.center_label = "کل تحلیل‌ها"

    def set_counts(self, normal: int, review: int, alert: int) -> None:
        self.values = (max(0, normal), max(0, review), max(0, alert))
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        side = min(self.width(), self.height())
        size = side * 0.67
        rect = QRectF((self.width() - size) / 2, (self.height() - size) / 2, size, size)
        width = max(14.0, size * 0.1)
        p.setPen(
            QPen(QColor(Colors.SURFACE_3), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        )
        p.drawArc(rect, 0, 360 * 16)
        total = sum(self.values)
        start = 90 * 16
        gap = int(2.2 * 16)
        if total:
            for value, color in zip(self.values, (Colors.SUCCESS, Colors.CAUTION, Colors.DANGER)):
                if value <= 0:
                    continue
                span = int(value / total * 360 * 16)
                p.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
                p.drawArc(rect, start, -max(0, span - gap))
                start -= span
        center = rect.center()
        p.setPen(QColor(Colors.TEXT_PRIMARY))
        f = QFont(self.font())
        f.setPointSize(19)
        f.setBold(True)
        p.setFont(f)
        p.drawText(
            QRectF(center.x() - 70, center.y() - 27, 140, 34),
            Qt.AlignmentFlag.AlignCenter,
            str(total),
        )
        p.setPen(QColor(Colors.TEXT_MUTED))
        f.setPointSize(9)
        f.setBold(False)
        p.setFont(f)
        p.drawText(
            QRectF(center.x() - 75, center.y() + 7, 150, 24),
            Qt.AlignmentFlag.AlignCenter,
            self.center_label,
        )
