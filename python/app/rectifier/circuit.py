"""The texts for the rectifier circuits. The drawing itself comes from the LTspice file."""

from pathlib import Path

LTSPICE_FOLDER = Path(__file__).resolve().parents[3] / "1-rectifier" / "ltspice"


def value_text(part, settings):
    """Write the values with units. The capacitor and the load follow the settings."""
    if part.type == "voltage":       # SINE(offset peak frequency delay damping phase)
        numbers = part.value.removeprefix("SINE(").rstrip(")").split()
        if len(numbers) > 5:
            return f"{numbers[5]}°".replace("-", "−")
        return f"{numbers[1]} V, {numbers[2]} Hz"
    if part.name == "C1":
        return f"{settings.c_uf:g} µF"
    if part.name == "R2":
        return f"{settings.r_load:g} Ω"
    return f"{part.value} Ω" if part.type == "res" else ""
