"""A drawing that can be zoomed and moved. Scroll to zoom, drag to move, double-click to fit."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import QWidget

from app.shared import theme

THINNEST_LINE = 1.2         # pixels, so that small drawings stay clear
MARGIN = 12                 # pixels
LARGEST_FIT = 1.3           # small drawings are not blown up more than this
ZOOM_RANGE = (1, 8)


def drawing_font(size):
    font = QFont()
    font.setFamilies(["Segoe UI", "Inter"])
    font.setPixelSize(size)
    font.setHintingPreference(QFont.HintingPreference.PreferNoHinting)      # same shape at every zoom
    return font


class ZoomView(QWidget):
    LINE_WIDTH = 2.0

    def __init__(self):
        super().__init__()
        self.message = ""
        self.zoom = 1.0             # 1 means that everything fits
        self.offset = QPointF(0, 0)
        self.drag_from = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        self.setToolTip("Scroll to zoom, drag to move, double-click to fit")

    # ---------- What each drawing must provide ----------

    def box(self):
        """The area to show, or None if there is nothing to draw."""
        raise NotImplementedError

    def draw(self, painter, line_width):
        raise NotImplementedError

    # ---------- Zooming and moving ----------

    def fit(self):
        """Show everything."""
        self.zoom = 1.0
        self.offset = QPointF(0, 0)
        self.update()

    def _scale(self, box):
        """Pixels for each step in the drawing."""
        fit = min((self.width() - 2 * MARGIN) / box.width, (self.height() - 2 * MARGIN) / box.height)
        return max(min(fit, LARGEST_FIT), 0.05) * self.zoom

    def wheelEvent(self, event):
        old = self.zoom
        self.zoom = min(max(old * 1.0015 ** event.angleDelta().y(), ZOOM_RANGE[0]), ZOOM_RANGE[1])
        if self.zoom == 1:
            self.offset = QPointF(0, 0)
        else:       # keep the point under the mouse where it is
            mouse = event.position() - QPointF(self.width() / 2, self.height() / 2)
            self.offset = mouse - (mouse - self.offset) * (self.zoom / old)
        event.accept()
        self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_from = event.position() - self.offset
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self.drag_from is not None:
            self.offset = event.position() - self.drag_from
            self.update()

    def mouseReleaseEvent(self, event):
        self.drag_from = None
        self.setCursor(Qt.CursorShape.OpenHandCursor)

    def mouseDoubleClickEvent(self, event):
        self.fit()

    # ---------- Drawing ----------

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        painter.fillRect(self.rect(), QColor(theme.CARD))
        box = self.box()
        if box:
            scale = self._scale(box)
            painter.translate(self.width() / 2 + self.offset.x(), self.height() / 2 + self.offset.y())
            painter.scale(scale, scale)
            painter.translate(-(box.left + box.right) / 2, -(box.top + box.bottom) / 2)
            self.draw(painter, max(self.LINE_WIDTH, THINNEST_LINE / scale))
        else:
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(QRectF(self.rect()), Qt.AlignmentFlag.AlignCenter, self.message)
        painter.end()
