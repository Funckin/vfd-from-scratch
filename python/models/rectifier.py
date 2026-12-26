"""
Rectifier model: half-wave, single-phase bridge and six-pulse.

The same physics as in halfwave.py, bridge.py and sixpulse.py, but written as
one function that takes the settings as input, so that the app can use it.
"""

from dataclasses import dataclass

import numpy as np

V_PEAK = 325.0      # V, peak of one phase (230 V RMS)
FREQ = 50.0         # Hz
R_GRID = 0.5        # ohm, grid impedance per phase
V_DIODE = 0.85      # V, voltage drop over one conducting diode

PERIOD = 1 / FREQ   # s, one grid period (20 ms)
STEPS = 4000        # time steps per grid period (5 us each)
MAX_PERIODS = 500   # stop here if the circuit has not settled

CIRCUITS = {
    "halfwave": "Half-wave (1 diode)",
    "bridge": "Single-phase bridge (4 diodes)",
    "sixpulse": "Six-pulse (6 diodes)",
}

# The values we have simulated in LTspice. The app only offers these.
# After checking a new value in LTspice, add it here.
ANALYSED_CAPACITORS = [100, 470, 1000, 4700]    # uF
ANALYSED_LOADS = [100]                          # ohm

RIPPLE_LIMIT = 5.0      # percent, our design target


@dataclass(frozen=True)
class RectifierSettings:
    circuit: str        # a key in CIRCUITS
    c_uf: float         # uF, smoothing capacitor
    r_load: float       # ohm, load


MY_DESIGN = RectifierSettings("sixpulse", 470, 100)


@dataclass(frozen=True)
class RectifierResult:
    settings: RectifierSettings
    time_ms: np.ndarray     # one grid period
    v_out: np.ndarray       # V
    i_d1: np.ndarray        # A, current in diode D1
    settled: bool           # False if MAX_PERIODS was reached

    @property
    def average(self):
        return self.v_out.mean()

    @property
    def ripple(self):
        return self.v_out.max() - self.v_out.min()

    @property
    def ripple_percent(self):
        return 100 * self.ripple / self.average

    @property
    def diode_peak(self):
        return self.i_d1.max()


def _phase(t, shift_deg=0.0):
    return V_PEAK * np.sin(2 * np.pi * FREQ * t + np.radians(shift_deg))


def _single_phase_period(v, v_source, in_d1, c, r_load, dt):
    """One period of the half-wave rectifier or the bridge."""
    v_out, i_d1 = [], []
    for source, d1 in zip(v_source, in_d1):
        # Diodes only conduct forward, so the current is never negative
        i = max(0.0, (source - v) / R_GRID)
        v_out.append(v)
        i_d1.append(i if d1 else 0.0)
        v += dt * (i - v / r_load) / c
    return v, v_out, i_d1


def _six_pulse_period(v, high, middle, low, a_is, c, r_load, dt):
    """One period of the six-pulse rectifier."""
    v_out, i_d1 = [], []
    for hi, mid, lo, a in zip(high, middle, low, a_is):
        # Normally the current flows from the highest phase to the lowest
        i = i_hi = max(0.0, (hi - lo - 2 * V_DIODE - v) / (2 * R_GRID))
        i_mid = 0.0
        if i > 0:
            drop = i * R_GRID
            if mid > hi - drop:
                # The middle phase is high enough to share the upper current
                minus = -(2 * v + V_DIODE) / 3      # voltage of the DC minus
                i_hi = (hi - minus - v - V_DIODE) / R_GRID
                i_mid = (mid - minus - v - V_DIODE) / R_GRID
                i = i_hi + i_mid
            elif mid < lo + drop:
                # The middle phase is low enough to share the return current
                minus = (V_DIODE - v) / 3
                i = i_hi = (hi - minus - v - V_DIODE) / R_GRID
        v_out.append(v)
        i_d1.append(i_hi if a == 0 else i_mid if a == 1 else 0.0)
        v += dt * (i - v / r_load) / c
    return v, v_out, i_d1


def simulate(settings):
    """Simulate period by period until the circuit repeats itself."""
    if settings.circuit not in CIRCUITS:
        raise ValueError(f"Unknown circuit: {settings.circuit}")
    if settings.c_uf <= 0 or settings.r_load <= 0:
        raise ValueError("The capacitor and the load must be larger than zero")

    dt = PERIOD / STEPS
    t = np.arange(STEPS) * dt
    c = settings.c_uf * 1e-6
    a = _phase(t)

    if settings.circuit == "sixpulse":
        phases = np.array([a, _phase(t, -120), _phase(t, 120)])
        low, middle, high = np.sort(phases, axis=0)
        # Is phase a the highest (0), the middle (1) or the lowest (2)?
        a_is = np.where(a == high, 0, np.where(a == middle, 1, 2))
        run = _six_pulse_period
        inputs = [x.tolist() for x in (high, middle, low, a_is)]
    else:
        run = _single_phase_period
        if settings.circuit == "halfwave":
            v_source, in_d1 = a - V_DIODE, np.ones(STEPS, dtype=bool)
        else:
            v_source, in_d1 = np.abs(a) - 2 * V_DIODE, a > 0
        inputs = [v_source.tolist(), in_d1.tolist()]

    v = 0.0
    settled = False
    for _ in range(MAX_PERIODS):
        v_start = v
        v, v_out, i_d1 = run(v, *inputs, c, settings.r_load, dt)
        if abs(v - v_start) < 1e-3:
            settled = True
            break
    return RectifierResult(settings, t * 1e3, np.array(v_out), np.array(i_d1), settled)
