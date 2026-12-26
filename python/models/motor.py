"""
The simple motor model: the more the rotor lags behind the field, the harder it is pulled.

The same formulas as in the Simulink model simple_motor.slx, so that the app works without MATLAB.
"""

from dataclasses import dataclass

import numpy as np

F_END = 25.0        # Hz, the frequency from the inverter
T_RAMP = 1.0        # s, the time to reach F_END
T_LOAD = 2.0        # s, when the load comes on
T_END = 3.0         # s, simulated time
J = 0.0131          # kg m^2, inertia of the motor
POLE_PAIRS = 2
RPM = 30 / np.pi    # from rad/s to revolutions per minute

# K from the nameplate: 4 kW and 1430 rpm at 50 Hz
W_RATED = 1430 / RPM                                            # rad/s
K = (4000 / W_RATED) / (2 * np.pi * 50 / POLE_PAIRS - W_RATED)  # Nm per rad/s

DT = 5e-5           # s, time step

# The loads we have simulated in Simulink. The app only offers these.
# After running a new load in Simulink, add it here and in 3-motor/data/results.csv.
ANALYSED_LOADS = [0, 10]    # Nm


@dataclass(frozen=True)
class MotorSettings:
    load: float                     # Nm, the load after T_LOAD
    circuit: str = "simple_motor"   # the name of the Simulink file


MY_DESIGN = MotorSettings(10)


@dataclass(frozen=True)
class MotorResult:
    settings: MotorSettings
    time: np.ndarray        # s
    frequency: np.ndarray   # Hz
    field: np.ndarray       # rpm, speed of the magnetic field
    speed: np.ndarray       # rpm, speed of the motor
    torque: np.ndarray      # Nm, the pull from the field
    load: np.ndarray        # Nm

    @property
    def values(self):
        """The key numbers when the speed has settled."""
        return {"speed": self.speed[-1], "lag": self.field[-1] - self.speed[-1], "torque": self.torque[-1]}


def by_hand(settings):
    """The speed in rpm where the pull is as strong as the load."""
    return 60 * F_END / POLE_PAIRS - settings.load / K * RPM


def simulate(settings):
    time = np.arange(round(T_END / DT) + 1) * DT
    frequency = np.minimum(F_END * time / T_RAMP, F_END)
    field = 2 * np.pi / POLE_PAIRS * frequency          # rad/s
    load = np.where(time >= T_LOAD, float(settings.load), 0.0)
    speed = np.zeros(len(time))                         # rad/s
    w = 0.0
    for n in range(len(time) - 1):
        w += DT * (K * (field[n] - w) - load[n]) / J    # acceleration = (torque - load) / J
        speed[n + 1] = w
    return MotorResult(settings, time, frequency, field * RPM, speed * RPM, K * (field - speed), load)
