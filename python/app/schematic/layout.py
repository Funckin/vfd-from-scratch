"""
Turns an LTspice circuit into a tidy schematic: even spacing, texts that do not
cover anything, and loose groups moved closer when the circuit is very large.

Only positions change here. What is connected to what always stays the same.
"""

from dataclasses import dataclass, field, replace

from app.schematic.geometry import (Box, around, around_boxes, body, directions, is_on, leads, pins)
from app.schematic.reader import Circuit

GRID = 8
LINE_HEIGHT = 23        # of the text
TEXT_SPACE = 8          # between a symbol and its text
SPACE_ABOVE = 6
TAG_HEIGHT, TAG_POINT = 26, 10
GROUP_SPACE = 48
CARD_SHAPE = 1.5        # width / height of the area the circuit is shown in
WORTH_MOVING = 0.8      # groups are only moved if the circuit gets at least 20 % smaller


@dataclass(frozen=True)
class Text:
    lines: tuple
    box: Box
    align: str = "left"     # "left", "center" or "right"
    part: str = ""          # the name of the part, or "" for a label


@dataclass(frozen=True)
class Tag:
    """A label that continues at another tag with the same name."""
    name: str
    x: float
    y: float
    side: str               # where the tag is, seen from the wire
    box: Box


@dataclass
class Schematic:
    wires: list = field(default_factory=list)
    junctions: list = field(default_factory=list)
    grounds: list = field(default_factory=list)
    parts: list = field(default_factory=list)
    texts: list = field(default_factory=list)
    tags: list = field(default_factory=list)

    def box(self):
        boxes = [around(wire) for wire in self.wires] + [body(part) for part in self.parts]
        boxes += [around(pins(part)) for part in self.parts] + [ground_box(x, y) for x, y in self.grounds]
        return around_boxes(boxes + [text.box for text in self.texts] + [tag.box for tag in self.tags])

    def moved(self, dx, dy):
        def move(point):
            return point[0] + dx, point[1] + dy
        return Schematic([(move(a), move(b)) for a, b in self.wires],
                         [move(point) for point in self.junctions], [move(point) for point in self.grounds],
                         [replace(part, x=part.x + dx, y=part.y + dy) for part in self.parts],
                         [replace(text, box=text.box.moved(dx, dy)) for text in self.texts],
                         [replace(tag, x=tag.x + dx, y=tag.y + dy, box=tag.box.moved(dx, dy)) for tag in self.tags])


def ground_box(x, y):
    return Box(x - 14, y, x + 14, y + 23)


def make_schematic(circuit, value_text, text_width):
    """value_text(part) gives the value to write. text_width(text) measures a text."""
    circuit = space_evenly(circuit)
    names = [label.name for label in circuit.labels]
    repeated = {name for name in names if names.count(name) > 1}
    groups = [place_texts(group, repeated, value_text, text_width) for group in split_groups(circuit)]
    groups = arrange(groups)
    return Schematic(*([item for group in groups for item in getattr(group, name)]
                       for name in Schematic.__dataclass_fields__))


# ---------- Even spacing ----------

def space_evenly(circuit):
    """Give parts on a straight wire the same amount of wire on each side."""
    for axis in (0, 1):     # first lying parts, then standing parts
        chains = [chain for chain in find_chains(circuit, axis) if chain]
        wanted = {part: moves[part] for _, moves in chains for part in moves}
        for line, moves in chains:
            # Parts on the same row must stay on the same row
            row_mates = [part for part in circuit.parts if any(on_same_row(part, own, axis) for own in moves)]
            if all(wanted.get(mate) == next(move for own, move in moves.items() if on_same_row(mate, own, axis))
                   for mate in row_mates):
                circuit = move_chain(circuit, line, moves, axis)
    return circuit


def on_same_row(part, other, axis):
    own, others = around(pins(part)), around(pins(other))
    if axis:
        return (own.top + own.bottom == others.top + others.bottom) and not lies(part, 0)
    return own.left + own.right == others.left + others.right and lies(part, 0)


def lies(part, axis):
    """True if the part has two pins, both on a line along this axis."""
    ends = pins(part)
    return len(ends) == 2 and ends[0][1 - axis] == ends[1][1 - axis]


def find_chains(circuit, axis):
    """Find straight lines of wire and parts, and how far each part should move along the line."""
    chains, used = [], set()
    for part in circuit.parts:
        if part in used or not lies(part, axis):
            continue
        members, ends = [part], []
        for step in (-1, 1):
            point = sorted(pins(part), key=lambda pin: pin[axis])[(step + 1) // 2]
            while True:
                next_part = None
                if not is_stop(point, circuit, axis):
                    wire = next((w for w in circuit.wires if point in w and (_other(w, point)[axis] - point[axis]) * step > 0), None)
                    if wire:
                        point = _other(wire, point)
                        continue
                    next_part = next((p for p in circuit.parts if p not in members and lies(p, axis) and point in pins(p)), None)
                if next_part is None:
                    break
                members.append(next_part)
                point = _other(pins(next_part), point)
            ends.append(point)
        used.update(members)
        members.sort(key=lambda member: min(pin[axis] for pin in pins(member)))
        lengths = [abs(pins(member)[0][axis] - pins(member)[1][axis]) for member in members]
        gap = (ends[1][axis] - ends[0][axis] - sum(lengths)) / (len(members) + 1)
        moves, position = {}, ends[0][axis]
        for member, length in zip(members, lengths):
            position += gap
            moves[member] = round(position / GRID) * GRID - min(pin[axis] for pin in pins(member))
            position += length
        chains.append(((ends[0], ends[1]), moves))
    return chains


def _other(pair, point):
    return pair[1] if pair[0] == point else pair[0]


def is_stop(point, circuit, axis):
    """A chain ends at a label, a corner or a junction."""
    along = {"left", "right"} if axis == 0 else {"up", "down"}
    labelled = any((label.x, label.y) == point for label in circuit.labels)
    return labelled or directions(point, circuit) != along


def move_chain(circuit, line, moves, axis):
    start, end = line
    wires = [wire for wire in circuit.wires if not (is_on(wire[0], line) and is_on(wire[1], line))]
    parts = [replace(part, **{"xy"[axis]: getattr(part, "xy"[axis]) + moves.get(part, 0)}) for part in circuit.parts]
    stops = sorted([start, end] + [pin for old, new in zip(circuit.parts, parts) if old in moves for pin in pins(new)],
                   key=lambda point: point[axis])
    wires += [(a, b) for a, b in zip(stops[::2], stops[1::2]) if a != b]
    return Circuit(wires, circuit.labels, parts)


# ---------- Groups that are only joined by their labels ----------

def split_groups(circuit):
    """Split the circuit into groups that hang together with wires, the widest first."""
    groups = [(set(wire), [wire], []) for wire in circuit.wires] + [(set(pins(part)), [], [part]) for part in circuit.parts]
    joined = []
    for points, wires, parts in groups:
        for other in [other for other in joined if _touch(points, wires, other[0], other[1])]:
            joined.remove(other)
            points, wires, parts = points | other[0], other[1] + wires, other[2] + parts
        joined.append((points, wires, parts))
    result = []
    for points, wires, parts in joined:
        labels = [label for label in circuit.labels if (label.x, label.y) in points
                  or any(is_on((label.x, label.y), wire) for wire in wires)]
        result.append(Circuit(wires, labels, parts))
    first_part = {part: number for number, part in enumerate(circuit.parts)}
    result.sort(key=lambda group: min((first_part[part] for part in group.parts), default=0))
    result.sort(key=lambda group: -len(group.parts))
    return result


def _touch(points, wires, other_points, other_wires):
    return bool(points & other_points or any(is_on(p, wire) for p in points for wire in other_wires)
                or any(is_on(p, wire) for p in other_points for wire in wires))


def arrange(groups):
    """Keep LTspice's positions, or put the smaller groups below the largest if that saves much space."""
    main, *others = groups
    if not others:
        return groups
    boxes = [group.box() for group in groups]
    crowded = any(a.overlap(b) for i, a in enumerate(boxes) for b in boxes[:i])
    below = [main]
    top, area = boxes[0].bottom + GROUP_SPACE, boxes[0]
    while others:
        row = [others.pop(0)]
        while others and sum(g.box().width for g in row + others[:1]) + GROUP_SPACE * len(row) <= area.width:
            row.append(others.pop(0))
        sizes = [group.box() for group in row]
        space = max((area.width - sum(box.width for box in sizes)) / (len(row) + 1), 0)
        height, left = max(box.height for box in sizes), area.left
        for group, box in zip(row, sizes):
            left += space
            dx, dy = left - box.left, top + (height - box.height) / 2 - box.top
            below.append(group.moved(round(dx / GRID) * GRID, round(dy / GRID) * GRID))
            left += box.width
        top += height + GROUP_SPACE
    if crowded or _size(below) < WORTH_MOVING * _size(groups):
        return below
    return groups


def _size(groups):
    box = around_boxes([group.box() for group in groups])
    return max(box.width, box.height * CARD_SHAPE)


# ---------- Texts ----------

def place_texts(circuit, repeated, value_text, text_width):
    """Find a free place for every name and value."""
    result = Schematic(wires=circuit.wires, parts=circuit.parts)
    for label in circuit.labels:
        point = (label.x, label.y)
        if label.name == "0":
            result.grounds.append(point)
        elif label.name in repeated:
            result.tags.append(make_tag(label, directions(point, circuit), text_width))
    ends = {end for wire in circuit.wires for end in wire}
    result.junctions = [end for end in ends if len(directions(end, circuit) | ({"down"} if end in result.grounds else set())) > 2]

    # Everything that a text must not cover
    taken = [body(part).grown(3) for part in circuit.parts] + [around(wire).grown(4) for wire in circuit.wires]
    taken += [around(lead).grown(4) for part in circuit.parts for lead in leads(part)]
    taken += [ground_box(x, y).grown(2) for x, y in result.grounds] + [tag.box.grown(3) for tag in result.tags]

    def add(places, lines, part=""):
        width, height = max(text_width(line) for line in lines), LINE_HEIGHT * len(lines)
        options = [(_text_box(x, y, width, height, align, level), align) for x, y, align, level in places]
        box, align = min(options, key=lambda option: sum(option[0].overlap(other) for other in taken))
        result.texts.append(Text(tuple(lines), box, align, part))
        taken.append(box.grown(2))

    for part in circuit.parts:
        value = value_text(part)
        lying = lies(part, 0)
        lines = [f"{part.name}  {value}".strip()] if lying else [part.name] + [line for line in value.split("\n") if line]
        add(_places_beside(body(part), pins(part)[0][1] if lying else None, part.type == "cap"), lines, part.name)
    for label in circuit.labels:
        if label.name != "0" and label.name not in repeated:
            add(_places_around(label.x, label.y), [label.name])
    return result


def _places_beside(box, wire_y, left_first):
    """Possible places for a part's text, the best first: (x, y, align, level).
    wire_y is the height of the wire through a lying part, or None for a standing part."""
    x, y = (box.left + box.right) / 2, (box.top + box.bottom) / 2
    right, left = (box.right + TEXT_SPACE, y, "left", "middle"), (box.left - TEXT_SPACE, y, "right", "middle")
    top, bottom = box.top, box.bottom
    if wire_y is not None:      # small parts on the same wire get their texts at the same height
        top, bottom = min(top, wire_y - 15), max(bottom, wire_y + 15)
    above, below = (x, top - SPACE_ABOVE, "center", "above"), (x, bottom + SPACE_ABOVE, "center", "below")
    if wire_y is not None:
        if box.height > 40:     # sources: from the left edge, clear of the wires on both sides
            return [(box.left, top - SPACE_ABOVE, "left", "above"), above, below, right, left]
        return [above, below, right, left]
    return [left, right, above, below] if left_first else [right, left, above, below]


def _places_around(x, y):
    return [(x, y - 6, "center", "above"), (x + 8, y, "left", "middle"), (x - 8, y, "right", "middle"),
            (x, y + 6, "center", "below"), (x + 8, y - 6, "left", "above"), (x - 8, y - 6, "right", "above"),
            (x + 8, y + 6, "left", "below"), (x - 8, y + 6, "right", "below")]


def _text_box(x, y, width, height, align, level):
    left = x - {"left": 0, "center": width / 2, "right": width}[align]
    top = y - {"below": 0, "middle": height / 2, "above": height}[level]
    return Box(left, top, left + width, top + height)


def make_tag(label, taken, text_width):
    """The tag points away from the wire or part it belongs to."""
    x, y, width = label.x, label.y, text_width(label.name) + 16
    if "right" not in taken and "left" in taken:
        side, box = "right", Box(x, y - TAG_HEIGHT / 2, x + width + TAG_POINT, y + TAG_HEIGHT / 2)
    elif "left" not in taken and "right" in taken:
        side, box = "left", Box(x - width - TAG_POINT, y - TAG_HEIGHT / 2, x, y + TAG_HEIGHT / 2)
    elif "up" not in taken:
        side, box = "up", Box(x - width / 2, y - TAG_POINT - TAG_HEIGHT, x + width / 2, y)
    else:
        side, box = "down", Box(x - width / 2, y, x + width / 2, y + TAG_POINT + TAG_HEIGHT)
    return Tag(label.name, x, y, side, box)
