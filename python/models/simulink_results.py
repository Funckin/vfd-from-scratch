"""Reads the results that were simulated in Simulink."""

import csv
from dataclasses import dataclass
from pathlib import Path

from models.motor import MotorSettings

MOTOR_DATA = Path(__file__).resolve().parents[2] / "3-motor" / "data"


@dataclass(frozen=True)
class SimulinkResult:
    settings: MotorSettings
    values: dict        # the key numbers, with the same names as in the model


def load_motor_results(folder=MOTOR_DATA):
    with open(folder / "results.csv", newline="", encoding="utf-8") as file:
        return [SimulinkResult(MotorSettings(int(row["load_Nm"])), {"speed": float(row["speed_rpm"])})
                for row in csv.DictReader(file)]
