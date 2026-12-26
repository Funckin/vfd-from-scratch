"""
Inverter model: half-bridge with fixed duty cycle, half-bridge with sine PWM,
and the three-phase inverter.

It includes the dead time and the switch resistance from the LTspice circuits.
"""

from dataclasses import dataclass

import numpy as np

V_DC = 542.0            # V, from the rectifier
L_LOAD = 10e-3          # H, coil in the load
R_LOAD = 20.0           # ohm, resistance in the load
R_SWITCH = 0.01         # ohm, a switch that is on
DEAD_TIME = 100e-9      # s, both switches are off for this long at every change
F_OUT = 25.0            # Hz, the sine
M = 0.8                 # height of the sine, 0 to 1
F_FIXED = 5000          # Hz, switching frequency of the two half-bridge circuits

DT = 1e-6               # s, time step
WARM_UP = 5e-3          # s, simulated first, so that the current has settled

CIRCUITS = {
    "halfbridge": "Half-bridge, fixed duty cycle",
    "halfbridge_sine": "Half-bridge, sine PWM",
    "threephase": "Three-phase, sine PWM",
}

# The values we have simulated in LTspice. The app only offers these.
ANALYSED_DUTY_CYCLES = [0.1, 0.3, 0.5, 0.7, 0.9]
ANALYSED_FREQUENCIES = [1000, 2000, 4000, 8000, 16000]      # Hz, three-phase only

THD_LIMIT = 5.0         # percent, our design target


@dataclass(frozen=True)
class InverterSettings:
    circuit: str                # a key in CIRCUITS
    f_switch: int               # Hz
    duty: float | None = None   # only used by the fixed duty cycle


MY_DESIGN = InverterSettings("threephase", 4000)


@dataclass(frozen=True)
class InverterResult:
    settings: InverterSettings
    time_ms: np.ndarray
    voltage: np.ndarray         # V, the switched output voltage
    wanted: np.ndarray          # V, its average or its 25 Hz part
    currents: tuple             # A, one array for each phase
    values: dict                # the key numbers, by name


def _step_times(length):
    """The start of every time step, from the warm-up until the end."""
    return np.arange(-round(WARM_UP / DT), round(length / DT)) * DT


def _load_current(voltage):
    """Coil: L * di/dt = voltage - R * current."""
    resistance = R_LOAD + R_SWITCH
    current = []
    i = 0.0
    for v in voltage.tolist():
        current.append(i)
        i += DT * (v - resistance * i) / L_LOAD
    return np.array(current)


def _share_on(margin):
    """How much of each step the top switch is on. It is on while margin > 0."""
    start, end = margin[:-1], margin[1:]
    high = np.maximum(start, 0) + np.maximum(end, 0)
    return high / np.maximum(np.abs(start) + np.abs(end), 1e-12)


def _triangle(t, f_switch):
    return 1 - np.abs(2 * ((t * f_switch) % 1.0) - 1)


def _amplitude(signal, t):
    """The 25 Hz part of a signal: its amplitude and the sine itself."""
    w = 2 * np.pi * F_OUT * t
    a, b = 2 * np.mean(signal * np.sin(w)), 2 * np.mean(signal * np.cos(w))
    return np.hypot(a, b), a * np.sin(w) + b * np.cos(w)


def _thd_percent(current, amplitude):
    """Everything in the current that is not the wanted sine, in percent of it."""
    wanted = amplitude / np.sqrt(2)
    rest = np.mean(current**2) - np.mean(current)**2 - wanted**2
    return 100 * np.sqrt(max(rest, 0.0)) / wanted


def _fixed_duty(settings):
    period = 1 / settings.f_switch
    t = _step_times(10 * period)
    # The LTspice pulses start one dead time late, and stop just before the bottom switch turns on
    on_from, on_until = 1.05 * DEAD_TIME, settings.duty * period - 1.05 * DEAD_TIME
    steps = round(period / DT)
    start = np.arange(-round(WARM_UP / DT), len(t) - round(WARM_UP / DT)) % steps * DT     # place in the cycle
    share = np.clip(np.minimum(start + DT, on_until) - np.maximum(start, on_from), 0, DT) / DT
    keep = t >= -DT / 2
    current = _load_current(share * V_DC)[keep]
    voltage = share[keep] * V_DC - R_SWITCH * current
    values = {"average_voltage": voltage.mean(), "average_current": current.mean(),
              "current_ripple": current.max() - current.min()}
    return InverterResult(settings, t[keep] * 1e3, voltage, np.full(keep.sum(), voltage.mean()), (current,), values)


def _sine_pwm(settings, shifts):
    """One half-bridge for each shift. Three of them share a floating star point."""
    t = _step_times(1 / F_OUT)
    edges = np.append(t, t[-1] + DT)
    triangle = _triangle(edges, settings.f_switch)
    margins = [0.5 + 0.5 * M * np.sin(2 * np.pi * F_OUT * edges + np.radians(shift)) - triangle for shift in shifts]

    def currents_for(outputs):
        star = np.mean(outputs, axis=0) if len(outputs) == 3 else 0.0
        return [_load_current(output - star) for output in outputs]

    # During the dead time, the direction of the current decides the output.
    # So first find the currents without it, and then include it.
    currents = currents_for([_share_on(margin) * V_DC for margin in margins])
    delay = DEAD_TIME * settings.f_switch
    outputs = []
    for margin, current in zip(margins, currents):
        direction = np.sign(np.append(current, current[-1]))
        outputs.append(_share_on(margin - delay * direction) * V_DC)
    currents = currents_for(outputs)
    keep = t >= -DT / 2
    outputs = [output[keep] - R_SWITCH * current[keep] for output, current in zip(outputs, currents)]
    return t[keep], outputs, tuple(current[keep] for current in currents)


def _half_bridge_sine(settings):
    t, (voltage,), currents = _sine_pwm(settings, [0])
    voltage_amplitude, sine = _amplitude(voltage, t)
    values = {"voltage_amplitude": voltage_amplitude, "average_voltage": voltage.mean(),
              "current_amplitude": _amplitude(currents[0], t)[0]}
    return InverterResult(settings, t * 1e3, voltage, voltage.mean() + sine, currents, values)


def _three_phase(settings):
    t, outputs, currents = _sine_pwm(settings, [0, -120, 120])
    voltage = outputs[0] - outputs[1]
    voltage_amplitude, sine = _amplitude(voltage, t)
    current_amplitude = _amplitude(currents[0], t)[0]
    values = {"thd": _thd_percent(currents[0], current_amplitude), "current_amplitude": current_amplitude,
              "voltage_amplitude": voltage_amplitude}
    return InverterResult(settings, t * 1e3, voltage, sine, currents, values)


def simulate(settings):
    models = {"halfbridge": _fixed_duty, "halfbridge_sine": _half_bridge_sine, "threephase": _three_phase}
    if settings.circuit not in models:
        raise ValueError(f"Unknown circuit: {settings.circuit}")
    return models[settings.circuit](settings)


def by_hand(settings):
    """The voltage we expect without simulating: the average, or the amplitude of the sine."""
    if settings.circuit == "halfbridge":
        return settings.duty * V_DC
    amplitude = M * V_DC / 2
    return amplitude * np.sqrt(3) if settings.circuit == "threephase" else amplitude
