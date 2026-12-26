"""Simple line icons, drawn in code so that they always match the theme."""

from PyQt6.QtCore import QPointF, Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QPolygonF

# Each icon is a list of lines, drawn on a 24 x 24 grid
ICONS = {
    "rectifier": [[(2, 12), (8, 12)], [(8, 6), (8, 18), (16, 12), (8, 6)], [(16, 6), (16, 18)], [(16, 12), (22, 12)]],
    "inverter": [[(3, 12), (5, 7), (7.5, 5), (10, 7), (12, 12), (14, 17), (16.5, 19), (19, 17), (21, 12)]],
    "motor": [[(6, 7), (18, 7), (18, 17), (6, 17), (6, 7)], [(18, 12), (22, 12)], [(9, 7), (9, 17)], [(12, 7), (12, 17)],
              [(15, 7), (15, 17)], [(4, 20), (20, 20)]],
    "results": [[(3, 4), (21, 4), (21, 20), (3, 20), (3, 4)], [(3, 10), (21, 10)], [(10, 10), (10, 20)]],
    "hold": [[(9, 5), (9, 19)], [(15, 5), (15, 19)]],
    "play": [[(8, 5), (18, 12), (8, 19), (8, 5)]],
    "restart": [[(18, 6), (15, 4.5), (12, 4), (8, 5), (5, 8), (4, 12), (5, 16), (8, 19), (12, 20), (16, 19), (19, 16), (20, 12)],
                [(18, 1.5), (18, 6), (13.5, 7)]],
    "zoom": [[(4, 9), (4, 4), (9, 4)], [(15, 4), (20, 4), (20, 9)], [(20, 15), (20, 20), (15, 20)], [(9, 20), (4, 20), (4, 15)]],
    "pan": [[(12, 3), (12, 21)], [(3, 12), (21, 12)], [(9, 6), (12, 3), (15, 6)], [(9, 18), (12, 21), (15, 18)],
            [(6, 9), (3, 12), (6, 15)], [(18, 9), (21, 12), (18, 15)]],
    "save": [[(12, 4), (12, 15)], [(7, 10), (12, 15), (17, 10)], [(4, 20), (20, 20)]],
    "open": [[(5, 12), (19, 12)], [(13, 6), (19, 12), (13, 18)]],
}
SIZE = 24
SHARPNESS = 3       # draw larger than needed, so that icons are sharp on any screen


def icon(name, color):
    pixmap = QPixmap(SIZE * SHARPNESS, SIZE * SHARPNESS)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(SHARPNESS, SHARPNESS)
    painter.setPen(QPen(QColor(color), 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                        Qt.PenJoinStyle.RoundJoin))
    for line in ICONS[name]:
        painter.drawPolyline(QPolygonF([QPointF(x, y) for x, y in line]))
    painter.end()
    return QIcon(pixmap)
