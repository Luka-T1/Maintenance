"""Draw the conceptual ER model in Chen notation with (min,max) cardinalities.

Entity types are rectangles, relationship types are diamonds, a gerund is a diamond inside a
rectangle. Identifying relationship types, weak entity types and IS-A subtypes have a thick
outline. A cardinality stands next to the type it restricts: how many times one of its
instances may take part in the relationship. Identifiers are underlined.

Usage: python docs/render_er.py
"""

from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).parent / "assets" / "er-diagram.svg"
W, H = 2100, 1190
BOX_W, BOX_H, DIA_W, DIA_H = 144, 48, 148, 64

ENTITIES = {
    "PLANT": (850, 130, "entity"),
    "TECHNICIAN": (1960, 130, "entity"),
    "PART": (400, 270, "entity"),
    "MACHINE": (850, 510, "entity"),
    "COMPONENT": (400, 510, "weak"),
    "SENSOR": (400, 790, "entity"),
    "SENSOR TYPE": (290, 1030, "entity"),
    "MEASUREMENT": (510, 1030, "weak"),
    "FAULT": (1250, 510, "entity"),
    "FAULT CAUSE": (1480, 270, "entity"),
    "DIAGNOSIS": (1680, 510, "entity"),
    "AUTOMATED": (1595, 745, "subtype"),
    "MANUAL": (1765, 745, "subtype"),
    "WORK ORDER": (850, 850, "entity"),
    "PREVENTIVE": (760, 1090, "subtype"),
    "PREDICTIVE": (920, 1090, "subtype"),
    "CORRECTIVE": (1080, 1090, "subtype"),
}

# fmt: off
RELATIONSHIPS = {
    "HOSTS": (850, 260, "plain", [("MACHINE", "1,1", []), ("PLANT", "0,N", [])], "machines.plant_id"),
    "EMPLOYS": (1480, 130, "plain", [("TECHNICIAN", "1,1", []), ("PLANT", "0,N", [])], "technicians.plant_id"),
    "STOCKS": (110, 270, "gerund", [("PLANT", "0,N", [(110, 130), (778, 130)]), ("PART", "0,N", [])], None),
    "CONSUMES": (110, 630, "plain", [("WORK ORDER", "0,N", [(110, 1160), (655, 1160), (655, 850), (778, 850)]), ("STOCKS", "0,N", [])], None),
    "INSTANCE OF": (400, 390, "plain", [("COMPONENT", "1,1", []), ("PART", "0,N", [])], "components.part_id"),
    "BUILT FROM": (625, 510, "identifying", [("COMPONENT", "1,1", []), ("MACHINE", "0,N", [])], "components.machine_id"),
    "MONITORS": (400, 650, "plain", [("SENSOR", "0,1", []), ("COMPONENT", "0,N", [])], "sensors.component_id"),
    "CARRIES": (625, 610, "plain", [("SENSOR", "1,1", [(625, 790), (472, 790)]), ("MACHINE", "0,N", [(800, 610), (800, 534)])], "sensors.machine_id"),
    "CLASSIFIES": (290, 910, "plain", [("SENSOR", "1,1", [(360, 814)]), ("SENSOR TYPE", "0,N", [])], "sensors.sensor_type_id"),
    "RECORDS": (510, 910, "identifying", [("MEASUREMENT", "1,1", []), ("SENSOR", "0,N", [(440, 814)])], "measurements.sensor_id"),
    "SUFFERS": (1050, 510, "plain", [("FAULT", "1,1", []), ("MACHINE", "0,N", [])], "faults.machine_id"),
    "AFFECTS": (625, 370, "plain", [("FAULT", "0,1", [(1215, 370), (1215, 486)]), ("COMPONENT", "0,N", [(450, 486)])], "faults.component_id"),
    "CONFIRMED AS": (1290, 270, "plain", [("FAULT", "0,1", [(1290, 486)]), ("FAULT CAUSE", "0,N", [])], "faults.root_cause_id"),
    "SUSPECTS": (1680, 270, "plain", [("DIAGNOSIS", "1,1", []), ("FAULT CAUSE", "0,N", [])], "diagnoses.suspected_cause_id"),
    "EXPLAINS": (1465, 510, "plain", [("DIAGNOSIS", "1,1", []), ("FAULT", "0,N", [])], "diagnoses.fault_id"),
    "MAKES": (1915, 400, "plain", [("MANUAL", "1,1", [(1915, 745), (1837, 745)]), ("TECHNICIAN", "0,N", [(1915, 154)])], "diagnoses.technician_id"),
    "SERVICES": (850, 680, "plain", [("WORK ORDER", "1,1", []), ("MACHINE", "0,N", [])], "work_orders.machine_id"),
    "ASSIGNED TO": (1600, 850, "plain", [("WORK ORDER", "0,1", []), ("TECHNICIAN", "0,N", [(2010, 850), (2010, 154)])], "work_orders.technician_id"),
    "REPAIRS": (1250, 960, "plain", [("CORRECTIVE", "1,1", [(1250, 1090), (1152, 1090)]), ("FAULT", "0,N", [])], "work_orders.fault_id"),
}

# fmt: on

ISA = {
    "WORK ORDER": (
        850,
        950,
        "1,1",
        ["PREVENTIVE", "PREDICTIVE", "CORRECTIVE"],
        "work_orders.wo_type",
    ),
    "DIAGNOSIS": (1680, 610, "1,1", ["AUTOMATED", "MANUAL"], "diagnoses.method"),
}

ATTRIBUTES = {
    "PLANT": [("code", 850, 60, True)],
    "TECHNICIAN": [("technician_id", 1960, 60, True)],
    "PART": [("part_number", 400, 200, True)],
    "MACHINE": [("serial_no", 970, 440, True)],
    "COMPONENT": [("position", 235, 480, True), ("installed_at", 235, 540, True)],
    "SENSOR": [("serial_no", 235, 790, True)],
    "SENSOR TYPE": [("code", 290, 1105, True)],
    "MEASUREMENT": [("measured_at", 510, 1105, True)],
    "FAULT": [("fault_id", 1375, 590, True)],
    "FAULT CAUSE": [("code", 1480, 345, True)],
    "DIAGNOSIS": [("diagnosis_id", 1790, 440, True)],
    "WORK ORDER": [("work_order_id", 990, 785, True)],
    "STOCKS": [("quantity_on_hand", 250, 195, False), ("reorder_level", 250, 335, False)],
    "CONSUMES": [("quantity", 245, 605, False), ("unit_cost", 245, 665, False)],
}  # fmt: skip


def shape(name):
    if name in ENTITIES:
        x, y, _ = ENTITIES[name]
        return x, y, BOX_W / 2, BOX_H / 2, False
    x, y, kind, *_ = RELATIONSHIPS[name]
    return x, y, DIA_W / 2, DIA_H / 2, kind != "gerund"


def border(name, toward):
    x, y, hw, hh, diamond = shape(name)
    dx, dy = toward[0] - x, toward[1] - y
    if diamond:
        s = 1 / (abs(dx) / hw + abs(dy) / hh)
    else:
        s = min(hw / abs(dx) if dx else 1e9, hh / abs(dy) if dy else 1e9)
    return x + dx * s, y + dy * s


def line(points, thick=False, arrow=True):
    pts = " ".join(f"{x:.0f},{y:.0f}" for x, y in points)
    end = ' marker-end="url(#arrow)"' if arrow else ""
    return f'<polyline points="{pts}" fill="none" stroke="#222" stroke-width="{3 if thick else 1.4}"{end}/>'


def text(x, y, s, size=15, extra="", anchor="middle"):
    return f'<text x="{x:.0f}" y="{y:.0f}" font-size="{size}" text-anchor="{anchor}" {extra}>{escape(s)}</text>'


def cardinality(points, value):
    (x1, y1), (x2, y2) = points[-2:]
    length = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    d = min(34, length / 2)
    x, y = x2 - (x2 - x1) / length * d, y2 - (y2 - y1) / length * d
    label = f"({value})"
    if y1 == y2:
        return text(x, y - 9, label)
    return text(x + (7 if x1 == x2 else 12), y + 5, label, anchor="start")


def diamond(x, y, label, thick=False, size=14):
    hw, hh = DIA_W / 2, DIA_H / 2
    return (
        f'<polygon points="{x - hw},{y} {x},{y - hh} {x + hw},{y} {x},{y + hh}" fill="white" '
        f'stroke="#222" stroke-width="{3 if thick else 1.4}"/>' + text(x, y + 5, label, size)
    )


def box(x, y, hw, hh, thick=False):
    return (
        f'<rect x="{x - hw}" y="{y - hh}" width="{2 * hw}" height="{2 * hh}" fill="white" '
        f'stroke="#222" stroke-width="{3 if thick else 1.4}"/>'
    )


def render():
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'font-family="Helvetica, Arial, sans-serif" fill="#111">',
        '<defs><marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="10" '
        'markerHeight="10" markerUnits="userSpaceOnUse" orient="auto">'
        '<path d="M0,0 L10,5 L0,10 z" fill="#222"/></marker></defs>',
        f'<rect width="{W}" height="{H}" fill="white"/>',
    ]
    for owner, attrs in ATTRIBUTES.items():
        for _, x, y, _ in attrs:
            out.append(line([border(owner, (x, y)), (x, y)], arrow=False))
    labels = []
    for name, (x, y, kind, ends, _) in RELATIONSHIPS.items():
        for target, card, route in ends:
            first = route[0] if route else shape(target)[:2]
            points = [border(name, first), *(route or [border(target, (x, y))])]
            weak_end = kind == "identifying" and ENTITIES[target][2] == "weak"
            out.append(line(points, thick=weak_end))
            labels.append(cardinality(points, card))
    for parent, (x, y, card, children, _) in ISA.items():
        top = [(x, y - DIA_H / 2), border(parent, (x, y))]
        out.append(line(top))
        labels.append(cardinality(top, card))
        rail = y + DIA_H / 2 + 26
        out.append(line([(x, y + DIA_H / 2), (x, rail)], thick=True))
        labels.append(text(x + 9, rail - 7, "(1,1)", anchor="start"))
        xs = [ENTITIES[c][0] for c in children]
        out.append(line([(min(xs), rail), (max(xs), rail)], arrow=False))
        for child in children:
            cx, cy, _ = ENTITIES[child]
            out.append(line([(cx, rail), (cx, cy - BOX_H / 2)], arrow=False))
        out.append(diamond(x, y, "IS-A"))
    for name, (x, y, kind, *_) in RELATIONSHIPS.items():
        if kind == "gerund":
            out.append(box(x, y, DIA_W / 2, DIA_H / 2))
        out.append(diamond(x, y, name, kind == "identifying", 12 if len(name) > 9 else 14))
    for name, (x, y, kind) in ENTITIES.items():
        out.append(box(x, y, BOX_W / 2, BOX_H / 2, kind != "entity"))
        out.append(text(x, y + 5, name))
    for attrs in ATTRIBUTES.values():
        for attr, x, y, key in attrs:
            hw = len(attr) * 4.1 + 15
            out.append(
                f'<rect x="{x - hw:.0f}" y="{y - 15}" width="{2 * hw:.0f}" height="30" rx="15" '
                f'fill="white" stroke="#222"/>'
            )
            out.append(text(x, y + 5, attr, 14, 'text-decoration="underline"' if key else ""))
    return "\n".join([*out, *labels, "</svg>", ""])


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8", newline="\n")
    print("wrote", OUT)
