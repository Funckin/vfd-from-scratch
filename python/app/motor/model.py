"""The texts for the Simulink model. The blocks and wires themselves come from the Simulink file."""

import re
from pathlib import Path

MODEL_FOLDER = Path(__file__).resolve().parents[3] / "3-motor"


def symbol_text(block):
    """What is written inside a block."""
    if block.name == "Acceleration":
        return "1/J"
    if block.type == "Gain":
        text = block.values["Gain"].replace("pi", "π").replace("*", "")
        if re.fullmatch(r"\d+\.\d+", text):
            text = f"{float(text):.2f}"
        return text
    return "MATLAB" if block.type == "ToWorkspace" else ""


def value_text(block, settings):
    """The most important value of a block, written below its name."""
    values = block.values
    if block.type == "Ramp":
        return f"{values['slope']} Hz/s"
    if block.type == "Saturate":
        return f"max {values['UpperLimit']} Hz"
    if block.type == "Step":
        return f"{settings.load:g} Nm at {values['Time']} s" if settings.load else "0 Nm"
    if block.name == "Acceleration":
        return f"J = {values['Gain'].split('/')[1]}"
    return ""
