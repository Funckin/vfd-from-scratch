"""
One drawing function for each electrical symbol.

Every function draws on LTspice's own grid. The lines out to the pins are in
LEAD_ENDS in geometry.py, and look like the wires. The painter already has the right pen, position and rotation.
"""

import math

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QPainterPath

from app.schematic.layout import TAG_POINT as TAG_TIP


def _line(painter, *points):
    path = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        path.lineTo(x, y)
    painter.drawPath(path)


def _filled(painter, *points):
    """A closed shape in the same colour as the lines."""
    path = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.drawPath(path)
    painter.restore()


def _plus(painter, x, y, size=6):
    _line(painter, (x - size, y), (x + size, y))
    _line(painter, (x, y - size), (x, y + size))


def _minus(painter, x, y, size=6):
    _line(painter, (x - size, y), (x + size, y))


# ---------- Two pins ----------

def resistor(painter, part):
    peaks = [(16 + (11 if number % 2 == 0 else -11), 31 + 10 * number) for number in range(6)]
    _line(painter, (16, 26), *peaks, (16, 86))


def inductor(painter, part):
    path = QPainterPath(QPointF(16, 24))
    for top in (24, 40, 56, 72):        # four half circles
        path.arcTo(16 - 11, top, 22, 16, 90, -180)
    painter.drawPath(path)


def capacitor(painter, part):
    painter.save()
    pen = painter.pen()
    pen.setWidthF(1.6 * pen.widthF())
    painter.setPen(pen)
    _line(painter, (1, 27), (31, 27))
    _line(painter, (1, 37), (31, 37))
    painter.restore()


def diode(painter, part):
    _filled(painter, (4, 21), (28, 21), (16, 43))
    _line(painter, (3, 44), (29, 44))


def voltage_source(painter, part):
    painter.drawEllipse(QPointF(0, 56), 32, 32)
    # The signs and the waveform stay upright when the source is turned
    for y, draw in ((37, _plus), (56, _waveform(part.value)), (75, _minus)):
        painter.save()
        painter.translate(0, y)
        painter.rotate(-part.turn)
        if part.turn in (90, 270):      # the signs are side by side, so they need more space
            painter.scale(0.75, 0.75)
        draw(painter, 0, 0)
        painter.restore()


def _waveform(value):
    """A small picture of the signal. A DC source has none."""
    def sine(painter, x, y):
        points = [(x - 10 + number, y - 5 * math.sin(math.pi * number / 10)) for number in range(21)]
        _line(painter, *points)

    def pulse(painter, x, y):
        _line(painter, (x - 10, y + 5), (x - 5, y + 5), (x - 5, y - 5), (x + 5, y - 5), (x + 5, y + 5), (x + 10, y + 5))

    def triangle(painter, x, y):
        _line(painter, (x - 10, y + 5), (x - 5, y - 5), (x, y + 5), (x + 5, y - 5), (x + 10, y + 5))

    if value.startswith("SINE"):
        return sine
    if value.startswith("PULSE"):
        return triangle if "Tsw/2" in value else pulse      # slow edges make a triangle
    return lambda painter, x, y: None


def current_source(painter, part):
    painter.drawEllipse(QPointF(0, 40), 32, 32)
    _line(painter, (0, 20), (0, 48))
    _filled(painter, (-7, 46), (7, 46), (0, 60))


# ---------- More than two pins ----------

def switch(painter, part):
    """A switch that is closed when + is higher than −."""
    painter.drawEllipse(QPointF(0, 28), 3.5, 3.5)
    painter.drawEllipse(QPointF(0, 68), 3.5, 3.5)
    _line(painter, (-2, 65), (-17, 32))
    _plus(painter, -28, 32, 4)
    _minus(painter, -28, 64, 4)


def mosfet(painter, part):
    _line(painter, (8, 80), (8, 16))
    for top in (12, 38, 64):
        _line(painter, (16, top), (16, top + 20))
    _line(painter, (16, 22), (48, 22))
    _line(painter, (16, 74), (48, 74))
    _line(painter, (16, 48), (48, 48), (48, 74))
    _filled(painter, (18, 48), (29, 42), (29, 54))


def transistor(painter, part):
    _line(painter, (16, 18), (16, 78))
    _line(painter, (16, 36), (64, 12))
    _line(painter, (16, 60), (64, 84))
    _filled(painter, (56, 80), (43, 80), (48, 70))


def opamp(painter, part):
    _line(painter, (-32, 32), (32, 64), (-32, 96), (-32, 32))
    _minus(painter, -21, 48)
    _plus(painter, -21, 80)


# ---------- Ground, junctions and labels ----------

def ground(painter, x, y):
    _line(painter, (x, y), (x, y + 10))
    for half_width, down in ((14, 10), (9, 16), (4, 22)):
        _line(painter, (x - half_width, y + down), (x + half_width, y + down))


def junction(painter, x, y):
    painter.save()
    painter.setBrush(painter.pen().color())
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(QPointF(x, y), 5, 5)
    painter.restore()


def tag(painter, tag):
    """An outline that points at the wire."""
    box, x, y = tag.box, tag.x, tag.y
    tip = TAG_TIP
    if tag.side in ("left", "right"):
        edge, far = (box.right - tip, box.left) if tag.side == "left" else (box.left + tip, box.right)
        points = [(x, y), (edge, box.top), (far, box.top), (far, box.bottom), (edge, box.bottom)]
    else:
        edge, far = (box.bottom - tip, box.top) if tag.side == "up" else (box.top + tip, box.bottom)
        points = [(x, y), (x + 8, edge), (box.right, edge), (box.right, far), (box.left, far), (box.left, edge), (x - 8, edge)]
    _line(painter, *points, points[0])


# LTspice's name of each symbol
SYMBOLS = {
    "res": resistor, "ind": inductor, "cap": capacitor, "diode": diode, "voltage": voltage_source,
    "current": current_source, "ideal_switch": switch, "nmos": mosfet, "npn": transistor, "Opamps\\opamp": opamp,
}
