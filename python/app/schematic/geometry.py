"""Sizes and positions of the symbols, on LTspice's own grid. No drawing happens here."""

from dataclasses import dataclass

# For each symbol: its pins, and the box (left, top, right, bottom) that its body fills
PINS = {
    "res": [(16, 16), (16, 96)], "ind": [(16, 16), (16, 96)],
    "cap": [(16, 0), (16, 64)], "diode": [(16, 0), (16, 64)],
    "voltage": [(0, 16), (0, 96)], "current": [(0, 0), (0, 80)],
    "ideal_switch": [(0, 0), (0, 96), (-48, 32), (-48, 64)],
    "nmos": [(48, 0), (0, 80), (48, 96)], "npn": [(64, 0), (0, 48), (64, 96)],
    "Opamps\\opamp": [(-32, 80), (-32, 48), (32, 64)],
}
# Where the straight line from each pin meets the symbol
LEAD_ENDS = {
    "res": [(16, 26), (16, 86)], "ind": [(16, 24), (16, 88)],
    "cap": [(16, 27), (16, 37)], "diode": [(16, 21), (16, 44)],
    "voltage": [(0, 24), (0, 88)], "current": [(0, 8), (0, 72)],
    "ideal_switch": [(0, 24.5), (0, 71.5), (-37, 32), (-37, 64)],
    "nmos": [(48, 22), (8, 80), (48, 74)], "npn": [(64, 12), (16, 48), (64, 84)],
    "Opamps\\opamp": [(-32, 80), (-32, 48), (32, 64)],
}
BODY = {
    "res": (5, 26, 27, 86), "ind": (14, 24, 29, 88), "cap": (0, 26, 32, 38), "diode": (3, 20, 29, 45),
    "voltage": (-32, 24, 32, 88), "current": (-32, 8, 32, 72), "ideal_switch": (-36, 24, 5, 72),
    "nmos": (8, 16, 48, 80), "npn": (14, 16, 64, 80), "Opamps\\opamp": (-32, 32, 32, 96),
}


@dataclass(frozen=True)
class Box:
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self):
        return self.right - self.left

    @property
    def height(self):
        return self.bottom - self.top

    def grown(self, space):
        return Box(self.left - space, self.top - space, self.right + space, self.bottom + space)

    def moved(self, dx, dy):
        return Box(self.left + dx, self.top + dy, self.right + dx, self.bottom + dy)

    def overlap(self, other):
        """The area that two boxes share."""
        width = min(self.right, other.right) - max(self.left, other.left)
        height = min(self.bottom, other.bottom) - max(self.top, other.top)
        return max(width, 0) * max(height, 0)


def around(points):
    """The smallest box around some points."""
    xs, ys = zip(*points)
    return Box(min(xs), min(ys), max(xs), max(ys))


def around_boxes(boxes):
    return around([point for box in boxes for point in ((box.left, box.top), (box.right, box.bottom))])


def placed(part, point):
    """Where a point of a symbol ends up in the circuit, after LTspice has turned the part."""
    x, y = point
    turned = {0: (x, y), 90: (-y, x), 180: (-x, -y), 270: (y, -x)}[part.turn]
    return part.x + turned[0], part.y + turned[1]


def pins(part):
    return [placed(part, pin) for pin in PINS[part.type]]


def leads(part):
    """The straight lines from the pins to the symbol."""
    return list(zip(pins(part), [placed(part, end) for end in LEAD_ENDS[part.type]]))


def body(part):
    left, top, right, bottom = BODY[part.type]
    return around([placed(part, (left, top)), placed(part, (right, bottom))])


def is_on(point, wire):
    (x1, y1), (x2, y2) = wire
    return min(x1, x2) <= point[0] <= max(x1, x2) and min(y1, y2) <= point[1] <= max(y1, y2)


def directions(point, circuit):
    """Where wires and parts leave a point: "up", "down", "left" and "right"."""
    neighbours = [end for wire in circuit.wires if is_on(point, wire) for end in wire]
    for part in circuit.parts:
        if point in pins(part):
            box = body(part)
            # The nearest point of the body shows which way the pin points
            neighbours.append((min(max(point[0], box.left), box.right), min(max(point[1], box.top), box.bottom)))
    found = set()
    for x, y in neighbours:
        dx, dy = x - point[0], y - point[1]
        if abs(dx) > abs(dy):
            found.add("right" if dx > 0 else "left")
        elif dy:
            found.add("down" if dy > 0 else "up")
    return found
