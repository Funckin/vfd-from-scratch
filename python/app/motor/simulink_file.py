"""
Reads the blocks and wires from a Simulink file. No drawing happens here.

A .slx file is a zip file, and the model inside it is written as XML.
Positions are in pixels, the same as in the Simulink window.
"""

import re
import zipfile
from dataclasses import dataclass
from xml.etree import ElementTree

MODEL_INSIDE = "simulink/systems/system_root.xml"
GRID = 5        # Simulink places the ends of the wires on this grid


@dataclass(frozen=True)
class Block:
    number: str
    type: str           # Gain, Sum, Integrator and so on
    name: str
    box: tuple          # left, top, right, bottom
    values: dict        # everything that is set in the block

    @property
    def inputs(self):
        return 2 if self.type == "Sum" else 1


@dataclass(frozen=True)
class Model:
    blocks: list
    wires: list         # each wire is a list of points, and ends at the input of a block
    junctions: list     # where a wire splits


def _numbers(text):
    return [float(number) for number in re.findall(r"-?\d+(?:\.\d+)?", text or "")]


def _values(element):
    return {p.get("Name"): p.text for p in element.iter("P")}


def _block(element):
    values = _values(element)
    kind = element.get("BlockType")
    if kind == "Reference":         # a block from the library, such as Ramp
        kind = values["SourceType"]
    return Block(element.get("SID"), kind, element.get("Name"), tuple(_numbers(values["Position"])), values)


def _on_grid(y):
    return GRID * round(y / GRID)


def output_point(block):
    _, top, right, bottom = block.box
    return right, _on_grid((top + bottom) / 2)


def input_point(block, number):
    """The inputs are spread evenly along the left side."""
    left, top, _, bottom = block.box
    return left, _on_grid(top + (bottom - top) * (2 * number - 1) / (2 * block.inputs))


def _paths(element, start, blocks):
    """All the ways from the start of a line to a block. A line can split into branches."""
    path = list(start)
    points = _numbers(element.findtext("P[@Name='Points']"))
    for dx, dy in zip(points[::2], points[1::2]):       # each point is given from the one before
        path.append((path[-1][0] + dx, path[-1][1] + dy))
    goal = element.findtext("P[@Name='Dst']")
    if goal is None:
        return [found for branch in element.findall("Branch") for found in _paths(branch, path, blocks)]
    number, port = goal.split("#in:")
    end = input_point(blocks[number], int(port))
    if len(path) > 2:
        path.append((path[-1][0], end[1]))              # the last corner
    return [_without_extra_points(_without_extra_points(path + [end]))]


def _without_extra_points(path):
    """Keep only the corners and the two ends."""
    corners = path[:1]
    for point, after in zip(path[1:], path[2:] + [None]):
        before = corners[-1]
        straight = after and (before[0] == point[0] == after[0] or before[1] == point[1] == after[1])
        if point != before and not straight:
            corners.append(point)
    return corners


def _crosses(point, path):
    """True if the path goes through the point, but does not end there."""
    x, y = point
    return point not in (path[0], path[-1]) and any(
        min(x1, x2) <= x <= max(x1, x2) and min(y1, y2) <= y <= max(y1, y2)
        for (x1, y1), (x2, y2) in zip(path, path[1:]))


def read_model(file):
    with zipfile.ZipFile(file) as opened:
        root = ElementTree.fromstring(opened.read(MODEL_INSIDE))
    blocks = {block.number: block for block in map(_block, root.findall("Block"))}
    wires, junctions = [], []
    for line in root.findall("Line"):
        x, y = output_point(blocks[line.findtext("P[@Name='Src']").split("#")[0]])
        paths = _paths(line, [(x, y), (x + GRID, y)], blocks)
        wires += paths
        junctions += [path[1] for path in paths for other in paths if path is not other
                      and len(path) > 2 and _crosses(path[1], other)]
    return Model(list(blocks.values()), wires, junctions)
