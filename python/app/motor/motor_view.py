"""The turning motor, seen from the end of the shaft. It plays the simulated speeds in slow motion."""

import numpy as np
from PyQt6.QtCore import QElapsedTimer, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QWidget

from app.shared import theme
from app.shared.zoom_view import drawing_font

SLOW_MOTION = 10        # times slower than in the simulation
FRAME_TIME = 30         # ms between two pictures
TEXT_WIDTH = 150        # pixels, to the right of the motor
ROW = 24
STATOR_SLOTS, ROTOR_BARS = 12, 10

FIELD = theme.ACCENT                # the same colours as in the curves
ROTOR = theme.DARK_PLOT.current


def degrees_turned(rpm, time):
    """How far something has turned at each moment, from its speed."""
    step = time[1] - time[0]
    return np.concatenate([[0], np.cumsum(rpm[:-1])]) * 6 * step       # 1 rpm = 6 degrees per second


class MotorView(QWidget):
    moved = pyqtSignal(float)       # sends the time in the simulation, for every picture
    finished = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.result = None
        self.moment = 0.0           # s, where we are in the simulation
        self.playing = False
        self.text_font = drawing_font(13)
        self.clock = QElapsedTimer()
        self.timer = QTimer(self)
        self.timer.setInterval(FRAME_TIME)
        self.timer.timeout.connect(self._next_picture)
        self.setMinimumSize(300, 110)

    # ---------- Playing ----------

    def show_result(self, result):
        """Get ready for a new result. The motor stands still until it is started."""
        self.result = result
        self.field_angle = degrees_turned(result.field, result.time)
        self.rotor_angle = degrees_turned(result.speed, result.time)
        self.set_playing(False)
        self.go_to(0.0)

    def set_playing(self, playing):
        self.playing = playing and self.result is not None
        self._run_timer()

    def restart(self):
        self.go_to(0.0)
        self.set_playing(True)

    def is_finished(self):
        return self.result is not None and self.moment >= self.result.time[-1]

    def go_to(self, moment):
        self.moment = moment
        self.moved.emit(moment)
        self.update()

    def _run_timer(self):
        """Only run when someone can see it."""
        if self.playing and self.isVisible():
            self.clock.start()
            self.timer.start()
        else:
            self.timer.stop()

    def showEvent(self, event):
        super().showEvent(event)
        self._run_timer()

    def hideEvent(self, event):
        super().hideEvent(event)
        self.timer.stop()

    def _next_picture(self):
        moment = self.moment + self.clock.restart() / 1000 / SLOW_MOTION
        self.go_to(min(moment, float(self.result.time[-1])))
        if self.is_finished():
            self.set_playing(False)
            self.finished.emit()

    # ---------- Drawing ----------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        painter.fillRect(self.rect(), QColor(theme.CARD))
        if self.result:
            now = min(int(np.searchsorted(self.result.time, self.moment)), len(self.result.time) - 1)
            size = min(self.width() - TEXT_WIDTH, self.height()) - 4
            left = (self.width() - TEXT_WIDTH - size) / 2
            painter.save()
            painter.translate(left + size / 2, self.height() / 2)
            painter.scale(size / 200, size / 200)       # the motor is drawn with a radius of 100
            self._draw_motor(painter, float(self.field_angle[now]), float(self.rotor_angle[now]))
            painter.restore()
            self._draw_numbers(painter, now)
        painter.end()

    def _draw_motor(self, painter, field_angle, rotor_angle):
        def pen(color, width):
            painter.setPen(QPen(QColor(color), width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                Qt.PenJoinStyle.RoundJoin))

        def circles(count, distance, radius):
            for number in range(count):
                painter.save()
                painter.rotate(360 / count * number)
                painter.drawEllipse(QPointF(0, -distance), radius, radius)
                painter.restore()

        # The stator stands still
        pen(theme.WIRE, 2)
        painter.setBrush(QColor(theme.CONTROL))
        painter.drawEllipse(QPointF(0, 0), 98, 98)
        painter.setBrush(QColor(theme.CARD))
        circles(STATOR_SLOTS, 84, 7)
        painter.drawEllipse(QPointF(0, 0), 70, 70)

        # The rotor
        painter.save()
        painter.rotate(rotor_angle)
        pen(theme.SYMBOL, 2)
        painter.setBrush(QColor(theme.CONTROL_HOVER))
        painter.drawEllipse(QPointF(0, 0), 62, 62)
        painter.setBrush(QColor(theme.CARD))
        circles(ROTOR_BARS, 50, 5)
        painter.drawEllipse(QPointF(0, 0), 14, 14)
        pen(ROTOR, 2)
        painter.setBrush(QColor(ROTOR))
        painter.drawEllipse(QPointF(0, -50), 7, 7)
        painter.restore()

        # The direction of the field
        painter.save()
        painter.rotate(field_angle)
        pen(FIELD, 5)
        shaft = QPainterPath(QPointF(0, -20))
        shaft.lineTo(0, -80)
        painter.drawPath(shaft)
        painter.setBrush(QColor(FIELD))
        tip = QPainterPath(QPointF(0, -92))
        tip.lineTo(-8, -78)
        tip.lineTo(8, -78)
        tip.closeSubpath()
        pen(FIELD, 2)
        painter.drawPath(tip)
        painter.restore()

    def _draw_numbers(self, painter, now):
        result = self.result
        lag = result.field[now] - result.speed[now]
        rows = [("Time", f"{result.time[now]:.2f} s", theme.TEXT), ("Field", f"{result.field[now]:.0f} rpm", FIELD),
                ("Motor", f"{result.speed[now]:.0f} rpm", ROTOR), ("Lag", f"{abs(lag):.0f} rpm", theme.TEXT),
                ("Load", f"{result.load[now]:.0f} Nm", theme.TEXT)]
        painter.setFont(self.text_font)
        left = self.width() - TEXT_WIDTH + 16
        height = min(ROW, self.height() / len(rows))
        top = (self.height() - height * len(rows)) / 2
        for number, (name, value, color) in enumerate(rows):
            row = QRectF(left, top + number * height, TEXT_WIDTH - 16, height)
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(row, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
            painter.setPen(QColor(color))
            painter.drawText(row, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, value)
