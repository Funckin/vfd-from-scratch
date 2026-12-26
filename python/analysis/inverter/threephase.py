"""
Three-phase inverter with sine PWM (6 switches)

Three half-bridges with sines shifted 120 degrees. The simulation is repeated
for several switching frequencies, to compare how clean the current is (THD)
with how often the switches have to work.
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
F_OUT = 25.0        # Hz, output frequency (the sine), sets the motor speed
M = 0.8             # height of the sine, 0 to 1, sets the output voltage
F_SWITCH = [1000, 2000, 4000, 8000, 16000]   # Hz, each is double the one before
F_SHOWN = 4000      # Hz, the one drawn in the waveform figure

DT = 5e-7           # s, time step
T_END = 0.06        # s, simulated time
T_MEASURE = 0.02    # s, measure one full period of the sine from here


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


def thd_percent(i, t):
    """Everything in the current that is not the wanted sine, in percent of it."""
    i1_rms = amplitude(i, t) / np.sqrt(2)
    rest = np.mean(i**2) - np.mean(i)**2 - i1_rms**2
    return 100 * np.sqrt(max(rest, 0.0)) / i1_rms


def simulate(f_switch):
    """Return time, the three output voltages and the three currents."""
    t = (np.arange(round(T_END / DT)) + 0.5) * DT
    tri = triangle(t, f_switch)
    outputs = []
    for shift in (0, -120, 120):
        duty = 0.5 + 0.5 * M * np.sin(2 * np.pi * F_OUT * t + np.radians(shift))
        outputs.append(np.where(duty > tri, V_DC, 0.0))
    v = np.array(outputs)
    # The loads meet in a star point, which sits at the average of the outputs.
    # This is what removes the 271 V DC part.
    v_star = v.mean(axis=0)
    i = np.array([load_current(phase - v_star) for phase in v])
    keep = t >= T_MEASURE
    return t[keep], v[:, keep], i[:, keep]


def plot_waveforms(t, v, i):
    t_ms = (t - T_MEASURE) * 1e3
    fig, (ax_v, ax_i) = plt.subplots(2, 1, figsize=(10, 8))
    v_ab = v[0] - v[1]
    ax_v.plot(t_ms, v_ab, color="#9dc8f7", lw=0.6, label="Voltage between A and B")
    w = 2 * np.pi * F_OUT * t
    wanted = 2 * np.mean(v_ab * np.sin(w)) * np.sin(w) + 2 * np.mean(v_ab * np.cos(w)) * np.cos(w)
    ax_v.plot(t_ms, wanted, color="#0f4a96", lw=2.2, label=f"Its {F_OUT:g} Hz part, amplitude {amplitude(v_ab, t):.0f} V")
    ax_v.set(xlim=(0, 40), ylim=(-600, 780), yticks=[-V_DC, 0, V_DC], xlabel="Time (ms)", ylabel="Voltage (V)")
    ax_v.set_title("Three-phase inverter: voltage between two outputs", loc="left")
    ax_v.legend(ncol=2, loc="upper right", frameon=False)
    for phase, name, color in zip(i, "ABC", COLORS):
        ax_i.plot(t_ms, phase, color=color, lw=1.3, label=f"Phase {name}")
    ax_i.set(xlim=(0, 40), ylim=(-14, 18), xlabel="Time (ms)", ylabel="Current (A)")
    ax_i.set_title(f"Phase currents at {F_SHOWN / 1000:g} kHz switching frequency", loc="left")
    ax_i.legend(ncol=3, loc="upper right", frameon=False)
    style(ax_v)
    style(ax_i)
    fig.tight_layout()
    fig.savefig(HERE / "figures" / "threephase_waveforms.png", dpi=160)


def plot_comparison(table):
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.8))
    labels = [f"{f / 1000:g}" for f in table["fsw_Hz"]]
    panels = [("THD_pct", "Current distortion (THD, %)", COLORS[0], "{:.1f}%"),
              ("switchings_per_s", "Turn-ons per second, one switch", COLORS[1], "{:.0f}")]
    for ax, (column, title, color, text) in zip(axes, panels):
        bars = ax.bar(labels, table[column], color=color, width=0.6)
        ax.bar_label(bars, labels=[text.format(x) for x in table[column]], padding=3)
        ax.set(xlabel="Switching frequency (kHz)")
        ax.set_title(title, loc="left")
        ax.margins(y=0.12)
        style(ax)
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(HERE / "figures" / "threephase_comparison.png", dpi=160)


def main():
    rows = []
    for f_switch in F_SWITCH:
        t, v, i = simulate(f_switch)
        turn_ons = np.sum(np.diff(v[0]) > 0) / (t[-1] - t[0])
        rows.append([f_switch, amplitude(i[0], t), i[0].mean(), thd_percent(i[0], t), turn_ons])
        if f_switch == F_SHOWN:
            plot_waveforms(t, v, i)
    table = pd.DataFrame(rows, columns=["fsw_Hz", "I1_A", "Iavg_A", "THD_pct", "switchings_per_s"])
    plot_comparison(table)

    ltspice_file = DATA / "threephase_results.csv"
    if ltspice_file.exists():
        table = table.merge(pd.read_csv(ltspice_file), on="fsw_Hz", how="left", suffixes=("", "_LTspice"))
    print("Three-phase inverter")
    print(table.round(2).to_string(index=False))
    plt.show()


if __name__ == "__main__":
    main()
