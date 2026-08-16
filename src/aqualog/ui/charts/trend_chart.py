from __future__ import annotations

from datetime import datetime

import pyqtgraph as pg
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from aqualog.services.dashboard_query_service import TrendPoint
from aqualog.ui.theme.tokens import Colors


class TrendChart(QWidget):
    THRESHOLDS = {
        "temperature": ((16.0, "16"), (30.0, "30")),
        "ph": ((6.5, "6.5"), (9.5, "9.5")),
        "do": ((2.0, "2"), (9.0, "9")),
        "ec": ((3000.0, "3000"), (8000.0, "8000")),
    }
    UNITS = {"temperature": "°C", "ph": "pH", "do": "mg/L", "ec": "µS/cm"}
    LABELS = {"temperature": "دما", "ph": "pH", "do": "DO", "ec": "EC"}
    _EPOCH = datetime(1970, 1, 1)

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        axis = pg.DateAxisItem(orientation="bottom")
        self.plot = pg.PlotWidget(axisItems={"bottom": axis})
        self.plot.setBackground(None)
        self.plot.showGrid(x=False, y=True, alpha=0.18)
        self.plot.setMouseEnabled(x=True, y=False)
        self.plot.setMenuEnabled(False)
        for name in ("left", "bottom"):
            a = self.plot.getAxis(name)
            a.setPen(pg.mkPen(Colors.BORDER_DEFAULT))
            a.setTextPen(pg.mkPen(Colors.TEXT_MUTED))
            a.setTickFont(QFont("Shabnam", 8))
        self.points: list[TrendPoint] = []
        self._parsed: list[tuple[float, TrendPoint]] = []
        self.parameter = "ec"
        self.tooltip = QLabel(self)
        self.tooltip.setStyleSheet(
            f"background:{Colors.SURFACE_3};color:{Colors.TEXT_PRIMARY};border:1px solid {Colors.BORDER_DEFAULT};border-radius:7px;padding:6px 8px;"
        )
        self.tooltip.hide()
        root.addWidget(self.plot)
        self.proxy = pg.SignalProxy(
            self.plot.scene().sigMouseMoved, rateLimit=25, slot=self._mouse_moved
        )

    @classmethod
    def _date_to_epoch(cls, value: str) -> float | None:
        try:
            dt = datetime.fromisoformat(str(value).replace("Z", "+00:00").split("+")[0])
        except (TypeError, ValueError):
            try:
                dt = datetime.fromisoformat(str(value)[:10])
            except (TypeError, ValueError):
                return None
        return (dt - cls._EPOCH).total_seconds()

    def set_data(self, points: tuple[TrendPoint, ...], parameter: str) -> None:
        self.parameter = parameter if parameter in self.UNITS else "ec"
        self.points = list(points)
        self._parsed = []
        self.plot.clear()
        self.tooltip.hide()
        self.plot.setLabel("left", self.UNITS[self.parameter], color=Colors.TEXT_MUTED)
        for value, label in self.THRESHOLDS.get(self.parameter, ()):
            line = pg.InfiniteLine(
                pos=value,
                angle=0,
                pen=pg.mkPen(Colors.TEXT_DISABLED, width=1, style=Qt.PenStyle.DashLine),
                label=label,
                labelOpts={"color": Colors.TEXT_DISABLED, "position": 0.96, "fill": None},
            )
            self.plot.addItem(line)
        xs = []
        ys = []
        for point in points:
            epoch = self._date_to_epoch(point.date)
            if epoch is None:
                continue
            xs.append(epoch)
            ys.append(point.value)
            self._parsed.append((epoch, point))
        if not xs:
            return
        self.plot.plot(xs, ys, pen=pg.mkPen(Colors.ACCENT, width=2.1))
        if len(xs) <= 120:
            self.plot.addItem(
                pg.ScatterPlotItem(
                    xs,
                    ys,
                    size=5,
                    brush=pg.mkBrush(Colors.ACCENT),
                    pen=pg.mkPen(Colors.SURFACE_1, width=1),
                )
            )
        self.plot.enableAutoRange()

    def _mouse_moved(self, event):
        if not self._parsed:
            return self.tooltip.hide()
        scene_pos = event[0]
        if not self.plot.sceneBoundingRect().contains(scene_pos):
            return self.tooltip.hide()
        pos = self.plot.plotItem.vb.mapSceneToView(scene_pos)
        mouse_x = pos.x()
        px, point = min(self._parsed, key=lambda item: abs(item[0] - mouse_x))
        xr = self.plot.plotItem.vb.viewRange()[0]
        vw = max(1.0, xr[1] - xr[0])
        if abs(px - mouse_x) > vw * 0.04:
            return self.tooltip.hide()
        self.tooltip.setText(
            f"{str(point.date)[:19]}\nمنبع: {point.source_id or '—'}\n{self.LABELS[self.parameter]}: {point.value:,.2f} {self.UNITS[self.parameter]}"
        )
        local = self.mapFromGlobal(self.plot.mapToGlobal(scene_pos.toPoint()))
        self.tooltip.adjustSize()
        self.tooltip.move(
            min(max(8, local.x() + 12), max(8, self.width() - self.tooltip.width() - 8)),
            max(8, local.y() - self.tooltip.height() - 8),
        )
        self.tooltip.show()
        self.tooltip.raise_()
