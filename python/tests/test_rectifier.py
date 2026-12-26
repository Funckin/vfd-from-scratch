"""
Checks the rectifier model against the LTspice results.
Run with: python tests/test_rectifier.py
"""

import csv
import sys
from pathlib import Path

PYTHON_FOLDER = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PYTHON_FOLDER))

from models.rectifier import (ANALYSED_CAPACITORS, ANALYSED_LOADS, CIRCUITS,  # noqa: E402
                              RectifierSettings, simulate)

LTSPICE = PYTHON_FOLDER.parent / "1-rectifier" / "data" / "results.csv"


def test_matches_ltspice():
    """Ripple, average voltage and diode peak must be within 0.5 % of LTspice."""
    with open(LTSPICE, newline="") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 12
    for row in rows:
        result = simulate(RectifierSettings(row["circuit"], float(row["C_uF"]), 100))
        assert result.settled
        for value, column in [(result.ripple_percent, "Ripple_pct"),
                              (result.average, "Vavg_V"), (result.diode_peak, "Ipeak_A")]:
            expected = float(row[column])
            assert abs(value / expected - 1) < 0.005, (row["circuit"], row["C_uF"], column, value, expected)


def test_app_only_offers_analysed_values():
    """Every combination in the app must exist in the LTspice results (made with 100 ohm)."""
    with open(LTSPICE, newline="") as file:
        analysed = {(row["circuit"], int(row["C_uF"])) for row in csv.DictReader(file)}
    assert analysed == {(circuit, c) for circuit in CIRCUITS for c in ANALYSED_CAPACITORS}
    assert ANALYSED_LOADS == [100]


def test_bigger_capacitor_gives_less_ripple():
    for circuit in ("halfwave", "bridge", "sixpulse"):
        ripples = [simulate(RectifierSettings(circuit, c, 100)).ripple for c in (100, 470, 1000, 4700)]
        assert ripples == sorted(ripples, reverse=True)


def test_current_balance():
    """Over one period, the diodes deliver exactly what the load uses."""
    for circuit, diodes in (("halfwave", 1), ("bridge", 2), ("sixpulse", 3)):
        for load in (20, 100, 500):
            result = simulate(RectifierSettings(circuit, 470, load))
            assert abs(diodes * result.i_d1.mean() / (result.average / load) - 1) < 0.01


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("OK  ", name)
