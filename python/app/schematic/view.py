"""The widget that shows a schematic."""

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QFontMetricsF, QPainterPath, QPen

from app.schematic import symbols
from app.schematic.geometry import leads
from app.schematic.layout import LINE_HEIGHT, make_schematic
from app.schematic.reader import read_circuit
from app.shared import theme
from app.shared.zoom_view import ZoomView, drawing_font

TEXT_SIZE = 20              # on the same grid as the circuit


class SchematicView(ZoomView):
    """Shows circuits from a folder with LTspice files. value_text(part, settings) writes the values."""

    def __init__(self, folder, value_text, highlight=()):
        super().__init__()
        self.folder = folder
        self.value_text = value_text
        self.highlight = highlight
        self.circuit = None         # the name of the circuit that is shown
        self.schematic = None
        self.text_font = drawing_font(TEXT_SIZE)
        self.setMinimumSize(320, 220)

    # ---------- Choosing what to show ----------

    def show_circuit(self, settings):
        file = self.folder / f"{settings.circuit}.asc"
        try:
            self.schematic = make_schematic(read_circuit(file), lambda part: self.value_text(part, settings),
                                            QFontMetricsF(self.text_font).horizontalAdvance)
            self.message = ""
        except (OSError, KeyError, IndexError, ValueError, TypeError) as error:
            self.schematic = None
            self.message = f"Could not draw {file.name}\n{error}"
        if settings.circuit != self.circuit:        # keep the zoom when only a value has changed
            self.circuit = settings.circuit
            self.fit()
        self.update()

    # ---------- Drawing ----------

    def box(self):
        return self.schematic.box() if self.schematic else None

    def draw(self, painter, line_width):
        def use(color):
            painter.setPen(QPen(QColor(color), line_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap,
                                Qt.PenJoinStyle.RoundJoin))

        painter.setFont(self.text_font)
        use(theme.WIRE)
        wires = QPainterPath()
        for start, end in self.schematic.wires + [lead for part in self.schematic.parts for lead in leads(part)]:
            wires.moveTo(*start)
            wires.lineTo(*end)
        painter.drawPath(wires)
        for x, y in self.schematic.grounds:
            symbols.ground(painter, x, y)

        for part in self.schematic.parts:
            use(theme.DARK_PLOT.current if part.name in self.highlight else theme.SYMBOL)
            painter.save()
            painter.translate(part.x, part.y)
            painter.rotate(part.turn)
            symbols.SYMBOLS[part.type](painter, part)
            painter.restore()

        use(theme.WIRE)
        for x, y in self.schematic.junctions:
            symbols.junction(painter, x, y)
        self._draw_labels(painter, use)

    def _draw_labels(self, painter, use):
        use(theme.ACCENT)
        for tag in self.schematic.tags:
            symbols.tag(painter, tag)
            tip = symbols.TAG_TIP
            text_box = {"left": (0, 0, -tip, 0), "right": (tip, 0, 0, 0), "up": (0, 0, 0, -tip), "down": (0, tip, 0, 0)}
            box = QRectF(QPointF(tag.box.left, tag.box.top), QPointF(tag.box.right, tag.box.bottom))
            painter.drawText(box.adjusted(*text_box[tag.side]), Qt.AlignmentFlag.AlignCenter, tag.name)

        align = {"left": Qt.AlignmentFlag.AlignLeft, "center": Qt.AlignmentFlag.AlignHCenter,
                 "right": Qt.AlignmentFlag.AlignRight}
        for text in self.schematic.texts:
            for number, line in enumerate(text.lines):
                color = theme.MUTED if number else self._name_color(text.part)
                painter.setPen(QColor(color))
                # Two pixels wider than measured, so that no letter is cut off
                row = QRectF(text.box.left - 1, text.box.top + number * LINE_HEIGHT, text.box.width + 2, LINE_HEIGHT)
                name, _, value = line.partition("  ") if text.part else (line, "", "")
                if value:       # name and value on the same line
                    painter.drawText(row, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, name)
                    painter.setPen(QColor(theme.MUTED))
                    painter.drawText(row, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, value)
                else:
                    painter.drawText(row, align[text.align] | Qt.AlignmentFlag.AlignVCenter, line)

    def _name_color(self, part):
        if not part:
            return theme.ACCENT     # a label
        return theme.DARK_PLOT.current if part in self.highlight else theme.TEXT
