"""The results page: tables with everything simulated in LTspice and Simulink, one tab for each phase."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QBrush, QColor
from PyQt6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem, QTabWidget

from app.shared import theme
from app.shared.widgets import Page, button, text_label
from models import inverter, motor, rectifier
from models.ltspice_results import load_inverter_results, load_or_empty, load_rectifier_results
from models.simulink_results import load_motor_results

RECTIFIER_COLUMNS = ["Circuit", "Capacitor", "Average voltage", "Ripple", "Ripple %", "Diode peak", "Check"]
INVERTER_COLUMNS = ["Circuit", "Setting", "Voltage", "Current", "Current ripple", "THD", "Check"]

MOTOR_COLUMNS = ["Load", "Frequency", "Speed", "Speed by hand"]


def rectifier_row(result):
    values = result.values
    passed = values["ripple_percent"] <= rectifier.RIPPLE_LIMIT
    return [rectifier.CIRCUITS[result.settings.circuit], f"{result.settings.c_uf} µF", f"{values['average']:.1f} V",
            f"{values['ripple']:.1f} V", f"{values['ripple_percent']:.1f} %", f"{values['diode_peak']:.1f} A",
            "Pass" if passed else "Fail"]


def inverter_row(result):
    values, circuit = result.values, result.settings.circuit
    name = inverter.CIRCUITS[circuit]
    if circuit == "halfbridge":
        return [name, f"Duty cycle {result.settings.duty:g}", f"{values['average_voltage']:.1f} V average",
                f"{values['average_current']:.2f} A average", f"{values['current_ripple']:.2f} A", "–", "–"]
    start = [name, f"{result.settings.f_switch / 1000:g} kHz", f"{values['voltage_amplitude']:.1f} V amplitude",
             f"{values['current_amplitude']:.2f} A amplitude", "–"]
    if circuit == "halfbridge_sine":
        return start + ["–", "–"]
    return start + [f"{values['thd']:.1f} %", "Pass" if values["thd"] <= inverter.THD_LIMIT else "Fail"]


def motor_row(result):
    return [f"{result.settings.load:g} Nm", f"{motor.F_END:g} Hz", f"{result.values['speed']:.1f} rpm",
            f"{motor.by_hand(result.settings):.1f} rpm"]


class ResultsTable(QTableWidget):
    """A table where each row can be opened on its own page."""

    open_requested = pyqtSignal(object)     # sends the settings of the row

    def __init__(self, columns, results, make_row):
        super().__init__(len(results), len(columns))
        self.results = results
        left = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
        self.setHorizontalHeaderLabels(columns)
        self.horizontalHeader().setDefaultAlignment(left)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.horizontalHeader().setHighlightSections(False)
        self.verticalHeader().setVisible(False)
        self.verticalHeader().setDefaultSectionSize(40)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setShowGrid(False)
        colors = {"Pass": theme.GOOD, "Fail": theme.BAD}
        for row, result in enumerate(results):
            for column, text in enumerate(make_row(result)):
                item = QTableWidgetItem(text)
                item.setTextAlignment(left)
                if text in colors:
                    item.setForeground(QBrush(QColor(colors[text])))
                self.setItem(row, column, item)
        self.cellDoubleClicked.connect(self._open_row)

    def open_selected(self):
        if self.selectedItems():
            self._open_row(self.selectedItems()[0].row())

    def _open_row(self, row, _column=0):
        self.open_requested.emit(self.results[row].settings)


class ResultsPage(Page):
    open_requested = pyqtSignal(object)

    def __init__(self):
        super().__init__("Simulation results", "Double-click a row to see its curves")
        self.open_button = button("Open selected", "open", variant="primary", tooltip="Show the curves for this row")
        self.open_button.setEnabled(False)
        self.open_button.clicked.connect(self._open_selected)
        self.action_row.addWidget(self.open_button)

        self.tabs = QTabWidget()
        self._add_table("Rectifier", RECTIFIER_COLUMNS, load_or_empty(load_rectifier_results), rectifier_row)
        self._add_table("Inverter", INVERTER_COLUMNS, load_or_empty(load_inverter_results), inverter_row)
        self._add_table("Motor", MOTOR_COLUMNS, load_or_empty(load_motor_results), motor_row)
        self.tabs.currentChanged.connect(self._update_open_button)
        self.body.addWidget(self.tabs, stretch=1)

        note = text_label("The rectifier and the inverter are simulated in LTspice, and the motor in Simulink. "
                          f"Pass means at most {rectifier.RIPPLE_LIMIT:g} % ripple for the rectifier, "
                          f"and at most {inverter.THD_LIMIT:g} % THD for the three-phase inverter.", "muted")
        note.setWordWrap(True)
        self.body.addWidget(note)

    def _add_table(self, title, columns, results, make_row):
        table = ResultsTable(columns, results, make_row)
        table.open_requested.connect(self.open_requested)
        table.itemSelectionChanged.connect(self._update_open_button)
        self.tabs.addTab(table, title if results else f"{title} (no files found)")

    def _update_open_button(self, *_):
        self.open_button.setEnabled(bool(self.tabs.currentWidget().selectedItems()))

    def _open_selected(self):
        self.tabs.currentWidget().open_selected()
