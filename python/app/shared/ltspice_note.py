"""The small text below each number, with the same value from LTspice or Simulink."""

from models.ltspice_results import find_result


def ltspice_note(settings, results, name, unit, decimals=1, program="LTspice"):
    simulated = find_result(settings, results)
    if not simulated:
        return f"Not simulated in {program}"
    return f"{program}: {simulated.values[name]:.{decimals}f} {unit}"
