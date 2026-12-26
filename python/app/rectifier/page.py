"""The rectifier page: choose a circuit and see how it turns AC into DC."""

from PyQt6.QtCore import Qt

from app.rectifier.circuit import LTSPICE_FOLDER, value_text
from app.rectifier.plot import RectifierPlot, short_name
from app.schematic.view import SchematicView
from app.shared.ltspice_note import ltspice_note
from app.shared.simulation_page import SimulationPage
from app.shared.widgets import ChoiceBox, Switch
from models.ltspice_results import load_or_empty, load_rectifier_results
from models.rectifier import (ANALYSED_CAPACITORS, ANALYSED_LOADS, CIRCUITS, MY_DESIGN,
                              RIPPLE_LIMIT, RectifierSettings, simulate)


class RectifierPage(SimulationPage):
    def __init__(self):
        super().__init__("Rectifier", "Turns grid AC into DC", simulate, MY_DESIGN, RectifierPlot(),
                         SchematicView(LTSPICE_FOLDER, value_text, highlight=("D1",)))

    def create_settings(self):
        self.ltspice_results = load_or_empty(load_rectifier_results)
        self.circuit = ChoiceBox("Circuit", list(CIRCUITS.items()), MY_DESIGN.circuit)
        self.capacitor = ChoiceBox("Capacitor, C1", [(c, f"{c} µF") for c in ANALYSED_CAPACITORS], MY_DESIGN.c_uf)
        self.load = ChoiceBox("Load, R2", [(r, f"{r} Ω") for r in ANALYSED_LOADS], MY_DESIGN.r_load)
        self.from_zero = Switch("Voltage axis from 0 V", checked=True)
        for choice, stretch in ((self.circuit, 2), (self.capacitor, 1), (self.load, 1)):
            self.settings_row.addWidget(choice, stretch)
            choice.changed.connect(self.schedule)
        self.settings_row.addWidget(self.from_zero, alignment=Qt.AlignmentFlag.AlignBottom)
        self.from_zero.toggled.connect(self.redraw)

    def settings(self):
        return RectifierSettings(self.circuit.value(), self.capacitor.value(), self.load.value())

    def show_settings(self, settings):
        self.circuit.set_value(settings.circuit)
        self.capacitor.set_value(settings.c_uf)
        self.load.set_value(settings.r_load)

    def show_numbers(self, result):
        def note(name, unit):
            return ltspice_note(result.settings, self.ltspice_results, name, unit)

        passed = result.ripple_percent <= RIPPLE_LIMIT
        state = "good" if passed else "bad"
        ripple, check, average, peak = self.cards
        ripple.show_metric("Ripple", f"{result.ripple_percent:.1f} %", note("ripple_percent", "%"))
        ripple.show_bar(100 * result.ripple_percent / RIPPLE_LIMIT, state)
        if result.settled:
            check.show_metric("Design check", "Pass" if passed else "Fail", f"Limit: {RIPPLE_LIMIT:g} % ripple", state)
        else:
            check.show_metric("Design check", "Not settled", "The numbers are not final", "warning")
        average.show_metric("Average voltage", f"{result.average:.1f} V", note("average", "V"))
        peak.show_metric("Peak current in D1", f"{result.diode_peak:.1f} A", note("diode_peak", "A"))

    def held_note(self, held):
        return f"Held: {short_name(held.settings)}\n{held.ripple_percent:.1f} % ripple, {held.diode_peak:.1f} A peak"

    def plot_options(self):
        return {"from_zero": self.from_zero.isChecked()}
