"""
Half-bridge with fixed duty cycle

Shows that the average output voltage is the duty cycle times the DC voltage.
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
F_SWITCH = 5000.0   # Hz, switching frequency
DUTY_CYCLES = [0.1, 0.3, 0.5, 0.7, 0.9]

DT = 5e-7           # s, time step
T_END = 10e-3       # s, simulated time
T_MEASURE = 8e-3    # s, measure from here, when startup is over


def output_voltage(t, duty):
    """542 V while the top switch is on, 0 V while the bottom switch is on."""
    position = (t * F_SWITCH) % 1.0       # 0 to 1 within one switching cycle
    return np.where(position < duty, V_DC, 0.0)


def load_current(v_load):
    """Step through time. Coil: L * di/dt = voltage - R * current."""
    i_out = np.zeros(len(v_load))
    i = 0.0
    for k, v in enumerate(v_load):
        i_out[k] = i
        i += DT * (v - R * i) / L
    return i_out


def style(ax):
    ax.grid(color="#e6e6e6")
    ax.set_axisbelow(True)
    ax.spines[["top", "right"]].set_visible(False)


def main():
    # The half step keeps the samples away from the exact switching moments
    t = (np.arange(round(T_END / DT)) + 0.5) * DT
    keep = t >= T_MEASURE
    t_ms = (t[keep] - T_MEASURE) * 1e3
    fig_v, axes = plt.subplots(5, 1, figsize=(10, 7), sharex=True)
    fig_i, ax_i = plt.subplots(figsize=(10, 5.4))
    rows = []

    for duty, color, ax in zip(DUTY_CYCLES, COLORS, axes):
        v = output_voltage(t, duty)
        i = load_current(v)[keep]
        v = v[keep]
        ripple = i.max() - i.min()
        rows.append([duty, v.mean(), i.mean(), ripple])
        ax.plot(t_ms, v, color=color, lw=1.8)
        ax.axhline(v.mean(), color="#444", ls="--", lw=1.2)
        ax.set(xlim=(0, 1), ylim=(-40, 600), yticks=[0, V_DC])
        ax.set_title(f"Duty cycle {duty}: average {v.mean():.0f} V (dashed)", loc="left", fontsize=11)
        style(ax)
        ax_i.plot(t_ms, i, color=color, lw=2,
                  label=f"{duty}: average {i.mean():.1f} A, ripple {ripple:.2f} A")

    axes[2].set_ylabel("Output voltage (V)")
    axes[-1].set_xlabel("Time (ms)")
    fig_v.tight_layout()
    fig_v.savefig(HERE / "figures" / "halfbridge_voltage.png", dpi=160)

    ax_i.set(xlim=(0, 1), ylim=(0, 28), xlabel="Time (ms)", ylabel="Output current (A)")
    ax_i.set_title("Half-bridge: output current for five duty cycles", loc="left")
    style(ax_i)
    fig_i.legend(loc="lower center", ncol=3, frameon=False)
    fig_i.tight_layout(rect=(0, 0.11, 1, 1))
    fig_i.savefig(HERE / "figures" / "halfbridge_current.png", dpi=160)

    table = pd.DataFrame(rows, columns=["duty", "Vavg_V", "Iavg_A", "Iripple_A"])
    ltspice_file = DATA / "halfbridge_results.csv"
    if ltspice_file.exists():
        table = table.merge(pd.read_csv(ltspice_file), on="duty", how="left", suffixes=("", "_LTspice"))
    print("Half-bridge with fixed duty cycle")
    print(table.round(2).to_string(index=False))
    plt.show()


if __name__ == "__main__":
    main()
