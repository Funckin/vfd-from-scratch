"""
Checks the motor model against the Simulink results, and that the Simulink file is read correctly.
Does not need PyQt6 or MATLAB. Run with: python tests/test_motor.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.motor.model import MODEL_FOLDER  # noqa: E402
from app.motor.simulink_file import input_point, output_point, read_model  # noqa: E402
from models import motor  # noqa: E402
from models.simulink_results import load_motor_results  # noqa: E402

MODEL = read_model(MODEL_FOLDER / f"{motor.MY_DESIGN.circuit}.slx")
BLOCKS = {block.name: block for block in MODEL.blocks}


def test_matches_simulink():
    """The speed must be the same as in Simulink, with one decimal."""
    for result in load_motor_results():
        assert abs(motor.simulate(result.settings).values["speed"] - result.values["speed"]) < 0.06


def test_matches_hand_calculation():
    for load in motor.ANALYSED_LOADS:
        settings = motor.MotorSettings(load)
        assert abs(motor.simulate(settings).values["speed"] - motor.by_hand(settings)) < 0.01


def test_app_only_offers_analysed_values():
    assert [result.settings.load for result in load_motor_results()] == motor.ANALYSED_LOADS


def test_same_values_as_the_simulink_file():
    assert abs(float(BLOCKS["Torque"].values["Gain"]) - motor.K) < 1e-5
    assert BLOCKS["Acceleration"].values["Gain"] == f"1/{motor.J}"
    assert float(BLOCKS["Stop at end frequency"].values["UpperLimit"]) == motor.F_END
    assert float(BLOCKS["Frequency"].values["slope"]) == motor.F_END / motor.T_RAMP
    assert float(BLOCKS["Load"].values["Time"]) == motor.T_LOAD


def test_every_block_is_connected():
    starts, ends = {wire[0] for wire in MODEL.wires}, [wire[-1] for wire in MODEL.wires]
    for block in MODEL.blocks:
        if block.type not in ("Scope", "ToWorkspace"):
            assert output_point(block) in starts, block.name
        if block.type not in ("Ramp", "Step"):
            assert all(ends.count(input_point(block, n + 1)) == 1 for n in range(block.inputs)), block.name


def test_standing_and_lying_wires_only():
    for wire in MODEL.wires:
        assert all(x1 == x2 or y1 == y2 for (x1, y1), (x2, y2) in zip(wire, wire[1:]))


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("OK  ", name)
