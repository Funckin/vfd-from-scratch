"""The inverter page: choose a circuit and see how it turns DC into AC."""

from app.inverter.circuit import LTSPICE_FOLDER, value_text
from app.inverter.plot import InverterPlot, short_name
from app.schematic.view import SchematicView
from app.shared.ltspice_note import ltspice_note
from app.shared.simulation_page import SimulationPage
from app.shared.widgets import ChoiceBox
from models.inverter import (ANALYSED_DUTY_CYCLES, ANALYSED_FREQUENCIES, CIRCUITS, F_FIXED, F_OUT, M,
                             MY_DESIGN, THD_LIMIT, V_DC, InverterSettings, by_hand, simulate)
from models.ltspice_results import load_inverter_results, load_or_empty

FIRST_DUTY_CYCLE = 0.5


class InverterPage(SimulationPage):
    def __init__(self):
        super().__init__("Inverter", f"Turns {V_DC:.0f} V DC into AC", simulate, MY_DESIGN, InverterPlot(),
                         SchematicView(LTSPICE_FOLDER, value_text))

    def create_settings(self):
        self.ltspice_results = load_or_empty(load_inverter_results)
        self.circuit = ChoiceBox("Circuit", list(CIRCUITS.items()), MY_DESIGN.circuit)
        self.duty = ChoiceBox("Duty cycle", [(None, "Follows the sine")], None)
        self.frequency = ChoiceBox("Switching frequency", [(F_FIXED, "")], F_FIXED)
        self.sine = ChoiceBox("Sine", [(None, "")], None)
        self._update_choices(MY_DESIGN)
        for choice, stretch in ((self.circuit, 2), (self.duty, 1), (self.frequency, 1), (self.sine, 1)):
            self.settings_row.addWidget(choice, stretch)
        self.circuit.changed.connect(self._circuit_changed)
        self.duty.changed.connect(self.schedule)
        self.frequency.changed.connect(self.schedule)

    def _circuit_changed(self):
        duty = FIRST_DUTY_CYCLE if self.circuit.value() == "halfbridge" else None
        frequency = MY_DESIGN.f_switch if self.circuit.value() == "threephase" else F_FIXED
        self._update_choices(InverterSettings(self.circuit.value(), frequency, duty))
        self.schedule()

    def _update_choices(self, settings):
        """Each circuit was analysed with its own values, so the lists follow the circuit."""
        fixed = settings.circuit == "halfbridge"
        duties = [(d, f"{d:g}") for d in ANALYSED_DUTY_CYCLES] if fixed else [(None, "Follows the sine")]
        frequencies = ANALYSED_FREQUENCIES if settings.circuit == "threephase" else [F_FIXED]
        self.duty.set_choices("Duty cycle", duties, settings.duty)
        self.frequency.set_choices("Switching frequency", [(f, f"{f / 1000:g} kHz") for f in frequencies],
                                   settings.f_switch)
        self.sine.set_choices("Sine", [(None, "None" if fixed else f"{F_OUT:g} Hz, m = {M:g}")], None)

    def settings(self):
        return InverterSettings(self.circuit.value(), self.frequency.value(), self.duty.value())

    def show_settings(self, settings):
        self.circuit.set_value(settings.circuit)
        self._update_choices(settings)
        self.schedule()

    def show_numbers(self, result):
        def number(card, title, name, unit, decimals=1):
            card.show_metric(title, f"{result.values[name]:.{decimals}f} {unit}",
                      ltspice_note(result.settings, self.ltspice_results, name, unit, decimals))

        first, second, third, fourth = self.cards
        circuit = result.settings.circuit
        first.hide_bar()
        if circuit == "threephase":
            passed = result.values["thd"] <= THD_LIMIT
            state = "good" if passed else "bad"
            number(first, "Current distortion, THD", "thd", "%")
            first.show_bar(100 * result.values["thd"] / THD_LIMIT, state)
            second.show_metric("Design check", "Pass" if passed else "Fail", f"Limit: {THD_LIMIT:g} % THD", state)
            number(third, "Voltage A to B, amplitude", "voltage_amplitude", "V")
            number(fourth, "Current amplitude", "current_amplitude", "A", 2)
        elif circuit == "halfbridge_sine":
            number(first, "Voltage amplitude", "voltage_amplitude", "V")
            second.show_metric("Voltage by hand", f"{by_hand(result.settings):.1f} V", f"{M:g} × {V_DC:.0f} V / 2")
            number(third, "Average voltage", "average_voltage", "V")
            number(fourth, "Current amplitude", "current_amplitude", "A", 2)
        else:
            number(first, "Average voltage", "average_voltage", "V")
            second.show_metric("Voltage by hand", f"{by_hand(result.settings):.1f} V",
                        f"{result.settings.duty:g} × {V_DC:.0f} V")
            number(third, "Average current", "average_current", "A", 2)
            number(fourth, "Current ripple", "current_ripple", "A", 2)

    def held_note(self, held):
        text = f"Held: {short_name(held.settings)}"
        if held.settings.circuit == "threephase":
            text += f"\n{held.values['thd']:.1f} % THD"
        return text + "\nThe fixed duty cycle and the sines have different time scales, so they are not drawn together."
