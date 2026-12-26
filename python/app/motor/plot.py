"""Draws the motor curves. Uses only matplotlib, so it works without the window."""

import numpy as np
from matplotlib.figure import Figure

from app.shared.plot_style import show_legend, style_axes
from app.shared.theme import DARK_PLOT

EVERY = 20      # draw one point for each ms, which is enough for a smooth curve


def short_name(settings):
    return f"{settings.load:g} Nm"


class MotorPlot:
    def __init__(self, colors=DARK_PLOT):
        self.colors = colors
        self.figure = Figure(figsize=(10, 4), layout="constrained", facecolor=colors.background)
        self.ax_speed, self.ax_torque = self.figure.subplots(1, 2)
        self.moving = []        # the lines that grow while the motor turns, with all their points

    def draw(self, result, held=None):
        """Draw the whole speed and torque. A held result is shown in gray."""
        for ax in (self.ax_speed, self.ax_torque):
            ax.clear()
        if held:
            self.ax_speed.plot(held.time, held.speed, color=self.colors.held, lw=1.8,
                               label=f"Held: {short_name(held.settings)}")
            self.ax_torque.plot(held.time, held.torque, color=self.colors.held, lw=1.8)
        self.moving = [self._line(self.ax_speed, result.time, result.field, self.colors.voltage, "--", "Field"),
                       self._line(self.ax_speed, result.time, result.speed, self.colors.current, "-", "Motor"),
                       self._line(self.ax_torque, result.time, result.load, self.colors.phases[2], "--", "Load"),
                       self._line(self.ax_torque, result.time, result.torque, self.colors.current, "-")]

        style_axes(self.ax_speed, "Speed (rpm)", self.colors)
        style_axes(self.ax_torque, "Torque (Nm)", self.colors)
        self.ax_speed.set_ylim(0, 850)
        self.ax_torque.set_ylim(-0.5, 12)
        for ax in (self.ax_speed, self.ax_torque):
            ax.set_xlim(0, result.time[-1])
            ax.set_xlabel("Time (s)", color=self.colors.muted)
        show_legend(self.figure, [self.ax_speed, self.ax_torque], self.colors, columns=4)

    @staticmethod
    def _line(ax, time, values, color, style, label=None):
        time, values = time[::EVERY], values[::EVERY]
        # animated means that LiveCurves draws the line, and not matplotlib itself
        line, = ax.plot(time, values, color=color, lw=1.8, ls=style, label=label, animated=True)
        return ax, line, time, values

    def show_until(self, moment):
        """Only show what has happened before this moment. Nothing is shown at 0 s."""
        for _, line, time, values in self.moving:
            count = np.searchsorted(time, moment)
            line.set_data(time[:count], values[:count])
