"""Reads the wires, labels and parts from an LTspice file (.asc)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Part:
    type: str       # LTspice's name of the symbol, for example "res"
    x: int
    y: int
    turn: int       # degrees clockwise
    name: str = ""
    value: str = ""


@dataclass(frozen=True)
class Label:
    x: int
    y: int
    name: str       # "0" is ground


@dataclass
class Circuit:
    wires: list     # ((x1, y1), (x2, y2)) on LTspice's grid, where y points down
    labels: list
    parts: list


def read_circuit(path):
    wires, labels, symbols = [], [], []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        word, *rest = line.split() or [""]
        if word == "WIRE":
            x1, y1, x2, y2 = (int(number) for number in rest[:4])
            wires.append(((x1, y1), (x2, y2)))
        elif word == "FLAG":
            labels.append(Label(int(rest[0]), int(rest[1]), rest[2]))
        elif word == "SYMBOL":
            symbols.append({"type": rest[0], "x": int(rest[1]), "y": int(rest[2]),
                            "turn": int(rest[3].removeprefix("R"))})
        elif word == "SYMATTR" and rest[0] == "InstName":
            symbols[-1]["name"] = rest[1]
        elif word == "SYMATTR" and rest[0] == "Value":
            symbols[-1]["value"] = " ".join(rest[1:])
    return Circuit(wires, labels, [Part(**symbol) for symbol in symbols])
