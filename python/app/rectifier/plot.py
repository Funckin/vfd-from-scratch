"""Draws the rectifier curves. Uses only matplotlib, so it works without the window."""

import numpy as np
from matplotlib.figure import Figure

from app.shared.plot_style import show_legend, style_axes
from app.shared.theme import DARK_PLOT
from models.rectifier import CIRCUITS


def short_name(settings):
    name = CIRCUITS[settings.circuit].split(" (")[0]
    return f"{name}, {settings.c_uf:g} µF, {settings.r_load:g} Ω"


class RectifierPlot:
    def __init__(self, colors=DARK_PLOT):
        self.colors = colors
        self.figure = Figure(figsize=(8, 6), layout="constrained", facecolor=colors.background)
        self.ax_v, self.ax_i = self.figure.subplots(2, 1, sharex=True)

    def draw(self, result, held=None, from_zero=True):
        """Draw two grid periods. A held result is shown in gray behind."""
        self._panel(self.ax_v, "v_out", result, held, self.colors.voltage, "Voltage (V)")
        self._panel(self.ax_i, "i_d1", result, held, self.colors.current, "D1 current (A)")

        shown = [result] + ([held] if held else [])
        top = max(r.v_out.max() for r in shown)
        bottom = 0 if from_zero else min(r.v_out.min() for r in shown)
        margin = 0.08 * max(top - bottom, 1)
        self.ax_v.set_ylim(0 if from_zero else bottom - margin, top + margin)
        self.ax_i.set_ylim(0, 1.12 * max(1, max(r.i_d1.max() for r in shown)))
        self.ax_i.set_xlim(0, 40)
        self.ax_i.set_xlabel("Time (ms)", color=self.colors.muted)
        show_legend(self.figure, [self.ax_v], self.colors)

    def _panel(self, ax, name, result, held, color, ylabel):
        ax.clear()
        if held:
            self._line(ax, held, name, self.colors.held, "--", f"Held: {short_name(held.settings)}")
        self._line(ax, result, name, color, "-", f"Now: {short_name(result.settings)}")
        style_axes(ax, ylabel, self.colors)

    @staticmethod
    def _line(ax, result, name, color, style, label):
        period = result.time_ms[-1] + result.time_ms[1]
        t = np.concatenate([result.time_ms, result.time_ms + period])
        ax.plot(t, np.tile(getattr(result, name), 2), color=color, ls=style, lw=1.8, label=label)
