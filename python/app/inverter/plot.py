"""Draws the inverter curves. Uses only matplotlib, so it works without the window."""

from matplotlib.figure import Figure

from app.shared.plot_style import show_legend, style_axes
from app.shared.theme import DARK_PLOT

VOLTAGE_LABEL = {"halfbridge": "Voltage, sw (V)", "halfbridge_sine": "Voltage, sw (V)",
                 "threephase": "Voltage, A to B (V)"}
WANTED_LABEL = {"halfbridge": "Average", "halfbridge_sine": "25 Hz sine and average",
                "threephase": "25 Hz sine"}


def short_name(settings):
    if settings.circuit == "halfbridge":
        return f"Half-bridge, duty cycle {settings.duty:g}"
    name = "Three-phase" if settings.circuit == "threephase" else "Half-bridge sine"
    return f"{name}, {settings.f_switch / 1000:g} kHz"


def same_time_scale(first, second):
    """The fixed duty cycle is shown for 1 ms and the sines for 40 ms, so they do not fit together."""
    return (first.settings.circuit == "halfbridge") == (second.settings.circuit == "halfbridge")


class InverterPlot:
    def __init__(self, colors=DARK_PLOT):
        self.colors = colors
        self.figure = Figure(figsize=(8, 6), layout="constrained", facecolor=colors.background)
        self.ax_v, self.ax_i = self.figure.subplots(2, 1, sharex=True)

    def draw(self, result, held=None):
        """Draw the voltage and the currents. A held result is shown in gray."""
        if held and not same_time_scale(result, held):
            held = None
        circuit = result.settings.circuit
        fixed = circuit == "halfbridge"
        for ax in (self.ax_v, self.ax_i):
            ax.clear()

        self.ax_v.plot(result.time_ms, result.voltage, color=self.colors.voltage, lw=1.8 if fixed else 0.5,
                       alpha=1 if fixed else 0.45, label="Switched voltage")
        if held:
            self.ax_v.plot(held.time_ms, held.wanted, color=self.colors.held, lw=1.8, ls="--")
        self.ax_v.plot(result.time_ms, result.wanted, color=self.colors.text, lw=1.8, label=WANTED_LABEL[circuit])

        if held:
            self.ax_i.plot(held.time_ms, held.currents[0], color=self.colors.held, lw=1.2,
                           label=f"Held: {short_name(held.settings)}")
        names = ["Phase A", "Phase B", "Phase C"] if len(result.currents) == 3 else ["Output current"]
        for current, color, name in zip(result.currents, self.colors.phases, names):
            self.ax_i.plot(result.time_ms, current, color=color, lw=1.4, label=name)

        style_axes(self.ax_v, VOLTAGE_LABEL[circuit], self.colors)
        style_axes(self.ax_i, "Current (A)", self.colors)
        self.ax_v.set_yticks([-542, 0, 542] if circuit == "threephase" else [0, 271, 542])
        self.ax_i.set_xlim(0, 1 if fixed else 40)
        self.ax_i.set_xlabel("Time (ms)", color=self.colors.muted)
        if len(result.currents) == 1:
            shown = [result.currents[0].max()] + ([held.currents[0].max()] if held else [])
            low = min([0] + ([held.currents[0].min() * 1.1] if held else []))
            self.ax_i.set_ylim(low, 1.12 * max(shown))
        show_legend(self.figure, [self.ax_v, self.ax_i], self.colors)
