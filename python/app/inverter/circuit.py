"""The texts for the inverter circuits. The drawing itself comes from the LTspice file."""

from pathlib import Path

LTSPICE_FOLDER = Path(__file__).resolve().parents[3] / "2-inverter" / "ltspice"
FIXED_DUTY_SIGNALS = {"V2": "Top switch", "V3": "Bottom switch"}


def value_text(part, settings):
    """Write the values with units, and say what each control signal is."""
    value = part.value
    if part.type == "res":
        return f"{value} Ω"
    if part.type == "ind":
        return f"{value.rstrip('m')} mH"
    if part.type != "voltage":
        return ""
    if part.name == "V1":
        return f"{value} V"
    if settings.circuit == "halfbridge":
        on = settings.duty if part.name == "V2" else 1 - settings.duty
        return f"{FIXED_DUTY_SIGNALS[part.name]}\non {100 * on:.0f} %"
    if value.startswith("PULSE"):
        return f"Triangle\n{settings.f_switch / 1000:g} kHz"
    phase = value.rstrip(")").split()[-1] if settings.circuit == "threephase" else "0"
    return f"Sine, 25 Hz\n{phase}°".replace("-", "−")
