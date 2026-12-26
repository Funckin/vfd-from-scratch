"""
The motor pictures for the README: the Simulink model as a drawing, and what happens in it.

The same simple motor as in 3-motor/build_motor_model.m, calculated in small time steps:
    torque       = K * (field speed - motor speed)
    acceleration = (torque - load) / J
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Polygon, Rectangle

HERE = Path(__file__).resolve().parent
COLORS = ["#257de0", "#f47230"]
LINE = "#30363d"

# ---------- Motor values ----------
F_END = 25.0        # Hz, the frequency from the inverter
T_RAMP = 1.0        # s, the time to reach F_END
LOAD = 10.0         # Nm, the load on the shaft
T_LOAD = 2.0        # s, when the load comes on
T_END = 3.0         # s, simulated time
J = 0.0131          # kg m^2, inertia of the motor
POLE_PAIRS = 2

# K from the nameplate: 4 kW and 1430 rpm at 50 Hz
W_RATED = 1430 * np.pi / 30                                     # rad/s
K = (4000 / W_RATED) / (2 * np.pi * 50 / POLE_PAIRS - W_RATED)  # Nm per rad/s

DT = 1e-5           # s, time step


def simulate():
    """Return time, field speed, motor speed (rad/s), torque and load (Nm)."""
    t = np.arange(round(T_END / DT) + 1) * DT
    field = 2 * np.pi / POLE_PAIRS * np.minimum(F_END * t / T_RAMP, F_END)
    load = np.where(t >= T_LOAD, LOAD, 0.0)
    speed = np.zeros(len(t))
    for n in range(len(t) - 1):
        torque = K * (field[n] - speed[n])
        speed[n + 1] = speed[n] + DT * (torque - load[n]) / J
    return t, field, speed, K * (field - speed), load


def style(ax):
    ax.grid(color="#e6e6e6")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def wire(ax, *points):
    """A line through the points, with an arrow at the end."""
    x, y = zip(*points)
    ax.plot(x[:-1], y[:-1], color=LINE, lw=1.3)
    ax.annotate("", points[-1], points[-2], arrowprops=dict(arrowstyle="-|>", color=LINE, lw=1.3, shrinkA=0, shrinkB=0))


def block(ax, number, x, y, name, text="", shape="box"):
    """A numbered Simulink block with its left side at x and its middle at y."""
    if shape == "gain":
        ax.add_patch(Polygon([(x, y - 0.5), (x, y + 0.5), (x + 1.3, y)], fc="white", ec=LINE, lw=1.4))
        ax.text(x + 0.42, y, text, ha="center", va="center", fontsize=10)
    elif shape == "sum":
        ax.add_patch(Rectangle((x, y - 0.5), 0.7, 1, fc="white", ec=LINE, lw=1.4))
        ax.text(x + 0.2, y + 0.25, "+", ha="center", va="center", fontsize=13)
        ax.text(x + 0.2, y - 0.25, "\u2212", ha="center", va="center", fontsize=13)
    else:
        ax.add_patch(Rectangle((x, y - 0.42), 1.2, 0.84, fc="white", ec=LINE, lw=1.4))
        ax.text(x + 0.6, y, text, ha="center", va="center", fontsize=12)
    middle = x + {"gain": 0.65, "sum": 0.35, "box": 0.6}[shape]
    ax.text(middle, y - 0.78, name, ha="center", va="center", fontsize=10.5)
    ax.text(middle, y + 0.78, str(number), ha="center", va="center", fontsize=10, color="white", fontweight="bold",
            bbox=dict(boxstyle="circle,pad=0.25", fc=COLORS[0], ec="none"))


def model():
    """The blocks in the same order as in Simulink, on two rows."""
    fig, ax = plt.subplots(figsize=(12, 7))
    top, low = 5.0, 1.9
    wire(ax, (1.5, top), (2.8, top))
    wire(ax, (4.0, top), (5.3, top))
    wire(ax, (6.6, top), (7.4, top), (7.4, 3.55), (0.0, 3.55), (0.0, low + 0.25), (0.5, low + 0.25))
    wire(ax, (1.2, low), (2.0, low))
    wire(ax, (3.3, low), (3.8, low), (3.8, low + 0.25), (4.5, low + 0.25))
    wire(ax, (3.3, -0.3), (3.8, -0.3), (3.8, low - 0.25), (4.5, low - 0.25))
    wire(ax, (5.2, low), (6.0, low))
    wire(ax, (7.3, low), (8.1, low))
    wire(ax, (9.3, low), (10.2, low))
    wire(ax, (11.5, low), (12.2, low))
    wire(ax, (9.7, low), (9.7, -1.55), (0.0, -1.55), (0.0, low - 0.25), (0.5, low - 0.25))
    ax.plot(9.7, low, "o", color=LINE, ms=5)
    ax.text(6.8, -1.3, "Motor speed goes back to block 4", ha="center", fontsize=10.5)

    block(ax, 1, 0.3, top, "Frequency")
    ax.plot([0.5, 0.85, 1.3], [top - 0.22, top - 0.22, top + 0.25], color=LINE, lw=1.6)
    block(ax, 2, 2.8, top, "Stop at end frequency")
    ax.plot([2.95, 3.2, 3.6, 3.85], [top - 0.22, top - 0.22, top + 0.22, top + 0.22], color=LINE, lw=1.6)
    block(ax, 3, 5.3, top, "Field speed", "2\u03c0/2", "gain")
    block(ax, 4, 0.5, low, "Lag", shape="sum")
    block(ax, 5, 2.0, low, "Torque", "k", "gain")
    block(ax, 6, 2.1, -0.3, "Load")
    ax.plot([2.3, 2.7, 2.7, 3.1], [-0.52, -0.52, -0.08, -0.08], color=LINE, lw=1.6)
    block(ax, 7, 4.5, low, "Torque left over", shape="sum")
    block(ax, 8, 6.0, low, "Acceleration", "1/J", "gain")
    block(ax, 9, 8.1, low, "Motor speed", r"$\frac{1}{s}$")
    block(ax, 10, 10.2, low, "To rpm", "30/\u03c0", "gain")
    ax.text(12.3, low, "Graph", va="center", fontsize=10.5)
    ax.set(xlim=(-0.3, 13.1), ylim=(-1.8, 6.1), aspect="equal")
    ax.axis("off")
    fig.tight_layout()
    fig.savefig(HERE / "figures" / "readme_model.png", dpi=160)


def result():
    """Speed and torque: start, no load, and with load."""
    t, field, speed, torque, load = simulate()
    rpm = speed * 30 / np.pi
    fig, (ax_n, ax_t) = plt.subplots(2, 1, figsize=(10, 6.8), sharex=True, height_ratios=[1.5, 1])
    ax_n.plot(t, field * 30 / np.pi, color="#8a929c", ls="--", lw=1.6, label="Field")
    ax_n.plot(t, rpm, color=COLORS[0], lw=2.2, label="Motor")
    ax_n.set(xlim=(0, T_END), ylim=(0, 900), ylabel="Speed (rpm)")
    ax_n.set_title("Speed", loc="left")
    ax_n.text(1.5, 790, "750 rpm", ha="center")
    ax_n.text(2.5, 650, f"{rpm[-1]:.0f} rpm", ha="center")
    ax_n.legend(ncol=2, loc="lower right", frameon=False)
    ax_t.plot(t, load, color="#8a929c", ls="--", lw=1.6, label="Load")
    ax_t.plot(t, torque, color=COLORS[1], lw=2.2, label="Motor")
    ax_t.set(ylim=(-0.5, 12), xlabel="Time (s)", ylabel="Torque (Nm)")
    ax_t.set_title("Torque", loc="left")
    ax_t.legend(ncol=2, loc="upper left", frameon=False)
    for ax in (ax_n, ax_t):
        style(ax)
    fig.tight_layout()
    fig.savefig(HERE / "figures" / "readme_speed.png", dpi=160)
    print(f"K = {K:.3f}. Without load: {rpm[round(1.95 / DT)]:.1f} rpm. With load: {rpm[-1]:.1f} rpm")


def main():
    (HERE / "figures").mkdir(exist_ok=True)
    model()
    result()


if __name__ == "__main__":
    main()
