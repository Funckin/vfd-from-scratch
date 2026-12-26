"""
The inverter graphs for the README, one for each step.

Uses the simulations from halfbridge.py, halfbridge_sine.py and threephase.py.
Pictures that stand next to each other are the same size.
"""

import matplotlib.pyplot as plt
import numpy as np

import halfbridge
import halfbridge_sine
import threephase
from threephase import COLORS, F_OUT, HERE, V_DC, amplitude, style

STEP_SIZE = (10, 8)         # inches, the same as the rectifier graphs
PAIR_SIZE = (10, 5.4)
LIGHT_BLUE, DARK_BLUE = "#9dc8f7", "#0f4a96"


def save(fig, name):
    fig.savefig(HERE / "figures" / f"{name}.png", dpi=160)


def slow_part(signal, t):
    """The average and the 25 Hz part of a signal, without the fast switching."""
    w = 2 * np.pi * F_OUT * t
    return signal.mean() + 2 * np.mean(signal * np.sin(w)) * np.sin(w) + 2 * np.mean(signal * np.cos(w)) * np.cos(w)


def pwm_principle():
    """How the control sine becomes pulses. The triangle is slow, so that the pulses can be seen."""
    t = np.linspace(0, 1 / F_OUT, 20001)
    sine = 0.5 + 0.5 * threephase.M * np.sin(2 * np.pi * F_OUT * t)
    triangle = threephase.triangle(t, 500)
    fig, (ax_control, ax_v) = plt.subplots(2, 1, figsize=PAIR_SIZE, sharex=True)
    ax_control.plot(t * 1e3, triangle, color="#a9b0ba", lw=1.3, label="Triangle")
    ax_control.plot(t * 1e3, sine, color=COLORS[1], lw=2.2, label="Control sine")
    ax_control.set(xlim=(0, 40), ylim=(-0.05, 1.4), yticks=[0, 1])
    ax_control.set_title("The control signals", loc="left")
    ax_control.legend(ncol=2, loc="upper right", frameon=False)
    ax_v.plot(t * 1e3, np.where(sine > triangle, V_DC, 0), color=COLORS[0], lw=1.5)
    ax_v.set(ylim=(-40, 600), yticks=[0, V_DC], xlabel="Time (ms)", ylabel="Voltage (V)")
    ax_v.set_title("The output: 542 V when the sine is above the triangle, otherwise 0 V", loc="left")
    for ax in (ax_control, ax_v):
        style(ax)
    fig.tight_layout()
    save(fig, "readme_pwm")


def step_1():
    """Half-bridge with a fixed duty cycle."""
    t = (np.arange(round(halfbridge.T_END / halfbridge.DT)) + 0.5) * halfbridge.DT
    keep = t >= halfbridge.T_MEASURE
    t_ms = (t[keep] - halfbridge.T_MEASURE) * 1e3
    fig, axes = plt.subplots(4, 1, figsize=STEP_SIZE, sharex=True, height_ratios=[1, 1, 1, 3.2])
    for duty, color, ax in zip((0.1, 0.5, 0.9), (COLORS[0], COLORS[2], COLORS[4]), axes):
        v = halfbridge.output_voltage(t, duty)
        i = halfbridge.load_current(v)[keep]
        v = v[keep]
        ax.plot(t_ms, v, color=color, lw=1.8)
        ax.axhline(v.mean(), color="#444", ls="--", lw=1.2)
        ax.set(xlim=(0, 1), ylim=(-40, 600), yticks=[0, V_DC])
        ax.set_title(f"Voltage, duty cycle {duty}: average {v.mean():.0f} V (dashed)", loc="left", fontsize=11)
        axes[3].plot(t_ms, i, color=color, lw=2, label=f"Duty cycle {duty}")
    axes[1].set_ylabel("Voltage (V)")
    axes[3].set(ylim=(0, 32), xlabel="Time (ms)", ylabel="Current (A)")
    axes[3].set_title("Current in the load", loc="left", fontsize=11)
    axes[3].legend(ncol=3, loc="upper right", frameon=False)
    for ax in axes:
        style(ax)
    fig.tight_layout()
    save(fig, "readme_step1")


def step_2():
    """Half-bridge with sine PWM."""
    t = (np.arange(round(halfbridge_sine.T_END / halfbridge_sine.DT)) + 0.5) * halfbridge_sine.DT
    duty = 0.5 + 0.5 * halfbridge_sine.M * np.sin(2 * np.pi * F_OUT * t)
    v = np.where(duty > halfbridge_sine.triangle(t, halfbridge_sine.F_SWITCH), V_DC, 0.0)
    i = halfbridge_sine.load_current(v)
    keep = (t >= halfbridge_sine.T_MEASURE) & (t < halfbridge_sine.T_MEASURE + 1 / F_OUT)
    t, v, i = t[keep], v[keep], i[keep]
    t_ms = (t - halfbridge_sine.T_MEASURE) * 1e3
    fig, (ax_v, ax_i) = plt.subplots(2, 1, figsize=STEP_SIZE)
    ax_v.plot(t_ms, v, color=LIGHT_BLUE, lw=0.6, label="Voltage pulses")
    ax_v.plot(t_ms, slow_part(v, t), color=DARK_BLUE, lw=2.2, label="Average of the pulses")
    ax_v.set(xlim=(0, 40), ylim=(-40, 700), yticks=[0, V_DC / 2, V_DC], xlabel="Time (ms)", ylabel="Voltage (V)")
    ax_v.set_title("Output voltage", loc="left")
    ax_v.legend(ncol=2, loc="upper right", frameon=False)
    ax_i.plot(t_ms, i, color=COLORS[0], lw=1.3, label="Current")
    ax_i.axhline(i.mean(), color="#444", ls="--", lw=1.2, label="Average")
    ax_i.set(xlim=(0, 40), ylim=(0, 32), xlabel="Time (ms)", ylabel="Current (A)")
    ax_i.set_title("Current in the load", loc="left")
    ax_i.legend(ncol=2, loc="upper right", frameon=False)
    for ax in (ax_v, ax_i):
        style(ax)
    fig.tight_layout()
    save(fig, "readme_step2")


def step_3():
    """Three-phase inverter: the voltage and the currents as two pictures."""
    t, v, i = threephase.simulate(threephase.F_SHOWN)
    t_ms = (t - threephase.T_MEASURE) * 1e3
    v_ab = v[0] - v[1]
    fig, ax = plt.subplots(figsize=PAIR_SIZE)
    ax.plot(t_ms, v_ab, color=LIGHT_BLUE, lw=0.6, label="Voltage pulses")
    ax.plot(t_ms, slow_part(v_ab, t), color=DARK_BLUE, lw=2.2, label=f"Average, amplitude {amplitude(v_ab, t):.0f} V")
    ax.set(xlim=(0, 40), ylim=(-600, 760), yticks=[-V_DC, 0, V_DC], xlabel="Time (ms)", ylabel="Voltage (V)")
    ax.legend(ncol=2, loc="upper right", frameon=False)
    style(ax)
    fig.tight_layout()
    save(fig, "readme_step3_voltage")

    fig, ax = plt.subplots(figsize=PAIR_SIZE)
    for current, name, color in zip(i, "ABC", COLORS):
        ax.plot(t_ms, current, color=color, lw=1.5, label=f"Phase {name}")
    ax.set(xlim=(0, 40), ylim=(-13, 16), xlabel="Time (ms)", ylabel="Current (A)")
    ax.legend(ncol=3, loc="upper right", frameon=False)
    style(ax)
    fig.tight_layout()
    save(fig, "readme_step3_current")


def switching_frequency():
    thd, turn_ons = [], []
    for f_switch in threephase.F_SWITCH:
        t, v, i = threephase.simulate(f_switch)
        thd.append(threephase.thd_percent(i[0], t))
        turn_ons.append(np.sum(np.diff(v[0]) > 0) / (t[-1] - t[0]))
    labels = [f"{f / 1000:g}" for f in threephase.F_SWITCH]
    for name, values, ylabel, text in (("thd", thd, "THD (%)", "{:.1f}%"),
                                       ("turn_ons", turn_ons, "Turn-ons per second", "{:.0f}")):
        fig, ax = plt.subplots(figsize=PAIR_SIZE)
        colors = [COLORS[0] if f == threephase.F_SHOWN else "#c3cad3" for f in threephase.F_SWITCH]
        bars = ax.bar(labels, values, color=colors, width=0.6)
        ax.bar_label(bars, labels=[text.format(value) for value in values], padding=3)
        if name == "thd":
            ax.axhline(5, color="#444", ls="--", lw=1.2)
            ax.text(4.45, 5.3, "5% target", ha="right", color="#444")
        ax.set(xlabel="Switching frequency (kHz)", ylabel=ylabel)
        ax.margins(y=0.12)
        style(ax)
        ax.grid(axis="x", visible=False)
        fig.tight_layout()
        save(fig, f"readme_{name}")


def main():
    for make in (pwm_principle, step_1, step_2, step_3, switching_frequency):
        make()
        plt.close("all")
    print("Saved the README graphs in", HERE / "figures")


if __name__ == "__main__":
    main()
