"""
Circuit C: three-phase full-bridge rectifier, six-pulse (6 diodes)

The current flows from the highest phase to the lowest phase.
The capacitor is recharged six times per grid period, every 3.3 ms.

Simplification: only one pair of phases conducts at a time. That holds for
these component values, because each current pulse ends before the next starts.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# ---------- Circuit values (the same in all three files) ----------
V_PEAK = 325.0      # V, peak of one phase (230 V RMS)
FREQ = 50.0         # Hz
R_GRID = 0.5        # ohm, grid impedance per phase
R_LOAD = 100.0      # ohm
V_DIODE = 0.85      # V, voltage drop over one conducting diode
CAPACITORS = [100, 470, 1000, 4700]   # uF

DT = 5e-6           # s, time step
T_END = 0.3         # s, simulated time
T_MEASURE = 0.2     # s, measure from here, when startup is over


def grid_voltage(t, phase_deg=0.0):
    """Voltage of one grid phase at time t."""
    return V_PEAK * np.sin(2 * np.pi * FREQ * t + np.radians(phase_deg))


def source_voltage(t):
    """Voltage that drives the capacitor, and when its current goes through D1."""
    a = grid_voltage(t)
    b = grid_voltage(t, -120)
    c = grid_voltage(t, 120)
    highest = np.maximum(np.maximum(a, b), c)
    lowest = np.minimum(np.minimum(a, b), c)
    v = highest - lowest - 2 * V_DIODE    # two diodes conduct at a time
    return v, a == highest                # D1 belongs to phase a


def simulate(c_uf):
    """Step through time and return time, output voltage and D1 current."""
    c = c_uf * 1e-6
    t = np.arange(0, T_END, DT)
    v_source, in_d1 = source_voltage(t)
    v_out = np.zeros(len(t))
    i_d1 = np.zeros(len(t))
    v = 0.0
    for k in range(len(t)):
        # Diodes only conduct forward, so the current is never negative
        i = max(0.0, (v_source[k] - v) / (2 * R_GRID))
        v_out[k] = v
        i_d1[k] = i if in_d1[k] else 0.0
        # Capacitor: C * dv/dt = current in - current to the load
        v += DT * (i - v / R_LOAD) / c
    keep = t >= T_MEASURE
    return t[keep] - T_MEASURE, v_out[keep], i_d1[keep]


def main():
    here = Path(__file__).resolve().parent
    colors = ["#257de0", "#f47230", "#00b894", "#f2a600"]
    fig, (ax_v, ax_i) = plt.subplots(2, 1, figsize=(10, 8))
    rows = []

    for c_uf, color in zip(CAPACITORS, colors):
        t, v_out, i_d1 = simulate(c_uf)
        average = v_out.mean()
        ripple = v_out.max() - v_out.min()
        percent = 100 * ripple / average
        rows.append([c_uf, average, ripple, percent, i_d1.max()])
        ax_v.plot(t * 1e3, v_out, color=color, lw=2,
                  label=f"{c_uf} µF: ripple {percent:.1f}%")
        ax_i.plot(t * 1e3, i_d1, color=color, lw=2,
                  label=f"{c_uf} µF: peak {i_d1.max():.1f} A")

    # Same axes in all three files, so the plots can be compared directly
    ax_v.set(title="Six-pulse rectifier: output voltage", xlabel="Time (ms)",
             ylabel="Output voltage (V)", xlim=(0, 60), ylim=(0, 600))
    ax_i.set(title="Six-pulse rectifier: current in diode D1", xlabel="Time (ms)",
             ylabel="Current (A)", xlim=(0, 20), ylim=(0, 45))
    ax_v.legend(ncol=2, loc="lower right", frameon=False)
    ax_i.legend(loc="upper right", frameon=False)
    for ax in (ax_v, ax_i):
        ax.grid(color="#e6e6e6")
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(here / "figures" / "sixpulse.png", dpi=160)

    # Compare with LTspice
    table = pd.DataFrame(rows, columns=["C_uF", "Vavg_V", "Vripple_V", "Ripple_pct", "Ipeak_A"])
    ltspice_file = here.parents[2] / "1-rectifier" / "data" / "results.csv"
    if ltspice_file.exists():
        lt = pd.read_csv(ltspice_file)
        lt = lt.loc[lt["circuit"] == "sixpulse", ["C_uF", "Ripple_pct", "Ipeak_A"]]
        table = table.merge(lt, on="C_uF", how="left", suffixes=("", "_LTspice"))
    print("Six-pulse rectifier")
    print(table.round(2).to_string(index=False))
    plt.show()


if __name__ == "__main__":
    main()
