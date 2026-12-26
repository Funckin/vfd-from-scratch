"""The widget that shows the Simulink model, drawn from the Simulink file itself."""

import zipfile
from xml.etree import ElementTree

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFontMetricsF, QPainterPath, QPen

from app.motor.simulink_file import read_model
from app.schematic.geometry import Box, around, around_boxes
from app.shared import theme
from app.shared.zoom_view import ZoomView, drawing_font

TEXT_SIZE = 12          # on the same grid as the model
SYMBOL_SIZE = 11
ROW = 16                # height of one line of text
LONGEST_NAME = 16       # letters on one line
ARROW = 6

# Small curves inside the blocks. (0, 0) is the top left corner and (1, 1) the bottom right.
CURVES = {
    "Ramp": [(0.15, 0.78), (0.42, 0.78), (0.85, 0.22)],
    "Saturate": [(0.12, 0.78), (0.35, 0.78), (0.65, 0.22), (0.88, 0.22)],
    "Step": [(0.15, 0.78), (0.5, 0.78), (0.5, 0.22), (0.85, 0.22)],
    "Scope": [(0.2, 0.2), (0.8, 0.2), (0.8, 0.6), (0.2, 0.6), (0.2, 0.2)],
}


def lines(points):
    path = QPainterPath(QPointF(*points[0]))
    for x, y in points[1:]:
        path.lineTo(x, y)
    return path


def split_name(name):
    """Long names get two lines."""
    if len(name) <= LONGEST_NAME:
        return [name]
    first, last = name.rsplit(" ", 1)
    return [first, last]


class ModelView(ZoomView):
    """Shows models from a folder with Simulink files."""

    LINE_WIDTH = 1.3

    def __init__(self, folder, symbol_text, value_text):
        super().__init__()
        self.folder = folder
        self.symbol_text = symbol_text
        self.value_text = value_text
        self.name = None            # the name of the model that is shown
        self.model = None
        self.labels = []            # for each block: its texts, their box and which side they are on
        self.text_font = drawing_font(TEXT_SIZE)
        self.symbol_font = drawing_font(SYMBOL_SIZE)
        self.setMinimumSize(320, 110)

    # ---------- Choosing what to show ----------

    def show_circuit(self, settings):
        file = self.folder / f"{settings.circuit}.slx"
        try:
            if settings.circuit != self.name:       # the drawing is the same for every load
                self.model = read_model(file)
                self.name = settings.circuit
                self.fit()
            self.labels = [self._label(block, settings) for block in self.model.blocks]
        except (OSError, KeyError, IndexError, ValueError, AttributeError, zipfile.BadZipFile,
                ElementTree.ParseError) as error:
            self.model = None
            self.message = f"Could not draw {file.name}\n{error}"
        self.update()

    def _label(self, block, settings):
        """The name and the value go below the block, or a bit to the left if a wire is in the way."""
        names = split_name(block.name)
        value = self.value_text(block, settings)
        texts = [(name, theme.TEXT) for name in names] + ([(value, theme.MUTED)] if value else [])
        width = max(QFontMetricsF(self.text_font).horizontalAdvance(text) for text, _ in texts) + 4
        height = ROW * len(texts)
        left, top, right, bottom = block.box
        middle = (left + right) / 2
        centered = Box(middle - width / 2, bottom + 4, middle + width / 2, bottom + 4 + height)
        moved = Box(right - width, bottom + 4, right, bottom + 4 + height)
        wires = [around(wire[n:n + 2]).grown(1) for wire in self.model.wires for n in range(len(wire) - 1)]
        for below in (centered, moved):
            if not any(below.overlap(wire) for wire in wires):
                return texts, below, Qt.AlignmentFlag.AlignHCenter
        middle = (top + bottom) / 2
        return (texts, Box(left - 8 - width, middle - height / 2, left - 8, middle + height / 2),
                Qt.AlignmentFlag.AlignRight)

    # ---------- Drawing ----------

    def box(self):
        if not self.model:
            return None
        blocks = [Box(*block.box) for block in self.model.blocks]
        wires = [around(wire) for wire in self.model.wires]
        return around_boxes(blocks + wires + [box for _, box, _ in self.labels]).grown(2)

    def draw(self, painter, line_width):
        def use(color):
            painter.setPen(QPen(QColor(color), line_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                Qt.PenJoinStyle.RoundJoin))

        use(theme.WIRE)
        for wire in self.model.wires:
            painter.drawPath(lines(wire))
        painter.save()
        painter.setBrush(QColor(theme.WIRE))
        for wire in self.model.wires:
            x, y = wire[-1]
            arrow = lines([(x - 1, y), (x - 1 - ARROW, y - ARROW / 2), (x - 1 - ARROW, y + ARROW / 2)])
            arrow.closeSubpath()
            painter.drawPath(arrow)
        for x, y in self.model.junctions:
            painter.drawEllipse(QPointF(x, y), 2, 2)
        painter.restore()

        for block in self.model.blocks:
            use(theme.SYMBOL)
            self._draw_block(painter, block)
        painter.setFont(self.text_font)
        for texts, box, side in self.labels:
            for number, (text, color) in enumerate(texts):
                painter.setPen(QColor(color))
                row = QRectF(box.left, box.top + number * ROW, box.width, ROW)
                painter.drawText(row, side | Qt.AlignmentFlag.AlignVCenter, text)

    def _draw_block(self, painter, block):
        left, top, right, bottom = block.box
        width, height = right - left, bottom - top
        if block.type == "Gain":
            outline = lines([(left, top), (right, (top + bottom) / 2), (left, bottom)])
            symbol_box = QRectF(left, top, 0.7 * width, height)
        else:
            outline = lines([(left, top), (right, top), (right, bottom), (left, bottom)])
            symbol_box = QRectF(left, top, width, height)
        outline.closeSubpath()
        painter.drawPath(outline)

        if block.type in CURVES:
            painter.drawPath(lines([(left + x * width, top + y * height) for x, y in CURVES[block.type]]))
        painter.setFont(self.symbol_font)
        if block.type == "Sum":
            for sign, y in (("+", 0.25), ("−", 0.75)):
                painter.drawText(QRectF(left + 2, top + y * height - 8, 12, 16), Qt.AlignmentFlag.AlignCenter, sign)
        elif block.type == "Integrator":
            middle_x, middle_y = (left + right) / 2, (top + bottom) / 2
            painter.drawText(QRectF(left, middle_y - 17, width, 16), Qt.AlignmentFlag.AlignCenter, "1")
            painter.drawPath(lines([(middle_x - 5, middle_y), (middle_x + 5, middle_y)]))
            painter.drawText(QRectF(left, middle_y + 1, width, 16), Qt.AlignmentFlag.AlignCenter, "s")
        elif self.symbol_text(block):
            painter.drawText(symbol_box, Qt.AlignmentFlag.AlignCenter, self.symbol_text(block))
