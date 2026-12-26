"""Reads the results that were simulated in LTspice."""

import csv
from dataclasses import dataclass
from pathlib import Path

from models import inverter, rectifier

PROJECT = Path(__file__).resolve().parents[2]
RECTIFIER_DATA = PROJECT / "1-rectifier" / "data"
INVERTER_DATA = PROJECT / "2-inverter" / "data"
LOAD_USED = 100     # ohm, the load in all the rectifier simulations


@dataclass(frozen=True)
class LtspiceResult:
    settings: object    # RectifierSettings or InverterSettings
    values: dict        # the key numbers, with the same names as in the models


def _read(file):
    with open(file, newline="", encoding="utf-8") as opened:
        return list(csv.DictReader(opened))


def load_rectifier_results(folder=RECTIFIER_DATA):
    return [LtspiceResult(rectifier.RectifierSettings(row["circuit"], int(row["C_uF"]), LOAD_USED),
                          {"average": float(row["Vavg_V"]), "ripple": float(row["Vripple_V"]),
                           "ripple_percent": float(row["Ripple_pct"]), "diode_peak": float(row["Ipeak_A"])})
            for row in _read(folder / "results.csv")]


def load_inverter_results(folder=INVERTER_DATA):
    fixed = [LtspiceResult(inverter.InverterSettings("halfbridge", inverter.F_FIXED, float(row["duty"])),
                           {"average_voltage": float(row["Vavg_V"]), "average_current": float(row["Iavg_A"]),
                            "current_ripple": float(row["Iripple_A"])})
             for row in _read(folder / "halfbridge_results.csv")]
    sine = [LtspiceResult(inverter.InverterSettings("halfbridge_sine", inverter.F_FIXED),
                          {"voltage_amplitude": float(row["V1_V"]), "average_voltage": float(row["Vavg_V"]),
                           "current_amplitude": float(row["I1_A"])})
            for row in _read(folder / "halfbridge_sine_results.csv")]
    three_phase = [LtspiceResult(inverter.InverterSettings("threephase", int(row["fsw_Hz"])),
                                 {"thd": float(row["THD_pct"]), "current_amplitude": float(row["I1_A"]),
                                  "voltage_amplitude": float(row["Vab1_V"])})
                   for row in _read(folder / "threephase_results.csv")]
    return fixed + sine + three_phase


def load_or_empty(load):
    """The app also works without the LTspice files, just without the comparison."""
    try:
        return load()
    except (OSError, KeyError, ValueError):
        return []


def find_result(settings, results):
    """The LTspice result for exactly these settings, or None if there is none."""
    return next((result for result in results if result.settings == settings), None)
