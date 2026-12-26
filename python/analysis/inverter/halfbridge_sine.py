"""
Half-bridge with sine PWM

A slow sine is compared with a fast triangle. The top switch is on while the
sine is above the triangle, so the average output follows the sine.
The switches are ideal and there is no dead time.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE.parents[2] / "2-inverter" / "data"
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#6a4ce2"]

# ---------- Circuit values ----------
V_DC = 542.0        # V, DC voltage from the rectifier
L = 10e-3           # H, coil in the load
R = 20.0            # ohm, resistance in the load
F_SWITCH = 5000.0   # Hz, switching frequency (the triangle)
F_OUT = 25.0        # Hz, output frequency (the sine), sets the motor speed
M = 0.8             # height of the sine, 0 to 1, sets the output voltage

DT = 5e-7           # s, time step
T_END = 0.1         # s, simulated time
T_MEASURE = 0.02    # s, measure from here, when startup is over


def triangle(t, f_switch):
    """Triangle wave between 0 and 1. It sets how fast we switch."""
    phase = (t * f_switch) % 1.0
    return 1 - np.abs(2 * phase - 1)


def load_current(v_load):
    """Step through time. Coil: L * di/dt = voltage - R * current."""
    i_out = np.zeros(len(v_load))
    i = 0.0
    for k, v in enumerate(v_load):
        i_out[k] = i
        i += DT * (v - R * i) / L
    return i_out


def amplitude(signal, t):
    """Amplitude of the part of the signal that has the output frequency."""
    w = 2 * np.pi * F_OUT * t
    return 2 * np.hypot(np.mean(signal * np.sin(w)), np.mean(signal * np.cos(w)))


def style(ax):
    ax.grid(color="#e6e6e6")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def main():
    t = (np.arange(round(T_END / DT)) + 0.5) * DT
    duty = 0.5 + 0.5 * M * np.sin(2 * np.pi * F_OUT * t)
    v = np.where(duty > triangle(t, F_SWITCH), V_DC, 0.0)
    i = load_current(v)
    keep = t >= T_MEASURE
    t, v, i, duty = t[keep], v[keep], i[keep], duty[keep]
    t_ms = (t - T_MEASURE) * 1e3

    fig = plt.figure(figsize=(10, 7.4))
    grid = fig.add_gridspec(2, 2, height_ratios=[1.25, 1])
    ax = fig.add_subplot(grid[0, :])
    ax.plot(t_ms, i, color=COLORS[0], lw=1.3)
    ax.set(xlim=(0, t_ms[-1]), ylim=(0, 28), xlabel="Time (ms)", ylabel="Output current (A)")
    ax.set_title(f"Output current: a {F_OUT:g} Hz sine", loc="left")
    style(ax)

    # Zoom in on 1 ms of the voltage at the top and the bottom of the sine
    first = t_ms < 1e3 / F_OUT
    for n, (index, place) in enumerate([(duty[first].argmax(), "top"), (duty[first].argmin(), "bottom")]):
        middle = t_ms[index]
        zoom = np.abs(t_ms - middle) <= 0.5
        ax = fig.add_subplot(grid[1, n])
        ax.plot(t_ms[zoom], v[zoom], color=COLORS[2], lw=1.8)
        ax.set(xlim=(middle - 0.5, middle + 0.5), ylim=(-30, 600), yticks=[0, V_DC / 2, V_DC], xlabel="Time (ms)")
        ax.set_title(f"Output voltage at the {place} of the sine", loc="left")
        if n == 0:
            ax.set_ylabel("Output voltage (V)")
        style(ax)
    fig.tight_layout()
    fig.savefig(HERE / "figures" / "halfbridge_sine.png", dpi=160)

    values = {"V1_V": amplitude(v, t), "I1_A": amplitude(i, t), "Iavg_A": i.mean(),
              "Imin_A": i.min(), "Imax_A": i.max()}
    table = pd.DataFrame({"Python": values})
    ltspice_file = DATA / "halfbridge_sine_results.csv"
    if ltspice_file.exists():
        table["LTspice"] = pd.read_csv(ltspice_file).iloc[0]
    print("Half-bridge with sine PWM (V1 and I1 = amplitude at the output frequency)")
    print(table.round(2).to_string())
    plt.show()


if __name__ == "__main__":
    main()
