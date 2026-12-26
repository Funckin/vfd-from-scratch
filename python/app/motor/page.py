"""The motor page: choose a load and see how the motor turns."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QHBoxLayout

from app.motor.live_curves import LiveCurves
from app.motor.model import MODEL_FOLDER, symbol_text, value_text
from app.motor.model_view import ModelView
from app.motor.motor_view import SLOW_MOTION, MotorView
from app.motor.plot import MotorPlot, short_name
from app.shared import theme
from app.shared.icons import icon
from app.shared.ltspice_note import ltspice_note
from app.shared.simulation_page import SimulationPage
from app.shared.widgets import Card, ChoiceBox, button
from models.ltspice_results import load_or_empty
from models.motor import ANALYSED_LOADS, F_END, K, MY_DESIGN, T_LOAD, MotorSettings, by_hand, simulate
from models.simulink_results import load_motor_results


class MotorPage(SimulationPage):
    drawing_title = "Model from Simulink"
    fit_tooltip = "Show the whole model"
    smallest_canvas = (360, 120)

    def __init__(self):
        super().__init__("Motor", f"Turns AC into motion, here at {F_END:g} Hz", simulate, MY_DESIGN, MotorPlot(),
                         ModelView(MODEL_FOLDER, symbol_text, value_text))

    # ---------- Building the page ----------

    def create_layout(self):
        """The model is long and low, so it gets the whole width. The motor stands next to the curves."""
        top = QHBoxLayout()
        top.setSpacing(theme.GAP)
        top.addWidget(self.settings_card(), stretch=1)
        top.addLayout(self.metrics_row(), stretch=3)
        self.body.addLayout(top)

        self.body.addWidget(self.drawing_card(), stretch=2)
        self.enlarge_button.hide()          # it already has the whole width
        self.design_button.hide()           # there is only the load to choose

        bottom = QHBoxLayout()
        bottom.setSpacing(theme.GAP)
        bottom.addWidget(self._motor_card(), stretch=2)
        bottom.addWidget(self.curves(), stretch=3)
        self.body.addLayout(bottom, stretch=3)
        self.live_curves = LiveCurves(self.canvas, self.plot)
        self.motor_view.moved.connect(self.live_curves.show_until)

    def _motor_card(self):
        self.motor_view = MotorView()
        self.play_button = button("Start", "play")
        restart = button("Restart", "restart", tooltip="Clear the curves and start again from 0 s")
        self.play_button.clicked.connect(self._play_or_pause)
        restart.clicked.connect(self._restart)
        self.motor_view.finished.connect(self._update_play_button)
        card = Card(f"Motor, {SLOW_MOTION} times slower")
        card.header.addWidget(self.play_button)
        card.header.addWidget(restart)
        card.content.addWidget(self.motor_view, stretch=1)
        return card

    # ---------- Running the motor ----------

    def _play_or_pause(self):
        self.motor_view.set_playing(not self.motor_view.playing)
        self._update_play_button()

    def _restart(self):
        self.motor_view.restart()
        self._update_play_button()

    def show_moment(self, moment):
        """Jump to a moment in the simulation. Used for the picture in the README."""
        self.motor_view.go_to(moment)
        self._update_play_button()

    def _update_play_button(self):
        playing = self.motor_view.playing
        self.play_button.setText("Pause" if playing else "Play" if self.motor_view.moment else "Start")
        self.play_button.setIcon(icon("hold" if playing else "play", theme.TEXT))
        self.play_button.setEnabled(not self.motor_view.is_finished())      # then only Restart makes sense

    def redraw(self):
        super().redraw()
        self.plot.show_until(self.motor_view.moment)        # keep the curves where the motor is

    # ---------- Settings and numbers ----------

    def create_settings(self):
        self.simulink_results = load_or_empty(load_motor_results)
        choices = [(load, f"{load} Nm after {T_LOAD:g} s" if load else "No load") for load in ANALYSED_LOADS]
        self.load = ChoiceBox("Load on the shaft", choices, MY_DESIGN.load)
        self.settings_row.addWidget(self.load, alignment=Qt.AlignmentFlag.AlignTop)
        self.load.changed.connect(self.schedule)

    def settings(self):
        return MotorSettings(self.load.value())

    def show_settings(self, settings):
        self.load.set_value(settings.load)

    def show_numbers(self, result):
        self.motor_view.show_result(result)
        self._update_play_button()
        speed, hand, lag, torque = self.cards
        load, values = result.settings.load, result.values
        speed.hide_bar()
        speed.show_metric("Motor speed", f"{values['speed']:.1f} rpm",
                          ltspice_note(result.settings, self.simulink_results, "speed", "rpm", program="Simulink"))
        hand.show_metric("Speed by hand", f"{by_hand(result.settings):.1f} rpm",
                         f"Lag: {load:g} Nm / {K:.2f}" if load else "Same as the field")
        lag.show_metric("Lag behind the field", f"{abs(values['lag']):.1f} rpm",
                        f"{100 * values['lag'] / result.field[-1]:.1f} % slower" if load else "No load, no lag")
        torque.show_metric("Motor torque", f"{abs(values['torque']):.1f} Nm",
                           "As strong as the load" if load else "Nothing to pull")

    def held_note(self, held):
        return f"Held: {short_name(held.settings)}, {held.values['speed']:.1f} rpm"
