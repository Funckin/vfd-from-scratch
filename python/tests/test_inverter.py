"""
Checks the inverter model against the LTspice results.
Run with: python tests/test_inverter.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from models.inverter import (ANALYSED_DUTY_CYCLES, ANALYSED_FREQUENCIES, F_FIXED,  # noqa: E402
                             InverterSettings, by_hand, simulate)
from models.ltspice_results import load_inverter_results  # noqa: E402

RESULTS = load_inverter_results()


def test_matches_ltspice():
    """Every number must be within 1 % of LTspice. THD may instead be within 0.1 percentage points."""
    assert len(RESULTS) == 11
    for expected in RESULTS:
        result = simulate(expected.settings)
        for name, value in expected.values.items():
            difference = abs(result.values[name] - value)
            allowed = max(0.01 * value, 0.1 if name == "thd" else 0)
            assert difference <= allowed, (expected.settings, name, result.values[name], value)


def test_app_only_offers_analysed_values():
    offered = ([InverterSettings("halfbridge", F_FIXED, duty) for duty in ANALYSED_DUTY_CYCLES]
               + [InverterSettings("halfbridge_sine", F_FIXED)]
               + [InverterSettings("threephase", frequency) for frequency in ANALYSED_FREQUENCIES])
    assert offered == [result.settings for result in RESULTS]


def test_matches_hand_calculation():
    """Dead time and switch resistance may only make a small difference."""
    for expected in RESULTS:
        name = "average_voltage" if expected.settings.circuit == "halfbridge" else "voltage_amplitude"
        value = simulate(expected.settings).values[name]
        assert abs(value - by_hand(expected.settings)) < 3      # V


def test_three_phase_currents_sum_to_zero():
    currents = simulate(InverterSettings("threephase", 4000)).currents
    assert abs(sum(currents)).max() < 1e-6


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("OK  ", name)
