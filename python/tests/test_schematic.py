"""
Checks that the drawn circuits are connected like the LTspice files and easy to read.
Does not need PyQt6. Run with: python tests/test_schematic.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.inverter import circuit as inverter_circuit  # noqa: E402
from app.rectifier import circuit as rectifier_circuit  # noqa: E402
from app.schematic.geometry import around, body, is_on, leads, pins  # noqa: E402
from app.schematic.layout import make_schematic, space_evenly  # noqa: E402
from app.schematic.reader import read_circuit  # noqa: E402
from models.ltspice_results import load_inverter_results, load_rectifier_results  # noqa: E402

CASES = ([(rectifier_circuit, result.settings) for result in load_rectifier_results()]
         + [(inverter_circuit, result.settings) for result in load_inverter_results()])


def read(source, settings):
    return read_circuit(source.LTSPICE_FOLDER / f"{settings.circuit}.asc")


def draw(source, settings):
    return make_schematic(read(source, settings), lambda part: source.value_text(part, settings),
                          lambda text: 11.5 * len(text))      # about the width of the letters in the app


def connections(circuit):
    """Which pins and labels are connected to each other."""
    nets = [(set(wire), {wire}) for wire in circuit.wires]
    nets += [({pin}, {(part.name, number)}) for part in circuit.parts for number, pin in enumerate(pins(part))]
    nets += [({(label.x, label.y)}, {label.name}) for label in circuit.labels]
    joined = []
    for points, members in nets:
        for other in list(joined):
            wires = [member for member in members | other[1] if isinstance(member[0], tuple)]
            if (points & other[0] or members & other[1]
                    or any(is_on(point, wire) for wire in wires
                           for point in (other[0] if wire in members else points))):
                joined.remove(other)
                points, members = points | other[0], members | other[1]
        joined.append((points, members))
    return {frozenset(member for member in members if not isinstance(member[0], tuple)) for _, members in joined}


def test_connections_are_unchanged():
    for source, settings in CASES:
        circuit = read(source, settings)
        assert connections(space_evenly(circuit)) == connections(circuit), settings


def test_everything_is_drawn():
    for source, settings in CASES:
        circuit, schematic = read(source, settings), draw(source, settings)
        assert sorted(part.name for part in schematic.parts) == sorted(part.name for part in circuit.parts)
        labels = [tag.name for tag in schematic.tags] + [text.lines[0] for text in schematic.texts if not text.part]
        assert sorted(labels + ["0"] * len(schematic.grounds)) == sorted(label.name for label in circuit.labels)


def test_every_pin_is_connected():
    for source, settings in CASES:
        schematic = draw(source, settings)
        labels = schematic.grounds + [(tag.x, tag.y) for tag in schematic.tags]
        all_pins = [pin for part in schematic.parts for pin in pins(part)]
        for pin in all_pins:
            assert (any(is_on(pin, wire) for wire in schematic.wires) or pin in labels
                    or all_pins.count(pin) > 1), (settings, pin)


def test_texts_cover_nothing():
    for source, settings in CASES:
        schematic = draw(source, settings)
        lines = schematic.wires + [lead for part in schematic.parts for lead in leads(part)]
        symbols = [body(part) for part in schematic.parts] + [around(line).grown(1) for line in lines]
        texts = [text.box for text in schematic.texts] + [tag.box for tag in schematic.tags]
        for number, text in enumerate(schematic.texts):
            others = symbols + texts[:number] + texts[number + 1:]
            assert not any(text.box.overlap(other) for other in others), (settings, text)


def test_standing_and_lying_wires_only():
    for source, settings in CASES:
        for (x1, y1), (x2, y2) in draw(source, settings).wires:
            assert x1 == x2 or y1 == y2


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("OK  ", name)
