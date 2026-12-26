"""Reusable building blocks for the pages."""

from PyQt6.QtCore import QObject, QPointF, QRectF, QSize, Qt, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QColor, QPainter, QPen, QPolygonF
from PyQt6.QtWidgets import (QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel,
                             QProgressBar, QPushButton, QVBoxLayout, QWidget)

from app.shared import theme
from app.shared.icons import icon


def set_style_property(widget, name, value):
    """Set a property that the style sheet looks at, and apply the new look."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def text_label(text, role=None):
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    return label


def button(text, icon_name=None, variant=None, checkable=False, tooltip=""):
    result = QPushButton(text)
    result.setCursor(Qt.CursorShape.PointingHandCursor)
    result.setCheckable(checkable)
    result.setToolTip(tooltip)
    if variant:
        result.setProperty("variant", variant)
    if icon_name:
        color = "#ffffff" if variant == "primary" else theme.TEXT
        result.setIcon(icon(icon_name, color))
        result.setIconSize(QSize(16, 16))
    return result


class Card(QFrame):
    """A rounded panel. Add content to card.content."""

    def __init__(self, title=None):
        super().__init__()
        self.setObjectName("card")
        self.content = QVBoxLayout(self)
        self.content.setContentsMargins(*[theme.CARD_MARGIN] * 4)
        self.content.setSpacing(theme.SMALL_GAP)
        self.header = QHBoxLayout()     # room for buttons to the right of the title
        self.header.setSpacing(theme.SMALL_GAP)
        if title:
            self.header.addWidget(text_label(title, "section"))
            self.header.addStretch()
            self.content.addLayout(self.header)


class MetricCard(Card):
    """One important number, with a short note below it."""

    def __init__(self, title="", with_bar=False):
        super().__init__()
        self.content.setSpacing(4)
        self.number = text_label("–", "metric")
        self.note = text_label("", "muted")
        self.title = text_label(title, "muted")
        self.content.addWidget(self.title)
        self.content.addWidget(self.number)
        self.content.addWidget(self.note)
        self.content.addStretch()
        self.bar = None
        if with_bar:
            self.bar = QProgressBar()
            self.bar.setRange(0, 100)
            self.bar.setTextVisible(False)
            self.content.addWidget(self.bar)

    def show_metric(self, title, number, note="", state=""):
        self.title.setText(title)
        self.show_value(number, note, state)

    def show_value(self, number, note="", state=""):
        self.number.setText(number)
        self.note.setText(note)
        set_style_property(self.number, "state", state)

    def hide_bar(self):
        self.bar.setVisible(False)

    def show_bar(self, percent, state):
        self.bar.setVisible(True)
        self.bar.setValue(round(min(max(percent, 0), 100)))
        set_style_property(self.bar, "state", state)


class ComboBox(QComboBox):
    """A drop-down list with a small arrow that matches the theme."""

    def paintEvent(self, event):
        super().paintEvent(event)
        if not self.isEnabled():
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(theme.MUTED), 1.6))
        x, y = self.width() - 17, self.height() / 2
        painter.drawPolyline(QPolygonF([QPointF(x - 4, y - 2), QPointF(x, y + 2), QPointF(x + 4, y - 2)]))
        painter.end()


class ChoiceBox(QWidget):
    """A title with a drop-down list. Each choice has a value and a text."""

    changed = pyqtSignal()

    def __init__(self, title, choices, value):
        super().__init__()
        self.title = text_label("", "muted")
        self.box = ComboBox()
        self.set_choices(title, choices, value)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addWidget(self.title)
        layout.addWidget(self.box)
        self.box.currentIndexChanged.connect(self._index_changed)

    def set_choices(self, title, choices, value):
        """Replace the whole list, without telling anyone that the value changed."""
        self.box.blockSignals(True)
        self.title.setText(title)
        self.box.setAccessibleName(title)
        self.box.clear()
        for choice, text in choices:
            self.box.addItem(text, choice)
        self.box.setEnabled(len(choices) > 1)       # nothing to choose from
        self.set_value(value)
        self.box.blockSignals(False)

    def value(self):
        return self.box.currentData()

    def set_value(self, value):
        self.box.setCurrentIndex(max(self.box.findData(value), 0))

    def _index_changed(self, _index):
        self.changed.emit()


class Switch(QCheckBox):
    """A check box that looks like an on/off switch."""

    TRACK_WIDTH, TRACK_HEIGHT, SPACE = 34, 18, 10

    def __init__(self, text, checked=False):
        super().__init__(text)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setChecked(checked)

    def sizeHint(self):
        text_width = self.fontMetrics().horizontalAdvance(self.text())
        return QSize(self.TRACK_WIDTH + self.SPACE + text_width + 2, 26)

    def hitButton(self, position):
        return self.rect().contains(position)       # the whole row can be clicked

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        top = (self.height() - self.TRACK_HEIGHT) / 2
        track = QRectF(1, top, self.TRACK_WIDTH, self.TRACK_HEIGHT)
        painter.setPen(QPen(QColor(theme.ACCENT if self.hasFocus() else theme.BORDER), 1))
        painter.setBrush(QColor(theme.BUTTON if self.isChecked() else theme.CONTROL))
        painter.drawRoundedRect(track, self.TRACK_HEIGHT / 2, self.TRACK_HEIGHT / 2)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#ffffff" if self.isChecked() else theme.MUTED))
        knob = self.TRACK_HEIGHT - 6
        x = self.TRACK_WIDTH - knob - 2 if self.isChecked() else 4
        painter.drawEllipse(QRectF(x, top + 3, knob, knob))
        painter.setPen(QColor(theme.TEXT))
        text_area = self.rect().adjusted(self.TRACK_WIDTH + self.SPACE, 0, 0, 0)
        painter.drawText(text_area, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        painter.end()


class Page(QWidget):
    """The frame of a page: a title, buttons to the right of it, and a body."""

    def __init__(self, title, subtitle):
        super().__init__()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        titles.addWidget(text_label(title, "title"))
        titles.addWidget(text_label(subtitle, "muted"))
        self.action_row = QHBoxLayout()
        self.action_row.setSpacing(theme.SMALL_GAP)
        header = QHBoxLayout()
        header.addLayout(titles)
        header.addStretch()
        header.addLayout(self.action_row)

        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(*[theme.PAGE_MARGIN] * 4)
        self.body.setSpacing(theme.GAP)
        self.body.addLayout(header)

    def close_page(self):
        """Pages that run something in the background stop it here."""


class Worker(QObject):
    """Runs a simulation in another thread, so that the window never freezes."""

    finished = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, function):
        super().__init__()
        self.function = function

    @pyqtSlot(object)
    def run(self, settings):
        try:
            self.finished.emit(self.function(settings))
        except Exception as error:      # show the problem instead of crashing
            self.failed.emit(str(error))
