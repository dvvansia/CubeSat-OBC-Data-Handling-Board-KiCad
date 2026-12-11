"""Generate the CubeSat OBC & Data Handling Board hierarchical schematic (KiCad 9).

Project 06. Method as in Projects 03-05: native KiCad 9 S-expression files written by script.
Symbols are copied from the official KiCad 9.0 libraries (or the project library
01_KiCad_Project/Libraries/Symbols/CubeSat_OBC.kicad_sym built by gen_lib.py). Every pin end point is
computed from the library pin data; each pin gets a short wire stub that ends on a net label, a
hierarchical label, a power symbol or a no-connect flag. Nets that appear on more than one sheet are
turned into hierarchical labels automatically and get a sheet pin on the ROOT sheet.
Rails (+5V_IN, +3V3_MAIN, GND) are global power symbols whose Value is the net name.
Connectivity is verified independently afterwards (kicad-cli netlist + ERC + verify_nets.py).

Usage:  python gen_obc.py <project_root>    (writes into <project_root>/01_KiCad_Project)
"""
import json
import math
import os
import sys
import uuid as _uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kisexpr as K  # noqa: E402
from pinmap import PINS  # noqa: E402

PROJECT = "CubeSat_OBC"
DATE = "2026-12-11"
REV = "1.0"
COMPANY = "Educational design - NOT flight qualified"
NS = _uuid.UUID("7f3e2a10-4c8b-4d21-8f63-1a9b5c7d3e01")
POWER = {"+3V3_MAIN": ("power", "+3V3"), "+5V_IN": ("power", "+5V"), "GND": ("power", "GND")}


def uid(*parts):
    return str(_uuid.uuid5(NS, "/".join(str(p) for p in parts)))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def f(v):
    return K.fmt(float(v))


def eff(justify=None, hide=False, size=1.27, bold=False):
    s = "(effects (font (size %s %s)%s)" % (f(size), f(size), " (bold yes)" if bold else "")
    if justify:
        s += " (justify %s)" % justify
    if hide:
        s += " (hide yes)"
    return s + ")"


def rnd(p):
    return (round(p[0], 4), round(p[1], 4))


ROOT_UUID = uid("root")

# MCU-side direction of every signal (used for hierarchical label shapes): o = MCU output, i = MCU input
MCU_DIR = {}
for _p, (_port, _afn, _func, _net, _c, _n) in PINS.items():
    if _func == "SYS":
        continue
    up = _net
    d = "b"
    if any(k in up for k in ("_CS", "MOSI", "SCK", "_TX", "LED_", "FRAM_WP", "FRAM_HOLD", "SWCLK", "EXP_GPIO")):
        d = "o"
    if any(k in up for k in ("MISO", "_RX", "INT", "SQW", "CARD_DETECT", "SENSE", "PGOOD", "SWO", "LSE", "OSC")):
        d = "i"
    MCU_DIR[_net] = d
MCU_DIR.update({"SENSOR_SDA": "b", "SENSOR_SCL": "o", "RTC_SDA": "b", "RTC_SCL": "o", "NRST": "b",
                "SWDIO": "b", "BOOT0": "i", "USB_DP": "b", "USB_DM": "b", "OSC_IN": "b", "OSC_OUT": "b",
                "LSE_IN": "b", "LSE_OUT": "b"})


class Part:
    def __init__(self, sheet, lib_id, ref, value, x, y, rot, mirror, flat, fields):
        self.sheet, self.lib_id, self.ref, self.value = sheet, lib_id, ref, value
        self.x, self.y, self.rot, self.mirror = x, y, rot, mirror
        self.flat, self.fields = flat, fields
        self.pin_data = K.pins(flat)
        self.dnp = False

    def p(self, num):
        px, py, _, _, _ = self.pin_data[str(num)]
        if self.mirror:
            px = -px
        dx, dy = K.xform(px, py, self.rot)
        return rnd((self.x + dx, self.y + dy))

    def outward(self, num):
        """Unit vector (schematic coords) pointing away from the body at this pin."""
        _, _, ang, _, _ = self.pin_data[str(num)]
        vx, vy = -math.cos(math.radians(ang)), -math.sin(math.radians(ang))
        if self.mirror:
            vx = -vx
        dx, dy = K.xform(vx, vy, self.rot)
        return (round(dx), round(dy))


def dir_angle(d):
    """schematic direction vector -> label angle (0 right, 90 up, 180 left, 270 down)."""
    return {(1, 0): 0, (0, -1): 90, (-1, 0): 180, (0, 1): 270}[d]


class Sheet:
    def __init__(self, key, filename, title, paper="A3", page="1"):
        self.key, self.filename, self.title, self.paper, self.page = key, filename, title, paper, page
        self.parts, self.wires, self.labels, self.texts, self.rects, self.sheets, self.ncs = [], [], [], [], [], [], []
        self.libs = {}
        self.pwr_count = 0
        self.path = "/" + ROOT_UUID if key == "root" else None
        self.uuid = ROOT_UUID if key == "root" else uid("sheetfile", key)
        self.nets = set()
        self.hier = set()
        self.used_pts = {}
        self.pwr_pins = []

    # ---------------------------------------------------------------- placement
    def part(self, lib, name, ref, value, x, y, rot=0, mirror=False, fp=None, fields=None,
             ref_at=None, val_at=None, dnp=False, hide_value=False):
        flat = K.flat_symbol(lib, name)
        lib_id = lib + ":" + name
        self.libs[lib_id] = flat
        props = {p[1]: p[2] for p in K.find(flat, "property")}
        flds = {"Reference": ref, "Value": value,
                "Footprint": fp if fp is not None else props.get("Footprint", ""),
                "Datasheet": props.get("Datasheet", ""), "Description": props.get("Description", "")}
        if fields:
            flds.update(fields)
        pt = Part(self, lib_id, ref, value, x, y, rot, mirror, flat, flds)
        pt.dnp = dnp
        pt.hide_value = hide_value
        if ref_at is None or val_at is None:
            xs = [pt.p(n)[0] for n in pt.pin_data] or [x]
            ys = [pt.p(n)[1] for n in pt.pin_data] or [y]
            two = len(pt.pin_data) <= 2 and not ref.startswith("#")
            if two and max(ys) - min(ys) > max(xs) - min(xs) and sum(xs) / len(xs) > x + 0.5:
                ref_at = ref_at or (x - 3.81, y - 1.27)            # pins exit right: fields on the left
                val_at = val_at or (x - 3.81, y + 1.27)
                pt.just = "right"
            elif two and max(ys) - min(ys) > max(xs) - min(xs):    # vertical 2-pin part
                ref_at = ref_at or (x + 2.54, y - 1.27)
                val_at = val_at or (x + 2.54, y + 1.27)
                pt.just = "left"
            elif two:                                               # horizontal 2-pin part
                ref_at = ref_at or (x, y - 3.81)
                val_at = val_at or (x, y + 3.81)
                pt.just = None
            else:
                dirs = {pt.outward(n) for n in pt.pin_data}
                top, bot = (0, -1) in dirs, (0, 1) in dirs
                if not top:                       # both fields above the body
                    ref_at = ref_at or (min(xs) + 2.54, min(ys) - 6.35)
                    val_at = val_at or (min(xs) + 2.54, min(ys) - 3.81)
                elif not bot:                     # both fields below the body
                    ref_at = ref_at or (min(xs) + 2.54, max(ys) + 3.81)
                    val_at = val_at or (min(xs) + 2.54, max(ys) + 6.35)
                else:                             # pins on all sides: use the free corners
                    ref_at = ref_at or (min(xs), min(ys) - 1.27)
                    val_at = val_at or (min(xs), max(ys) + 2.54)
                    pt.just = "right"
                    pt.ref_at, pt.val_at = ref_at, val_at
                    self.parts.append(pt)
                    return pt
                pt.just = "left"
        else:
            pt.just = "left"
        pt.ref_at, pt.val_at = ref_at, val_at
        self.parts.append(pt)
        return pt

    def power(self, net, x, y, d):
        """Place a power symbol whose graphic points in direction d at (x, y)."""
        lib, name = POWER[net]
        self.pwr_count += 1
        ref = "#PWR%s%02d" % (self.page, self.pwr_count)
        a = dir_angle(d)
        base = 270 if name == "GND" else 90
        rot = (a - base) % 360
        tx, ty = x + d[0] * (4.4 if name == "GND" else 3.2), y + d[1] * (4.4 if name == "GND" else 3.2)
        pt = self.part(lib, name, ref, net, x, y, rot=rot, ref_at=(x, y), val_at=(tx, ty))
        pt.just = None
        return pt

    def pwr_flag(self, net, x, y):
        """PWR_FLAG on a stub going up from (x, y) and the net attached there."""
        self.pwr_count += 1
        ref = "#FLG%s%02d" % (self.page, self.pwr_count)
        pt = self.part("power", "PWR_FLAG", ref, "PWR_FLAG", x, y, ref_at=(x, y - 1.9), val_at=(x, y - 4.2))
        pt.just = None
        return pt

    # ---------------------------------------------------------------- connections
    def conn(self, pt, num, net, length=2.54):
        a = pt.p(num)
        if self.used_pts.get(a) == net:          # stacked pins (same net, same point): wire once
            return
        self.used_pts[a] = net
        if net == "NC":
            self.ncs.append(a)
            return
        d = pt.outward(num)
        if net in POWER:
            if d[1] == 0:                         # horizontal pin: stub, then an upright symbol
                b = rnd((a[0] + d[0] * max(length, 7.62), a[1]))
                self.wire(a, b)
                self.power(net, b[0], b[1], (0, 1) if POWER[net][1] == "GND" else (0, -1))
            else:
                self.pwr_pins.append((self.power(net, a[0], a[1], d), net, a, d))
            self.nets.add(net)
            return
        if net is None:                           # wired explicitly by the sheet builder
            return
        b = rnd((a[0] + d[0] * length, a[1] + d[1] * length))
        self.wire(a, b)
        self.label(net, b, dir_angle(d))

    def connect(self, pt, nets):
        missing = set(pt.pin_data) - set(str(k) for k in nets)
        assert not missing, "%s: pins without a net %s" % (pt.ref, sorted(missing))
        nets = {str(k): v for k, v in nets.items()}
        P = {n: pt.p(n) for n in nets}
        D = {n: pt.outward(n) for n in nets}
        is_lab = lambda v: v not in POWER and v not in (None, "NC")
        # --- horizontal rail pins: grouped per (side, net), one bus and one symbol per group
        groups = {}
        for n, v in nets.items():
            if v in POWER and D[n][1] == 0:
                groups.setdefault((D[n], P[n][0], v), []).append(n)
        side_len = {}
        for (d, tx, v), ns in groups.items():
            ys = [P[n][1] for n in ns]
            need = 7.62
            for n2, v2 in nets.items():
                if is_lab(v2) and D[n2] == d and abs(P[n2][0] - tx) < 0.01 and \
                        min(ys) - 5.1 < P[n2][1] < max(ys) + 5.1:
                    need = max(need, 2.54 + 1.5 + 1.15 * len(str(v2)) + 2.54)
            side_len[(d, tx)] = max(side_len.get((d, tx), 0), math.ceil(need / 2.54) * 2.54)
        done = set()
        for (d, tx, v), ns in groups.items():
            L = side_len[(d, tx)] + (5.08 if POWER[v][1] == "GND" and len([g for g in groups if g[:2] == (d, tx)]) > 1 else 0)
            ends = []
            for n in sorted(ns, key=lambda n: P[n][1]):
                a = P[n]
                if self.used_pts.get(a) == v:
                    continue
                self.used_pts[a] = v
                e = rnd((a[0] + d[0] * L, a[1]))
                self.wire(a, e)
                ends.append(e)
            for e1, e2 in zip(ends, ends[1:]):
                self.wire(e1, e2)
            if ends:
                gnd = POWER[v][1] == "GND"
                e = ends[-1] if gnd else ends[0]
                self.power(v, e[0], e[1], (0, 1) if gnd else (0, -1))
                self.nets.add(v)
            done.update(ns)
        for num, net in nets.items():
            if num in done:
                continue
            length = 2.54
            if is_lab(net) and D[num][0] == 0:
                for n2, net2 in nets.items():          # label next to a rail symbol on the same side
                    b = P[n2]
                    if net2 in POWER and D[n2] == D[num] and b != P[num] and \
                            abs(b[0] - P[num][0]) + abs(b[1] - P[num][1]) < 2.6:
                        length = 10.16
            self.conn(pt, num, net, length)

    def wire(self, *pts):
        for a, b in zip(pts, pts[1:]):
            if a != b:
                self.wires.append((rnd(a), rnd(b)))

    def label(self, name, p, rot):
        self.labels.append((name, p[0], p[1], rot))
        self.nets.add(name)

    def text(self, s, x, y, size=1.27, bold=False):
        self.texts.append((s, x, y, size, bold))

    def rect(self, x1, y1, x2, y2, title=None):
        self.rects.append((x1, y1, x2, y2))
        if title:
            self.text(title, x1 + 1.27, y1 + 1.27, size=1.5, bold=True)

    # ---------------------------------------------------------------- output
    def junctions(self):
        cnt = {}
        for a, b in self.wires:
            for p in (a, b):
                cnt[p] = cnt.get(p, 0) + 1
        return sorted(p for p, c in cnt.items() if c >= 3)

    def merge_facing_labels(self):
        """Two labels of the same local net that face each other along one axis -> one wire
        plus a single label at its midpoint (avoids text collisions between series parts)."""
        vec = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}
        obst = set()
        for a, b in self.wires:
            obst.add(a)
            obst.add(b)
        for pt in self.parts:
            for n in pt.pin_data:
                obst.add(pt.p(n))
        for (nm, x, y, r) in self.labels:
            obst.add(rnd((x, y)))
        by = {}
        for i, lab in enumerate(self.labels):
            by.setdefault(lab[0], []).append(i)
        drop = set()
        pairs = []
        for name, idx in by.items():
            pairs += [(name, (i, j)) for k, i in enumerate(idx) for j in idx[k + 1:]]
        for name, idx in pairs:
            if drop & set(idx):
                continue
            (_, ax, ay, ar), (_, bx, by_, br) = self.labels[idx[0]], self.labels[idx[1]]
            dx, dy = bx - ax, by_ - ay
            if abs(dx) > 1e-6 and abs(dy) > 1e-6:
                continue
            dist = abs(dx) + abs(dy)
            if dist < 1e-6 or dist > 30:
                continue
            u = (round(dx / dist), round(dy / dist))
            if vec[ar] != u or vec[br] != (-u[0], -u[1]):
                continue
            a, b = rnd((ax, ay)), rnd((bx, by_))
            blocked = False
            for o in obst:
                if o in (a, b):
                    continue
                if u[0] == 0 and abs(o[0] - ax) < 1e-6 and min(ay, by_) < o[1] < max(ay, by_):
                    blocked = True
                if u[1] == 0 and abs(o[1] - ay) < 1e-6 and min(ax, bx) < o[0] < max(ax, bx):
                    blocked = True
            if blocked:
                continue
            self.wires.append((a, b))
            if u[0] == 0:
                m = rnd((ax, round((ay + by_) / 2 / 1.27) * 1.27))
            else:
                m = rnd((round((ax + bx) / 2 / 1.27) * 1.27, ay))
            if m in (a, b):
                m = a
            drop.update(idx)
            self.wires[-1:] = [(a, m), (m, b)] if m not in (a, b) else [(a, b)]
            self.labels.append((name, m[0], m[1], 0))
        self.labels = [l for i, l in enumerate(self.labels) if i not in drop]

    def chain_power(self):
        """Neighbouring pins on one row that go to the same rail symbol -> one wire, one symbol."""
        obst = set()
        for a, b in self.wires:
            obst.update((a, b))
        for pt in self.parts:
            if not pt.ref.startswith("#"):
                obst.update(pt.p(n) for n in pt.pin_data)
        for (nm, x, y, r) in self.labels:
            obst.add(rnd((x, y)))
        rows = {}
        for item in self.pwr_pins:
            pt, net, a, d = item
            rows.setdefault((net, a[1], d), []).append(item)
        drop = set()
        for key, items in rows.items():
            items.sort(key=lambda it: it[2][0])
            keep = items[0]
            for it in items[1:]:
                a, b = keep[2], it[2]
                if b[0] - a[0] > 15.3 or any(o[1] == a[1] and a[0] < o[0] < b[0] for o in obst):
                    keep = it
                    continue
                self.wires.append((a, b))
                drop.add(id(it[0]))
                keep = it
        self.parts = [p for p in self.parts if id(p) not in drop]

    def stagger_labels(self):
        """A local label sits above its wire; directly under a hierarchical label (2.54 mm row pitch)
        the texts touch, so push the local label 10.16 mm further out."""
        vec = {0: (1, 0), 180: (-1, 0)}
        hier_pts = {(round(x, 2), round(y, 2), r) for (n, x, y, r) in self.labels if n in self.hier}
        out = []
        for (n, x, y, r) in self.labels:
            if n not in self.hier and r in vec and (round(x, 2), round(y - 2.54, 2), r) in hier_pts:
                e = rnd((x + vec[r][0] * 10.16, y))
                self.wire((x, y), e)
                out.append((n, e[0], e[1], r))
            else:
                out.append((n, x, y, r))
        self.labels = out

    def render(self, comments=()):
        self.merge_facing_labels()
        self.chain_power()
        self.stagger_labels()
        o = ["(kicad_sch", '\t(version 20250114)\n\t(generator "eeschema")\n\t(generator_version "9.0")',
             "\t(uuid %s)" % q(self.uuid), '\t(paper "%s")' % self.paper]
        tb = '\t(title_block\n\t\t(title %s)\n\t\t(date "%s")\n\t\t(rev "%s")\n\t\t(company %s)' % (
            q(self.title), DATE, REV, q(COMPANY))
        for i, c in enumerate(comments, 1):
            tb += "\n\t\t(comment %d %s)" % (i, q(c))
        o.append(tb + "\n\t)")
        o.append("\t(lib_symbols")
        for lid, flat in sorted(self.libs.items()):
            fl = K.deepcopy(flat)
            fl[1] = lid
            o.append(K.dump(fl, 2))
        o.append("\t)")
        for j in self.junctions():
            o.append("\t(junction (at %s %s) (diameter 0) (color 0 0 0 0) (uuid %s))" % (f(j[0]), f(j[1]), q(uid(self.key, "j", j))))
        for (x, y) in self.ncs:
            o.append("\t(no_connect (at %s %s) (uuid %s))" % (f(x), f(y), q(uid(self.key, "nc", x, y))))
        for i, (a, b) in enumerate(self.wires):
            o.append("\t(wire (pts (xy %s %s) (xy %s %s)) (stroke (width 0) (type default)) (uuid %s))" % (
                f(a[0]), f(a[1]), f(b[0]), f(b[1]), q(uid(self.key, "w", i, a, b))))
        for i, (x1, y1, x2, y2) in enumerate(self.rects):
            o.append("\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type dash) (color 0 72 132 1)) (fill (type none)) (uuid %s))" % (
                f(x1), f(y1), f(x2), f(y2), q(uid(self.key, "r", i))))
        for i, (s, x, y, size, bold) in enumerate(self.texts):
            o.append("\t(text %s (exclude_from_sim no) (at %s %s 0) %s (uuid %s))" % (
                q(s), f(x), f(y), eff("left top", size=size, bold=bold), q(uid(self.key, "t", i))))
        for i, (name, x, y, rot) in enumerate(self.labels):
            if name in self.hier:
                shape = self.shape(name)
                just = "left" if rot in (0, 90) else "right"
                o.append("\t(hierarchical_label %s (shape %s) (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                    q(name), shape, f(x), f(y), rot, eff(just), q(uid(self.key, "h", i, name))))
            else:
                just = "left bottom" if rot in (0, 90) else "right bottom"
                o.append("\t(label %s (at %s %s %d) (fields_autoplaced yes) %s (uuid %s))" % (
                    q(name), f(x), f(y), rot, eff(just), q(uid(self.key, "l", i, name))))
        for pt in self.parts:
            o.append(self.render_part(pt))
        for sh in self.sheets:
            o.append(sh)
        if self.key == "root":
            o.append('\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)')
        o.append("\t(embedded_fonts no)")
        o.append(")")
        return "\n".join(o) + "\n"

    def shape(self, net):
        d = MCU_DIR.get(net, "b")
        if d == "b":
            return "bidirectional"
        mcu = self.key == "MCU_CORE"
        return ("output" if mcu else "input") if d == "o" else ("input" if mcu else "output")

    def render_part(self, pt):
        u = uid(self.key, "sym", pt.ref)
        is_pwr = pt.ref.startswith("#")
        # nothing to buy (test pads, solder jumpers, mounting holes: MPN "-"): keep out of the BOM,
        # matching the library footprints' "exclude from BOM" attribute
        no_bom = is_pwr or pt.fields.get("Manufacturer") == "-"
        s = "\t(symbol (lib_id %s) (at %s %s %d)%s (unit 1) (exclude_from_sim no) (in_bom %s) (on_board %s) (dnp %s) (uuid %s)\n" % (
            q(pt.lib_id), f(pt.x), f(pt.y), pt.rot, " (mirror y)" if pt.mirror else "",
            "no" if no_bom else "yes", "no" if is_pwr else "yes", "yes" if pt.dnp else "no", q(u))
        rx, ry = pt.ref_at
        vx, vy = pt.val_at
        j = pt.just
        fa = pt.rot if pt.rot in (90, 270) else 0      # keep field text horizontal on rotated symbols
        if fa and j in ("left", "right"):              # KiCad applies the symbol transform to the justification
            j = {"left": "right", "right": "left"}[j]
        for k, v in pt.fields.items():
            if k == "Reference":
                s += "\t\t(property \"Reference\" %s (at %s %s %d) %s)\n" % (q(v), f(rx), f(ry), fa, eff(j, hide=is_pwr))
            elif k == "Value":
                s += "\t\t(property \"Value\" %s (at %s %s %d) %s)\n" % (q(v), f(vx), f(vy), fa, eff(j, hide=pt.hide_value))
            else:
                s += "\t\t(property %s %s (at %s %s %d) %s)\n" % (q(k), q(v), f(vx), f(vy + 2.54), fa, eff(j, hide=True))
        for n in pt.pin_data:
            s += "\t\t(pin %s (uuid %s))\n" % (q(n), q(uid(self.key, "pin", pt.ref, n)))
        s += "\t\t(instances (project %s (path %s (reference %s) (unit 1))))\n\t)" % (q(PROJECT), q(self.path), q(pt.ref))
        return s


# =============================================================================  footprints / part helpers
FP = {
    "C0603": "Capacitor_SMD:C_0603_1608Metric", "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric", "R0603": "Resistor_SMD:R_0603_1608Metric",
    "R1206": "Resistor_SMD:R_1206_3216Metric", "LED": "LED_SMD:LED_0805_2012Metric",
    "TP": "TestPoint:TestPoint_Pad_D1.5mm", "FB": "Inductor_SMD:L_0603_1608Metric",
    "HDR2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "HDR3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "HDR6": "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
    "JP_OPEN": "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
    "JP_BRIDGED": "Jumper:SolderJumper-2_P1.3mm_Bridged_RoundedPad1.0x1.5mm",
}
SPEC_C = {
    "100nF": ("100nF", "C0603", "100nF 16V X7R 10% 0603"),
    "10nF": ("10nF", "C0603", "10nF 50V X7R 10% 0603"),
    "1uF": ("1uF", "C0603", "1uF 16V X7R 10% 0603"),
    "4.7uF": ("4.7uF", "C0805", "4.7uF 16V X7R 10% 0805"),
    "10uF": ("10uF", "C1206", "10uF 25V X7R 10% 1206"),
    "22uF": ("22uF", "C1206", "22uF 10V X7R 10% 1206"),
    "15pF": ("15pF", "C0603", "15pF 50V C0G/NP0 5% 0603"),
    "8.2pF": ("8.2pF", "C0603", "8.2pF 50V C0G/NP0 +/-0.25pF 0603"),
    "4.7nF": ("4.7nF", "C0603", "4.7nF 50V X7R 10% 0603"),
}


def cap(sh, ref, val, x, y, n1, n2="GND", dnp=False):
    v, fpk, spec = SPEC_C[val]
    c = sh.part("Device", "C", ref, v, x, y, fp=FP[fpk], dnp=dnp,
                fields={"Spec": spec, "Datasheet": "", "Description": "Ceramic capacitor",
                        "Manufacturer": "Generic (Murata GRM / Samsung CL / Yageo CC series)", "MPN": "-"})
    sh.connect(c, {1: n1, 2: n2})
    return c


def res(sh, ref, val, x, y, n1, n2, spec=None, horiz=False, dnp=False, fp="R0603"):
    spec = spec or ("%s 1%% 0.1W thick film 0603" % val)
    r = sh.part("Device", "R", ref, val, x, y, rot=90 if horiz else 0, fp=FP[fp], dnp=dnp,
                fields={"Spec": spec, "Datasheet": "", "Description": "Chip resistor",
                        "Manufacturer": "Generic (Yageo RC / Vishay CRCW series)", "MPN": "-"})
    sh.connect(r, {1: n1, 2: n2})
    return r


def tp(sh, ref, net, x, y):
    t = sh.part("Connector", "TestPoint", ref, net, x, y, fp=FP["TP"], ref_at=(x + 1.905, y - 2.54),
                val_at=(x + 1.905, y - 1.27), hide_value=True,
                fields={"Datasheet": "", "Spec": "1.5 mm round SMD test pad (no part to buy)", "Manufacturer": "-", "MPN": "-"})
    # TestPoint pin points up into the symbol from below: connect downwards
    a = t.p(1)
    b = (a[0], a[1] + 2.54)
    if net in POWER:
        sh.wire(a, b)
        sh.power(net, b[0], b[1], (0, 1))
    else:
        sh.wire(a, b)
        sh.label(net, b, 270)
    return t


def flag(sh, net, x, y):
    """PWR_FLAG attached to a net: flag at (x, y), stub down to a label / power symbol."""
    sh.pwr_flag(net, x, y)
    b = (x, y + 2.54)
    sh.wire((x, y), b)
    if net in POWER:
        sh.power(net, b[0], b[1], (0, 1))
    else:
        sh.label(net, b, 270)


def ic(sh, lib, name, ref, value, x, y, nets, fp=None, fields=None, rot=0, mirror=False):
    p = sh.part(lib, name, ref, value, x, y, rot=rot, mirror=mirror, fp=fp, fields=fields)
    sh.connect(p, nets)
    return p


DS = {
    "STM32": "https://www.st.com/resource/en/datasheet/stm32l476rg.pdf",
    "TPS62162": "https://www.ti.com/lit/ds/symlink/tps62162.pdf",
    "TCAN332": "https://www.ti.com/lit/ds/symlink/tcan332.pdf",
    "MCP7940N": "https://ww1.microchip.com/downloads/en/DeviceDoc/MCP7940N-Battery-Backed-I2C-RTCC-with-SRAM-20005010G.pdf",
    "CY15B104Q": "https://www.infineon.com/part/CY15B104Q-LHXI",
    "MOLEX_SD": "https://www.molex.com/pdm_docs/sd/1040310811_sd.pdf",
    "USB4105": "https://gct.co/files/drawings/usb4105.pdf",
    "USBLC6": "https://www.st.com/resource/en/datasheet/usblc6-2.pdf",
    "TPD4E05": "https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf",
    "ESD2CAN": "https://www.ti.com/lit/ds/symlink/esd2can24-q1.pdf",
    "JST_GH": "https://www.jst-mfg.com/product/pdf/eng/eGH.pdf",
    "JST_XH": "https://www.jst-mfg.com/product/pdf/eng/eXH.pdf",
    "ABM8": "https://abracon.com/Resonators/abm8.pdf",
    "ABS07": "https://abracon.com/Resonators/ABS07.pdf",
    "SRN4018": "https://www.bourns.com/docs/product-datasheets/srn4018.pdf",
    "MFMSMF": "https://www.bourns.com/docs/product-datasheets/mf-msmf.pdf",
    "SMAJ": "https://www.vishay.com/docs/88390/smaj50a.pdf",
    "DMP3099L": "https://www.diodes.com/assets/Datasheets/DMP3099L.pdf",
    "BLM18": "https://www.murata.com/en-us/products/productdetail?partno=BLM18PG221SN1%23",
    "APT2012": "https://www.kingbrightusa.com/images/catalog/SPEC/APT2012SGC.pdf",
    "PTS810": "https://www.ckswitches.com/media/1476/pts810.pdf",
    "FTSH": "https://suddendocs.samtec.com/catalog_english/ftsh_smt.pdf",
    "KEMET_FT": "https://search.kemet.com/download/specsheet/FT0H104ZF",
    "BAT54": "https://www.diodes.com/assets/Datasheets/ds11005.pdf",
}


def mfr(m, mpn, spec, ds=""):
    d = {"Manufacturer": m, "MPN": mpn, "Spec": spec}
    if ds:
        d["Datasheet"] = ds
    return d


def ferrite(sh, ref, x, y, n1, n2, horiz=True):
    b = sh.part("Device", "FerriteBead", ref, "220R@100MHz", x, y, rot=90 if horiz else 0, fp=FP["FB"],
                fields=mfr("Murata", "BLM18PG221SN1D", "Ferrite bead 220 Ohm @100 MHz, 1.4 A, 0.1 Ohm DCR, 0603", DS["BLM18"]))
    sh.connect(b, {1: n1, 2: n2})
    return b


def led(sh, ref, x, y, anode, cathode="GND", color="green"):
    d = sh.part("Device", "LED", ref, "LED_" + color.upper(), x, y, rot=90, fp=FP["LED"],
                fields=mfr("Kingbright", "APT2012SGC", "Green LED 0805, Vf 2.2 V @ 2 mA, 20 mA max", DS["APT2012"]))
    # rot 90: K at bottom, A at top
    sh.connect(d, {1: cathode, 2: anode})
    return d


def notes(sh, x, y, lines, size=1.27):
    sh.text("\n".join(lines), x, y, size=size)


# =============================================================================  Sheet 01 POWER_INPUT
def build_power():
    sh = Sheet("POWER_INPUT", "Schematic/01_POWER_INPUT.kicad_sch", "OBC - 01 POWER_INPUT", page="2")
    sh.rect(15.24, 25.4, 116.84, 116.84, "5 V INPUT: CONNECTOR, PTC FUSE, TVS, REVERSE-POLARITY P-FET")
    j = sh.part("Connector_Generic", "Conn_01x02", "J101", "PWR_5V_IN", 30.48, 50.8, mirror=True,
                ref_at=(22.86, 44.45), val_at=(22.86, 46.99),
                fp="Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
                fields=mfr("JST", "B2B-XH-A(LF)(SN)", "2-pin 2.50 mm header, 3 A; mates PDU J3 PAYLOAD_5V (pin 1 +5V, pin 2 GND)", DS["JST_XH"]))
    sh.connect(j, {1: None, 2: "GND"})
    fu = sh.part("Device", "Fuse", "F101", "0.5A PTC", 50.8, 50.8, rot=90, fp="Fuse:Fuse_1812_4532Metric",
                 fields=mfr("Bourns", "MF-MSMF050-2", "PTC resettable fuse, Ihold 0.5 A, Itrip 1.0 A, 15 V, 1812", DS["MFMSMF"]))
    sh.connect(fu, {1: None, 2: None})
    tv = sh.part("Diode", "SMAJ5.0A", "D101", "SMAJ5.0A", 66.04, 60.96, rot=270, fp="Diode_SMD:D_SMA",
                 fields=mfr("Vishay", "SMAJ5.0A-E3/61", "TVS uni 5.0 V standoff, VBR 6.4 V min, Vc 9.2 V @ 43.5 A, 400 W, SMA", DS["SMAJ"]))
    sh.connect(tv, {1: None, 2: "GND"})
    qf = sh.part("Transistor_FET", "DMP3099L", "Q101", "DMP3099L", 88.9, 53.34, rot=90,
                 fields=mfr("Diodes Inc.", "DMP3099L-7", "P-MOSFET -30 V, -3.8 A, RDS(on) 65 mOhm @ -4.5 V, VGS +/-20 V, SOT-23", DS["DMP3099L"]))
    sh.connect(qf, {3: None, 2: "+5V_IN", 1: "Q101_GATE"})
    # explicit input chain: J101.1 -> F101 -> node(D101) -> Q101 drain
    node = (tv.p(1)[0], fu.p(2)[1])
    sh.wire(j.p(1), fu.p(1))
    sh.wire(fu.p(2), node, qf.p(3))
    sh.wire(tv.p(1), node)
    sh.label("VIN_CONN", (j.p(1)[0] + 5.08, j.p(1)[1]), 0)
    sh.label("VIN_FUSED", (node[0] + 3.81, node[1]), 0)
    res(sh, "R101", "10k", 88.9, 76.2, "Q101_GATE", "GND")
    notes(sh, 17.78, 86.36, [
        "J101 pin 1 = +5 V, pin 2 = GND (same order as PDU J3 PAYLOAD_5V).",
        "F101 0.5 A PTC: limits a short to ~1 A (PDU 5 V rail limit 400 mA).",
        "D101 SMAJ5.0A: clamps surges; on reverse polarity it conducts",
        "  forward and trips F101.",
        "Q101 P-FET (drain = input, source = output, gate to GND):",
        "  VGS = -5 V -> fully on (65 mOhm); reversed input -> off.",
        "  VGS max +/-20 V covers the 9.2 V TVS clamp.",
    ])
    # input filter + bulk
    sh.rect(119.38, 25.4, 205.74, 116.84, "INPUT FILTER + BULK")
    cap(sh, "C101", "10uF", 127.0, 50.8, "+5V_IN")
    cap(sh, "C102", "100nF", 137.16, 50.8, "+5V_IN")
    ferrite(sh, "FB101", 162.56, 50.8, "+5V_IN", "VIN_BUCK")
    cap(sh, "C103", "10uF", 185.42, 50.8, "VIN_BUCK")
    cap(sh, "C104", "100nF", 195.58, 50.8, "VIN_BUCK")
    flag(sh, "+5V_IN", 132.08, 78.74)
    flag(sh, "VIN_BUCK", 152.4, 78.74)
    flag(sh, "GND", 172.72, 78.74)
    tp(sh, "TP101", "+5V_IN", 195.58, 81.28)
    notes(sh, 121.92, 93.98, [
        "C103/C104 = TPS62162 input capacitors (>= 10 uF X7R),",
        "placed next to U101 VIN/PGND. FB101 keeps buck ripple off",
        "the 5 V harness.  PWR_FLAGs: rails fed through passive parts.",
    ])
    # buck regulator
    sh.rect(208.28, 25.4, 381.0, 116.84, "5 V -> 3.3 V SYNCHRONOUS BUCK (TPS62162, fixed 3.3 V, 1 A)")
    u = ic(sh, "Regulator_Switching", "TPS62162DSG", "U101", "TPS62162DSG", 251.46, 63.5,
           {1: "GND", 2: "VIN_BUCK", 3: "BUCK_EN", 4: "GND", 5: "GND", 6: "+3V3_MAIN", 7: None,
            8: "PGOOD_3V3", 9: "GND"},
           fields=mfr("Texas Instruments", "TPS62162DSGR", "3-17 V in, 3.3 V fixed, 1 A step-down, DCS-Control, 2.25 MHz, WSON-8 2x2", DS["TPS62162"]))
    res(sh, "R102", "100k", 220.98, 53.34, "VIN_BUCK", "BUCK_EN")
    ind = sh.part("Device", "L", "L101", "2.2uH", 297.18, 50.8, rot=90, fp="Inductor_SMD:L_Bourns-SRN4018",
                  fields=mfr("Bourns", "SRN4018-2R2M", "2.2 uH 20%, Isat 3.0 A, Irms 2.9 A, DCR 44 mOhm max, 4x4x1.8 mm", DS["SRN4018"]))
    sh.connect(ind, {1: None, 2: None})
    sw = u.p(7)
    sh.wire(sw, (sw[0] + 2.54, sw[1]), (sw[0] + 2.54, ind.p(1)[1]), ind.p(1))
    sh.label("SW_NODE", (sw[0] + 7.62, ind.p(1)[1]), 0)
    c105 = cap(sh, "C105", "22uF", 314.96, 54.61, "+3V3_MAIN")
    cap(sh, "C106", "22uF", 325.12, 54.61, "+3V3_MAIN")
    cap(sh, "C107", "100nF", 335.28, 54.61, "+3V3_MAIN")
    sh.wire(ind.p(2), c105.p(1))
    res(sh, "R104", "100k", 297.18, 76.2, "+3V3_MAIN", "PGOOD_3V3")
    flag(sh, "+3V3_MAIN", 350.52, 45.72)
    tp(sh, "TP102", "+3V3_MAIN", 360.68, 50.8)
    tp(sh, "TP103", "GND", 370.84, 50.8)
    res(sh, "R103", "1k", 350.52, 76.2, "+3V3_MAIN", "LED_PWR_A")
    led(sh, "D102", 350.52, 93.98, "LED_PWR_A")
    notes(sh, 210.82, 99.06, [
        "FB tied to AGND (fixed-output version, datasheet pin table); VOS senses the output at C105.",
        "EN pulled to VIN by R102 (always on). PG open drain -> R104 -> PGOOD_3V3 (MCU PD2).",
        "L101 2.2 uH (TI recommended value), Cout 2 x 22 uF X7R (TI recommends 22 uF; 2x for DC-bias derating).",
        "D102 power LED, ~1.1 mA.",
    ])
    # 5 V monitor
    sh.rect(15.24, 121.92, 116.84, 185.42, "5 V INPUT MONITOR -> MCU ADC")
    res(sh, "R105", "15k", 40.64, 142.24, "+5V_IN", "VIN_SENSE")
    res(sh, "R106", "10k", 40.64, 162.56, "VIN_SENSE", "GND")
    cap(sh, "C110", "100nF", 60.96, 162.56, "VIN_SENSE")
    notes(sh, 71.12, 139.7, ["VIN_SENSE = 0.4 x +5V_IN", "5.00 V -> 2.00 V", "8.25 V -> 3.30 V (ADC FS)",
                             "PC2 / ADC123_IN3", "Divider load 0.2 mA"])
    notes(sh, 121.92, 124.46, [
        "DESIGN NOTES - POWER_INPUT (see 03_Engineering_Calculations/Engineering_Calculations.md for the full budget)",
        "1. Input: regulated 5 V from the PDU (Project 03, LM2937-5.0, 4.75-5.25 V, 400 mA payload limit). Not a battery input.",
        "2. Worst-case 3.3 V load 410 mA (315 mA + 30 % margin; 435 mA during a CAN bus fault): TPS62162 at 88 % -> max 0.33 A",
        "   from 5 V, 0.20 W dissipated (WSON RthJA 61.8 C/W -> +12 C). An LDO would draw 0.41-0.44 A (> PDU limit) and burn 0.7 W.",
        "3. +3V3_MAIN supplies MCU, F-RAM, microSD, RTC, CAN transceiver, sensor connectors and expansion header.",
        "4. USB VBUS is NOT connected to +5V_IN (no back-powering): see sheet 06.",
        "5. Test points: TP101 +5V_IN, TP102 +3V3_MAIN, TP103 GND.",
    ])
    return sh


# =============================================================================  Sheet 02 MCU_CORE
def build_mcu():
    sh = Sheet("MCU_CORE", "Schematic/02_MCU_CORE.kicad_sch", "OBC - 02 MCU_CORE", page="3")
    mx, my = 190.5, 152.4
    sh.rect(127.0, 76.2, 254.0, 228.6, "STM32L476RGT6  (pins per 03_Engineering_Calculations/MCU_Pin_Allocation.md)")
    nets = {p: (v[3] if v[3] != "VDDA" else "VDDA") for p, v in PINS.items()}
    nets[13] = None                      # VDDA: longer stub so its label clears the rail symbols
    u = ic(sh, "MCU_ST_STM32L4", "STM32L476RGTx", "U201", "STM32L476RGT6", mx, my, nets,
           fields=mfr("STMicroelectronics", "STM32L476RGT6", "Cortex-M4F 80 MHz, 1 MB Flash, 128 KB SRAM, bxCAN, USB OTG FS, LQFP-64", DS["STM32"]))
    va = u.p(13)
    sh.wire(va, (va[0], va[1] - 10.16))
    sh.label("VDDA", (va[0], va[1] - 10.16), 90)
    # decoupling
    sh.rect(20.32, 25.4, 124.46, 101.6, "VDD / VDDUSB / VBAT DECOUPLING (one 100 nF per pin)")
    x0 = 30.48
    for i, (ref, val) in enumerate([("C201", "100nF"), ("C202", "100nF"), ("C203", "100nF"), ("C204", "4.7uF"),
                                    ("C205", "100nF"), ("C206", "100nF")]):
        cap(sh, ref, val, x0 + i * 15.24, 50.8, "+3V3_MAIN")
    notes(sh, 22.86, 66.04, ["C201 VDD pin 19, C202 VDD pin 32, C203 VDD pin 64,",
                             "C204 4.7 uF bulk (AN4555: >= 4.7 uF on VDD),",
                             "C205 VDDUSB pin 48, C206 VBAT pin 1.",
                             "Place each 100 nF next to its pin (PCB)."])
    sh.rect(20.32, 104.14, 124.46, 160.02, "VDDA FILTER")
    ferrite(sh, "FB201", 45.72, 121.92, "+3V3_MAIN", "VDDA")
    cap(sh, "C207", "1uF", 66.04, 121.92, "VDDA")
    cap(sh, "C208", "10nF", 78.74, 121.92, "VDDA")
    flag(sh, "VDDA", 93.98, 116.84)
    notes(sh, 22.86, 142.24, ["VDDA/VREF+ (pin 13): 1 uF + 10 nF (AN4555),", "ferrite-isolated from the digital rail."])
    sh.rect(20.32, 162.56, 124.46, 210.82, "BOOT0")
    res(sh, "R201", "10k", 45.72, 180.34, "BOOT0", "GND")
    notes(sh, 22.86, 193.04, ["BOOT0 low = boot from Flash.", "JP701 (sheet 07) to +3V3 = system bootloader."])
    sh.rect(256.54, 25.4, 381.0, 101.6, "STATUS LEDS")
    res(sh, "R209", "1k", 279.4, 45.72, "LED_STATUS", "LED_STATUS_A")
    led(sh, "D201", 279.4, 66.04, "LED_STATUS_A")
    res(sh, "R210", "1k", 309.88, 45.72, "LED_FAULT", "LED_FAULT_A")
    led(sh, "D202", 309.88, 66.04, "LED_FAULT_A")
    notes(sh, 259.08, 81.28, ["D201 LED_STATUS (PB4), D202 LED_FAULT (PB5)", "1 k -> ~1.1 mA each from a 3.3 V GPIO"])
    notes(sh, 259.08, 233.68, [
        "DESIGN NOTES - MCU_CORE",
        "1. STM32L476 has NO VCAP pins (internal regulator needs no external capacitor).",
        "2. All VDD (19, 32, 64), VDDUSB (48) and VBAT (1) on +3V3_MAIN; all VSS (18, 31, 47, 63) and VSSA (12) on GND.",
        "3. VBAT = VDD: no MCU backup battery; the external RTC U501 (sheet 05) keeps time.",
        "4. NRST: internal pull-up, 100 nF + reset button on sheet 03, SWD reset on sheet 07.",
        "5. Every I/O is assigned (MCU_Pin_Allocation.md): no floating pins.",
        "6. CAN is bxCAN (classical CAN 2.0A/B) on PB8/PB9 - the L476 has no FDCAN.",
    ])
    return sh


# =============================================================================  Sheet 03 CLOCK_RESET
def build_clock():
    sh = Sheet("CLOCK_RESET", "Schematic/03_CLOCK_RESET.kicad_sch", "OBC - 03 CLOCK_RESET", page="4")
    sh.rect(20.32, 25.4, 149.86, 101.6, "HSE 16 MHz CRYSTAL")
    y = sh.part("Device", "Crystal_GND24", "Y301", "16MHz", 76.2, 50.8, fp="Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
                fields=mfr("Abracon", "ABM8-16.000MHZ-10-D1X-T", "16 MHz fundamental, CL 10 pF, ESR 70 Ohm max, +/-10 ppm, -40..85 C, 3.2x2.5 mm", DS["ABM8"]))
    sh.connect(y, {1: "OSC_IN", 3: "OSC_OUT", 2: "GND", 4: "GND"})
    cap(sh, "C301", "15pF", 50.8, 66.04, "OSC_IN")
    cap(sh, "C302", "15pF", 101.6, 66.04, "OSC_OUT")
    notes(sh, 22.86, 81.28, ["CL = 10 pF: C = 2 x (CL - Cstray 2.5 pF) = 15 pF C0G.",
                             "gm_crit = 0.48 mA/V < Gmcritmax 1.5 mA/V (DS10198 Table 57).",
                             "Reason to fit: CAN bit-timing accuracy and USB clock via PLLSAI1."])
    sh.rect(152.4, 25.4, 284.48, 101.6, "LSE 32.768 kHz CRYSTAL")
    y2 = sh.part("Device", "Crystal", "Y302", "32.768kHz", 210.82, 50.8, fp="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
                 fields=mfr("Abracon", "ABS07-32.768KHZ-7-T", "32.768 kHz, CL 7 pF, ESR 70 kOhm max, +/-20 ppm, 3.2x1.5 mm", DS["ABS07"]))
    sh.connect(y2, {1: "LSE_IN", 2: "LSE_OUT"})
    cap(sh, "C303", "8.2pF", 185.42, 66.04, "LSE_IN")
    cap(sh, "C304", "8.2pF", 236.22, 66.04, "LSE_OUT")
    notes(sh, 154.94, 81.28, ["CL = 7 pF: C = 2 x (7 - 2.5) = 9 pF -> 8.2 pF C0G.",
                              "gm_crit = 0.80 uA/V -> use LSEDRV = medium-high (1.7 uA/V).",
                              "Feeds the internal RTC and MSI PLL-mode trimming."])
    sh.rect(20.32, 106.68, 149.86, 177.8, "RESET")
    sw = sh.part("Switch", "SW_Push", "SW301", "RESET", 76.2, 132.08, rot=270,
                 fp="Button_Switch_SMD:SW_SPST_PTS810",
                 fields=mfr("C&K", "PTS810 SJM 250 SMTR LFS", "SPST-NO tactile, 4.2x3.2 mm, 50 mA 16 V", DS["PTS810"]))
    sh.connect(sw, {1: "NRST", 2: "GND"})
    cap(sh, "C305", "100nF", 50.8, 132.08, "NRST")
    tp(sh, "TP301", "NRST", 101.6, 132.08)
    notes(sh, 22.86, 152.4, ["NRST has an internal ~40 k pull-up (DS10198 Table 75).",
                             "C305 100 nF per AN4555. No external supervisor: the L476",
                             "has always-on POR/PDR and programmable BOR (BOR level 0-4)."])
    notes(sh, 152.4, 106.68, [
        "DESIGN NOTES - CLOCK_RESET",
        "1. HSE 16 MHz -> PLL -> 80 MHz SYSCLK; PLLSAI1 -> 48 MHz USB (the L476 has no HSI48).",
        "2. LSE 32.768 kHz for the internal RTC and MSI auto-trim.",
        "3. Keep both crystals and their capacitors next to pins 3-6, guard with GND, no tracks under them.",
        "4. Reset sources: SW301, SWD probe (J701 pin 10), internal POR/BOR/IWDG.",
    ])
    return sh


# =============================================================================  Sheet 04 MEMORY_STORAGE
def build_memory():
    sh = Sheet("MEMORY_STORAGE", "Schematic/04_MEMORY_STORAGE.kicad_sch", "OBC - 04 MEMORY_STORAGE", page="5")
    sh.rect(20.32, 25.4, 185.42, 132.08, "SPI2: 4-Mbit F-RAM CY15B104Q-LHXI (8-pin TDFN 5x6 mm)")
    ic(sh, "CubeSat_OBC", "CY15B104Q-LHXI", "U401", "CY15B104Q-LHXI", 101.6, 71.12,
       {1: "FRAM_CS", 6: "FRAM_SCK", 5: "FRAM_MOSI", 2: "FRAM_MISO", 3: "FRAM_WP", 7: "FRAM_HOLD", 8: "+3V3_MAIN", 4: "GND"},
       fields=mfr("Infineon", "CY15B104Q-LHXI", "4-Mbit F-RAM, SPI 40 MHz mode 0/3, 2.0-3.6 V, -40..85 C, 8-TDFN 5x6 (EP floating)", DS["CY15B104Q"]))
    res(sh, "R401", "10k", 30.48, 50.8, "+3V3_MAIN", "FRAM_CS")
    res(sh, "R402", "10k", 43.18, 50.8, "+3V3_MAIN", "FRAM_HOLD")
    res(sh, "R403", "10k", 55.88, 50.8, "+3V3_MAIN", "FRAM_WP")
    cap(sh, "C401", "100nF", 142.24, 50.8, "+3V3_MAIN")
    cap(sh, "C402", "1uF", 154.94, 50.8, "+3V3_MAIN")
    tp(sh, "TP403", "FRAM_SCK", 147.32, 96.52)
    tp(sh, "TP404", "FRAM_CS", 162.56, 96.52)
    notes(sh, 22.86, 116.84, ["R401 keeps /CS high (deselected) during reset/boot.",
                              "R402 /HOLD and R403 /WP pulled high: normal operation unless the MCU drives them low.",
                              "Exposed pad: not connected to the die, left floating (datasheet Table 1)."])
    sh.rect(187.96, 25.4, 381.0, 172.72, "SPI1: microSD (Molex 104031-0811, push-push, card detect)")
    sd = ic(sh, "Connector", "Micro_SD_Card_Det2", "J401", "microSD", 279.4, 81.28,
            {1: "SD_DAT1_2", 2: "SD_CS", 3: "SD_MOSI", 4: "+3V3_MAIN", 5: "SD_SCK", 6: "GND", 7: "SD_MISO",
             8: "SD_DAT1", 9: "CARD_DETECT", 10: "GND", 11: "GND"},
            fp="Connector_Card:microSD_HC_Molex_104031-0811",
            fields=mfr("Molex", "104031-0811", "microSD push-pull, 1.42 mm high, detect switch (closes on insertion), SMT", DS["MOLEX_SD"]))
    del sd
    xr = 200.66
    for i, (ref, net) in enumerate([("R404", "SD_CS"), ("R405", "SD_MOSI"), ("R406", "SD_MISO"), ("R407", "SD_DAT1_2"),
                                    ("R408", "SD_DAT1")]):
        res(sh, ref, "47k", xr + i * 10.16, 124.46, "+3V3_MAIN", net)
    res(sh, "R411", "10k", 256.54, 124.46, "+3V3_MAIN", "CARD_DETECT")
    cap(sh, "C403", "10uF", 330.2, 45.72, "+3V3_MAIN")
    cap(sh, "C404", "100nF", 342.9, 45.72, "+3V3_MAIN")
    esd = ic(sh, "Power_Protection", "TPD4E05U06DQA", "U402", "TPD4E05U06", 337.82, 101.6,
             {1: "SD_SCK", 2: "SD_MOSI", 4: "SD_MISO", 5: "SD_CS", 3: "GND", 8: "GND", 6: "NC", 7: "NC", 9: "NC", 10: "NC"},
             fields=mfr("Texas Instruments", "TPD4E05U06DQAR", "4-ch ESD, 0.5 pF, IEC 61000-4-2 +/-12 kV contact, USON-10", DS["TPD4E05"]))
    del esd
    d4 = ic(sh, "Power_Protection", "TPD1E05U06DPY", "D401", "TPD1E05U06", 297.18, 152.4,
            {1: "CARD_DETECT", 2: "GND"},
            fields=mfr("Texas Instruments", "TPD1E05U06DPYR", "1-ch ESD, 0.5 pF, +/-12 kV contact, X1SON 0.6x1 mm", DS["TPD4E05"]))
    d4.ref_at, d4.val_at = (297.18, 146.05), (297.18, 148.59)
    tp(sh, "TP401", "SD_SCK", 355.6, 142.24)
    tp(sh, "TP402", "SD_CS", 368.3, 142.24)
    notes(sh, 190.5, 149.86, ["SPI mode: DAT3 = /CS, CMD = MOSI, DAT0 = MISO.",
                             "47 k pull-ups on CMD/DAT0-3 (SD spec, unused DAT1/DAT2",
                             "must not float). Card detect switch to GND,",
                             "R411 pull-up -> CARD_DETECT low = card present.",
                             "C403 10 uF: card insertion / write peaks (~100 mA)."])
    notes(sh, 20.32, 142.24, [
        "DESIGN NOTES - MEMORY_STORAGE",
        "1. Separate SPI buses: SPI2 = F-RAM only (40 MHz capable, run at 20 MHz = 80 MHz/4), SPI1 = microSD only",
        "   (400 kHz during init, then up to 20 MHz). Each device has its own chip select.",
        "2. F-RAM write protection: /WP (PB2) blocks Status-Register writes when WPEN = 1; block protect bits BP1:0 set the",
        "   protected array quarter(s). Critical configuration lives in a protected block.",
        "3. ESD: U402 on the four microSD signals and D401 on CARD_DETECT, next to J401 (user-accessible connector).",
        "4. No microSD power switch in v1.0 (all MCU pins used): a hung card can only be reset by a board power cycle.",
    ])
    return sh


# =============================================================================  Sheet 05 RTC
def build_rtc():
    sh = Sheet("RTC", "Schematic/05_RTC.kicad_sch", "OBC - 05 RTC", page="6")
    sh.rect(20.32, 25.4, 198.12, 132.08, "MCP7940N I2C RTC (SOIC-8), I2C1, address 0x6F (fixed)")
    ic(sh, "Timer_RTC", "MCP7940N-xSN", "U501", "MCP7940N-I/SN", 106.68, 76.2,
       {1: "RTC_X1", 2: "RTC_X2", 3: "RTC_VBAT", 4: "GND", 5: "RTC_SDA", 6: "RTC_SCL", 7: "RTC_INT", 8: "+3V3_MAIN"},
       fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
       fields=mfr("Microchip", "MCP7940N-I/SN", "I2C RTCC 400 kHz, 64 B SRAM, VBAT switchover, MFP open drain, SOIC-8", DS["MCP7940N"]))
    y = sh.part("Device", "Crystal", "Y501", "32.768kHz", 45.72, 63.5, rot=90, fp="Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm",
                fields=mfr("Abracon", "ABS07-32.768KHZ-7-T", "32.768 kHz, CL 7 pF (MCP7940N optimised for 6-9 pF), ESR 70 kOhm max", DS["ABS07"]))
    sh.connect(y, {1: "RTC_X2", 2: "RTC_X1"})
    cap(sh, "C501", "8.2pF", 30.48, 88.9, "RTC_X1")
    cap(sh, "C502", "8.2pF", 60.96, 88.9, "RTC_X2")
    cap(sh, "C503", "100nF", 157.48, 45.72, "+3V3_MAIN")
    res(sh, "R502", "4.7k", 157.48, 76.2, "+3V3_MAIN", "RTC_SCL")
    res(sh, "R503", "4.7k", 170.18, 76.2, "+3V3_MAIN", "RTC_SDA")
    res(sh, "R504", "10k", 182.88, 76.2, "+3V3_MAIN", "RTC_INT")
    jp = sh.part("Jumper", "SolderJumper_2_Open", "JP501", "OPEN", 167.64, 109.22, fp=FP["JP_OPEN"],
                 fields=mfr("-", "-", "2-pad solder jumper, default OPEN (no part to buy)"))
    sh.connect(jp, {1: "RTC_INT", 2: "RTC_SQW"})
    tp(sh, "TP501", "RTC_INT", 187.96, 109.22)
    notes(sh, 22.86, 109.22, ["MFP is open drain: R504 pull-up -> RTC_INT (PA0, EXTI0/WKUP1).",
                              "MFP is either alarm output or square wave (one pin). Close JP501 to",
                              "also feed it to PA1 TIM2_CH2 (RTC_SQW) for frequency calibration."])
    sh.rect(200.66, 25.4, 381.0, 132.08, "BACKUP SUPPLY (option A: 0.1 F supercapacitor, no battery)")
    res(sh, "R501", "1k", 226.06, 45.72, "+3V3_MAIN", "VBAT_CHG", horiz=True)
    dd = sh.part("CubeSat_OBC", "BAT54_SOT23", "D501", "BAT54", 254.0, 45.72, rot=180,
                 fields=mfr("Diodes Inc.", "BAT54-7-F", "Schottky 30 V 200 mA, Vf 0.24 V @ 0.1 mA, IR 2 uA @ 25 V, SOT-23", DS["BAT54"]))
    sh.connect(dd, {1: "VBAT_CHG", 3: "RTC_VBAT", 2: "NC"})
    sc = sh.part("Device", "C_Polarized", "C504", "0.1F", 279.4, 66.04, fp="CubeSat_OBC:KEMET_FT_Radial_D11.5mm_P5.08mm",
                 fields=mfr("KEMET / YAGEO", "FT0H104ZF", "Supercapacitor 0.1 F -20/+80 %, 5.5 V, ESR 16 Ohm, D11.5 x 8.5 mm, pitch 5.08", DS["KEMET_FT"]))
    sh.connect(sc, {1: "RTC_VBAT", 2: "GND"})
    cap(sh, "C505", "100nF", 299.72, 66.04, "RTC_VBAT")
    flag(sh, "RTC_VBAT", 317.5, 58.42)
    tp(sh, "TP502", "RTC_VBAT", 332.74, 63.5)
    notes(sh, 203.2, 91.44, [
        "Charge path: +3V3_MAIN -> R501 1 k -> D501 BAT54 -> RTC_VBAT (~3.0 V).",
        "R501 limits inrush into the empty supercap to ~3 mA; D501 stops the cap",
        "back-feeding the 3.3 V rail when the board is off.",
        "VBAT range 1.3-5.5 V; switchover when VCC < VTRIP (~1.5 V).",
        "Hold time (3.0 V -> 1.3 V, C -20 %): >= 15 min with the 0.15 mA datasheet leakage;",
        "1.3 h at 25 uA, 4.6 h at 5 uA (assumed, must be measured). 24 h NOT claimed.",
        "C504 is POLARISED: pad 1 (square, +) to RTC_VBAT, sleeve - stripe to GND.",
    ])
    notes(sh, 20.32, 137.16, [
        "DESIGN NOTES - RTC",
        "1. MCP7940N on its own I2C1 bus (RTC_SCL PB6, RTC_SDA PB7) with 4.7 k pull-ups: a fault on the external",
        "   sensor bus cannot stop timekeeping access. Address 0x6F (RTCC) / 0x57 (EEPROM area not present on N version).",
        "2. 32.768 kHz crystal next to pins 1-2, guard ring to GND, no tracks under it. Digital trimming (OSCTRIM) in firmware.",
        "3. Battery-switchover: VBATEN bit must be set by firmware (RTCWKDAY bit 3).",
        "4. This external RTC is in addition to the STM32 internal RTC (LSE on sheet 03).",
    ])
    return sh


# =============================================================================  Sheet 06 COMMUNICATION
def build_comm():
    sh = Sheet("COMMUNICATION", "Schematic/06_COMMUNICATION.kicad_sch", "OBC - 06 COMMUNICATION", page="7")
    sh.rect(20.32, 25.4, 200.66, 137.16, "CAN: TCAN332 3.3 V transceiver, ESD, selectable 120 Ohm termination")
    ic(sh, "Interface_CAN_LIN", "TCAN332", "U601", "TCAN332DR", 76.2, 71.12,
       {1: "CAN_TX", 2: "GND", 3: "+3V3_MAIN", 4: "CAN_RX", 5: "NC", 6: "CAN_L", 7: "CAN_H", 8: "NC"},
       fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
       fields=mfr("Texas Instruments", "TCAN332DR", "3.3 V CAN transceiver, ISO 11898-2, up to 1 Mbit/s (classical CAN), +/-14 V bus fault, SOIC-8", DS["TCAN332"]))
    cap(sh, "C601", "100nF", 38.1, 45.72, "+3V3_MAIN")
    cap(sh, "C602", "1uF", 50.8, 45.72, "+3V3_MAIN")
    tvs = sh.part("Device", "D_TVS_Dual_AAC", "D601", "ESD2CAN24", 132.08, 88.9, fp="Package_TO_SOT_SMD:SOT-23",
                  fields=mfr("Texas Instruments", "ESD2CAN24DBZR", "2-ch CAN bus ESD, 24 V standoff, IEC 61000-4-2 +/-30 kV, SOT-23 (1 IO1, 2 IO2, 3 GND)", DS["ESD2CAN"]))
    sh.connect(tvs, {1: "CAN_H", 2: "CAN_L", 3: "GND"})
    res(sh, "R601", "120", 162.56, 55.88, "CAN_H", "CAN_TERM", spec="120 Ohm 1% 0.25W 1206", fp="R1206")
    jt = sh.part("Connector_Generic", "Conn_01x02", "JP601", "CAN_TERM", 162.56, 76.2, fp=FP["HDR2"],
                 fields=mfr("Generic (Samtec TSW-102-07-G-S + SNT-100-BK-G shunt)", "TSW-102-07-G-S",
                            "2-pin 2.54 mm header: fit shunt ONLY at a physical bus end"))
    sh.connect(jt, {1: "CAN_TERM", 2: "CAN_L"})
    for k, ref in enumerate(("J601", "J602")):
        jc = sh.part("Connector_Generic_MountingPin", "Conn_01x03_MountingPin", ref, "CAN_BUS_%d" % (k + 1),
                     180.34, 55.88 + k * 25.4, mirror=True, fp="Connector_JST:JST_GH_BM03B-GHS-TBT_1x03-1MP_P1.25mm_Vertical",
                     fields=mfr("JST", "BM03B-GHS-TBT(LF)(SN)", "GH 3-pin 1.25 mm: 1 CAN_H, 2 CAN_L, 3 GND; J601/J602 in parallel (daisy chain)", DS["JST_GH"]))
        sh.connect(jc, {1: "CAN_H", 2: "CAN_L", 3: "GND", "MP": "NC"})
    tp(sh, "TP601", "CAN_H", 109.22, 119.38)
    tp(sh, "TP602", "CAN_L", 121.92, 119.38)
    notes(sh, 22.86, 101.6, ["TCAN332: no standby pin (pins 5/8 NC).",
                             "CAN_TX/CAN_RX = bxCAN CAN1 (PB9/PB8).",
                             "Termination only with the JP601 shunt."])
    sh.rect(203.2, 25.4, 381.0, 137.16, "USB 2.0 FULL SPEED DEVICE (USB-C, no VBUS back-powering)")
    uc = sh.part("Connector", "USB_C_Receptacle_USB2.0_16P", "J603", "USB_C", 228.6, 81.28,
                 fp="Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal",
                 fields=mfr("GCT", "USB4105-GF-A", "USB-C receptacle USB 2.0, 16 pin, top mount, 5 A", DS["USB4105"]))
    sh.connect(uc, {"A4": "USB_VBUS", "A9": "USB_VBUS", "B4": "USB_VBUS", "B9": "USB_VBUS",
                    "A5": "USB_CC1", "B5": "USB_CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM",
                    "A8": "NC", "B8": "NC", "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "USB_SHIELD"})
    res(sh, "R602", "5.1k", 266.7, 111.76, "USB_CC1", "GND")
    res(sh, "R603", "5.1k", 276.86, 111.76, "USB_CC2", "GND")
    res(sh, "R606", "1M", 251.46, 124.46, "USB_SHIELD", "GND")
    cap(sh, "C605", "4.7nF", 241.3, 124.46, "USB_SHIELD")
    ic(sh, "Power_Protection", "USBLC6-2SC6", "U603", "USBLC6-2SC6", 312.42, 71.12,
       {1: "USB_DP", 6: "USB_DP", 3: "USB_DM", 4: "USB_DM", 2: "GND", 5: "USB_VBUS"},
       fields=mfr("STMicroelectronics", "USBLC6-2SC6", "2-line USB ESD, 3.5 pF, +/-8 kV contact, SOT-23-6", DS["USBLC6"]))
    cap(sh, "C603", "1uF", 340.36, 50.8, "USB_VBUS")
    res(sh, "R604", "22k", 353.06, 50.8, "USB_VBUS", "USB_VBUS_SENSE")
    res(sh, "R605", "33k", 353.06, 76.2, "USB_VBUS_SENSE", "GND")
    tp(sh, "TP603", "USB_VBUS", 365.76, 99.06)
    notes(sh, 287.02, 99.06, ["USB_VBUS goes ONLY to U603, C603 and the",
                              "R604/R605 divider (5 V -> 3.0 V on PA9):",
                              "it never reaches +5V_IN / +3V3_MAIN.",
                              "CC1/CC2 5.1 k to GND = UFP (device).",
                              "Shield: 1 M || 4.7 nF to GND.",
                              "D+/D- = PA12/PA11 direct (on-chip 1.5 k",
                              "pull-up, no series resistors - AN4879)."])
    sh.rect(20.32, 139.7, 200.66, 200.66, "UART CONNECTOR (USART2, 3.3 V TTL, FTDI TTL-232R-3V3 pin order)")
    ju = sh.part("Connector_Generic", "Conn_01x06", "J604", "UART", 147.32, 165.1, mirror=True, fp=FP["HDR6"],
                 fields=mfr("Generic (Samtec TSW-106-07-G-S)", "TSW-106-07-G-S", "6-pin 2.54 mm header, FTDI cable pinout: 1 GND, 2 CTS#, 3 VCC (not connected), 4 TXD (cable out), 5 RXD (cable in), 6 RTS#"))
    sh.connect(ju, {1: "GND", 2: "NC", 3: "NC", 4: "UART_RX_C", 5: "UART_TX_C", 6: "NC"})
    res(sh, "R607", "100", 76.2, 160.02, "UART_TX", "UART_TX_C", horiz=True)
    res(sh, "R608", "100", 76.2, 175.26, "UART_RX_C", "UART_RX", horiz=True)
    notes(sh, 22.86, 185.42, ["100 Ohm series resistors limit fault current into the MCU.",
                              "Cable VCC pin 3 is NOT connected: the cable cannot power the board."])
    notes(sh, 203.2, 142.24, [
        "DESIGN NOTES - COMMUNICATION",
        "1. CAN: TCAN332 is a classical CAN transceiver (no CAN FD needed: bxCAN). 500 kbit/s default.",
        "   Linear bus, stubs < 0.3 m, 120 Ohm at each physical end only (JP601).",
        "2. D601 ESD2CAN24 next to J601/J602; TCAN332 bus pins tolerate +/-14 V.",
        "3. USB: 90 Ohm differential pair, short, over unbroken GND, U603 next to J603.",
        "4. VBUS sensing: PA9 read as GPIO / OTG VBUS detect (divider keeps it < 3.6 V).",
        "5. UART J604: USART2 115200 8N1 default for debug and telemetry.",
    ])
    return sh


# =============================================================================  Sheet 07 DEBUG_PROGRAMMING
def build_debug():
    sh = Sheet("DEBUG_PROGRAMMING", "Schematic/07_DEBUG_PROGRAMMING.kicad_sch", "OBC - 07 DEBUG_PROGRAMMING", page="8")
    sh.rect(20.32, 25.4, 182.88, 116.84, "SWD: ARM Cortex 10-pin 1.27 mm (Samtec FTSH-105-01-L-DV-K)")
    ic(sh, "Connector", "Conn_ARM_JTAG_SWD_10", "J701", "SWD", 76.2, 71.12,
       {1: "+3V3_MAIN", 2: "SWDIO", 3: "GND", 4: "SWCLK", 5: "GND", 6: "SWO", 7: "NC", 8: "NC", 9: "GND", 10: "NRST"},
       fp="Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
       fields=mfr("Samtec", "FTSH-105-01-L-DV-K", "2x5 1.27 mm SMT header, keyed, ARM Cortex debug pinout", DS["FTSH"]))
    tp(sh, "TP701", "SWDIO", 132.08, 63.5)
    tp(sh, "TP702", "SWCLK", 144.78, 63.5)
    notes(sh, 22.86, 101.6, ["Pin 1 VTref = +3V3_MAIN (probe level sense only, probe does not power the board).",
                             "Pin 6 SWO = PB3, pin 10 nRESET = NRST, pin 7 key, pin 8 TDI not used."])
    sh.rect(185.42, 25.4, 381.0, 116.84, "DEBUG UART + BOOTLOADER JUMPER")
    jd = sh.part("Connector_Generic", "Conn_01x03", "J702", "DBG_UART", 279.4, 50.8, mirror=True, fp=FP["HDR3"],
                 fields=mfr("Generic (Samtec TSW-103-07-G-S)", "TSW-103-07-G-S", "3-pin 2.54 mm header: 1 GND, 2 DBG_UART_TX (MCU out), 3 DBG_UART_RX (MCU in)"))
    sh.connect(jd, {1: "GND", 2: "DBG_UART_TX", 3: "DBG_UART_RX"})
    jb = sh.part("Connector_Generic", "Conn_01x02", "JP701", "BOOT0", 279.4, 83.82, mirror=True, fp=FP["HDR2"],
                 fields=mfr("Generic (Samtec TSW-102-07-G-S + shunt)", "TSW-102-07-G-S", "2-pin header: shunt fitted = BOOT0 high = system bootloader"))
    sh.connect(jb, {1: "+3V3_MAIN", 2: "BOOT0"})
    tp(sh, "TP703", "BOOT0", 322.58, 99.06)
    notes(sh, 187.96, 101.6, ["J702: USART3 (PC4 TX / PC5 RX), optional second debug console.",
                              "JP701 + reset = ROM bootloader (USART / USB DFU) for recovery."])
    notes(sh, 20.32, 124.46, [
        "DESIGN NOTES - DEBUG_PROGRAMMING",
        "1. Standard ARM 10-pin Cortex debug pinout (ST-LINK V3 / J-Link with 1.27 mm cable).",
        "2. SWD pins PA13/PA14 are reserved (never reused as GPIO).",
        "3. Programming test points: TP701 SWDIO, TP702 SWCLK, TP703 BOOT0, TP301 NRST (sheet 03).",
    ])
    return sh


# =============================================================================  Sheet 08 SENSOR_INTERFACES
def build_sensor():
    sh = Sheet("SENSOR_INTERFACES", "Schematic/08_SENSOR_INTERFACES.kicad_sch", "OBC - 08 SENSOR_INTERFACES", page="9")
    sh.rect(20.32, 25.4, 157.48, 101.6, "J801 MAGNETOMETER BOARD (Project 04 J2: JST GH 6-pin)")
    jm = sh.part("Connector_Generic_MountingPin", "Conn_01x06_MountingPin", "J801", "MAG_IF", 101.6, 60.96, mirror=True,
                 fp="Connector_JST:JST_GH_BM06B-GHS-TBT_1x06-1MP_P1.25mm_Vertical",
                 fields=mfr("JST", "BM06B-GHS-TBT(LF)(SN)", "GH 6-pin 1.25 mm, same pin order as Project 04 J2 OBC_IF", DS["JST_GH"]))
    sh.connect(jm, {1: "SENS_3V3", 2: "SENSOR_SCL", 3: "GND", 4: "SENSOR_SDA", 5: "SENSOR_INT_MAG", 6: "GND", "MP": "NC"})
    notes(sh, 22.86, 81.28, ["1 +3V3 (sensor JP1 default open) | 2 SCL | 3 GND", "4 SDA | 5 MAG_INT | 6 GND (Project 04 netlist)"])
    sh.rect(160.02, 25.4, 381.0, 132.08, "J802 MULTI-SENSOR BOARD (Project 05 J2: JST GH 15-pin)")
    js = sh.part("Connector_Generic_MountingPin", "Conn_01x15_MountingPin", "J802", "MULTI_SENSOR_IF", 254.0, 78.74, mirror=True,
                 fp="Connector_JST:JST_GH_BM15B-GHS-TBT_1x15-1MP_P1.25mm_Vertical",
                 fields=mfr("JST", "BM15B-GHS-TBT(LF)(SN)", "GH 15-pin 1.25 mm, same pin order as Project 05 J2 OBC_IF", DS["JST_GH"]))
    sh.connect(js, {1: "SENS_3V3", 2: "GND", 3: "SENSOR_SCL", 4: "SENSOR_SDA", 5: "GND", 6: "SENSOR_SPI_SCK",
                    7: "SENSOR_SPI_MOSI", 8: "SENSOR_SPI_MISO", 9: "GND", 10: "SENSOR_CS_ACC", 11: "SENSOR_CS_GYRO",
                    12: "SENSOR_INT_IMU1", 13: "SENSOR_INT_IMU2", 14: "SENSOR_INT_TEMP", 15: "GND", "MP": "NC"})
    notes(sh, 162.56, 116.84, ["Pin order = Project 05 netlist: 1 +3V3, 2 GND, 3 SCL, 4 SDA, 5 GND, 6 SCK, 7 MOSI, 8 MISO,",
                               "9 GND, 10 CS_ACC, 11 CS_GYRO, 12 INT1, 13 INT2(INT3 pin), 14 TEMP_ALERT, 15 GND."])
    sh.rect(20.32, 104.14, 157.48, 172.72, "SENSOR SUPPLY + OPTIONAL PULL-UPS")
    jp = sh.part("Jumper", "SolderJumper_2_Bridged", "JP801", "BRIDGED", 50.8, 121.92, fp=FP["JP_BRIDGED"],
                 fields=mfr("-", "-", "2-pad solder jumper, default BRIDGED: cut to stop powering sensor boards from the OBC"))
    sh.connect(jp, {1: "+3V3_MAIN", 2: "SENS_3V3"})
    cap(sh, "C801", "10uF", 76.2, 121.92, "SENS_3V3")
    cap(sh, "C802", "100nF", 88.9, 121.92, "SENS_3V3")
    tp(sh, "TP804", "SENS_3V3", 101.6, 124.46)
    res(sh, "R801", "4.7k", 121.92, 124.46, "+3V3_MAIN", "SENSOR_SCL", dnp=True)
    res(sh, "R802", "4.7k", 137.16, 124.46, "+3V3_MAIN", "SENSOR_SDA", dnp=True)
    notes(sh, 22.86, 147.32, ["R801/R802 DNP: the sensor boards already pull up (2.7 k mag, 2.2 k multi-sensor);",
                              "both together = 1.21 k -> 2.7 mA sink < 3 mA (I2C Fm). Fit only if no sensor board",
                              "with pull-ups is connected. Sensor boards use their own JP1 (default open):",
                              "SENS_3V3 is only used if JP1 is closed on the sensor board."])
    sh.rect(160.02, 134.62, 381.0, 210.82, "ESD PROTECTION AT THE CONNECTORS")
    esd_map = [("U801", {1: "SENSOR_SCL", 2: "SENSOR_SDA", 4: "SENSOR_INT_MAG", 5: "SENSOR_SPI_SCK"}),
               ("U802", {1: "SENSOR_SPI_MOSI", 2: "SENSOR_SPI_MISO", 4: "SENSOR_CS_ACC", 5: "SENSOR_CS_GYRO"}),
               ("U803", {1: "SENSOR_INT_IMU1", 2: "SENSOR_INT_IMU2", 4: "SENSOR_INT_TEMP", 5: "NC"})]
    for k, (ref, m) in enumerate(esd_map):
        nets = dict(m)
        nets.update({3: "GND", 8: "GND", 6: "NC", 7: "NC", 9: "NC", 10: "NC"})
        ic(sh, "Power_Protection", "TPD4E05U06DQA", ref, "TPD4E05U06", 200.66 + k * 71.12, 165.1, nets,
           fields=mfr("Texas Instruments", "TPD4E05U06DQAR", "4-ch ESD, 0.5 pF, +/-12 kV contact, USON-10", DS["TPD4E05"]))
    tp(sh, "TP801", "SENSOR_SCL", 223.52, 182.88)
    tp(sh, "TP802", "SENSOR_SDA", 236.22, 182.88)
    tp(sh, "TP803", "SENSOR_SPI_SCK", 248.92, 182.88)
    notes(sh, 20.32, 180.34, [
        "DESIGN NOTES - SENSOR_INTERFACES",
        "1. I2C2 (SENSOR_SCL/SDA) is shared by the magnetometer (0x30), BME280 (0x76) and TMP117 (0x48): no conflicts.",
        "2. SPI3 + two chip selects for the BMI088 (accelerometer / gyroscope). The brief's single SENSOR_CS / SENSOR_INT",
        "   became SENSOR_CS_ACC/GYRO and SENSOR_INT_MAG/IMU1/IMU2/TEMP because the real boards need them.",
        "3. Cables: JST GH pre-crimped 1:1 (pin n -> pin n). Pin 1 = +3V3 on every board.",
        "4. 11 signals ESD-protected (U801-U803) next to the connectors.",
    ])
    return sh


# =============================================================================  Sheet 09 EXPANSION_CONNECTORS
def build_exp():
    sh = Sheet("EXPANSION_CONNECTORS", "Schematic/09_EXPANSION_CONNECTORS.kicad_sch", "OBC - 09 EXPANSION_CONNECTORS", page="10")
    sh.rect(20.32, 25.4, 236.22, 152.4, "J901 GENERAL EXPANSION / FUTURE TELEMETRY & COMMUNICATION BOARD (2x10 2.54 mm)")
    j = sh.part("Connector_Generic", "Conn_02x10_Odd_Even", "J901", "EXPANSION", 152.4, 81.28,
                fp="Connector_PinHeader_2.54mm:PinHeader_2x10_P2.54mm_Vertical",
                fields=mfr("Samtec", "TSW-110-07-G-D", "2x10 2.54 mm header (mates SSW-110-01-G-D)"))
    sh.connect(j, {1: "+3V3_MAIN", 2: "+3V3_MAIN", 3: "GND", 4: "GND", 5: "EXP_UART_TX_C", 6: "EXP_UART_RX_C",
                   7: "SENSOR_SCL", 8: "SENSOR_SDA", 9: "CAN_H", 10: "CAN_L", 11: "EXP_GPIO1_C", 12: "EXP_GPIO2_C",
                   13: "EXP_GPIO3_C", 14: "GND", 15: "GND", 16: "GND", 17: "+5V_EXP", 18: "+5V_EXP", 19: "GND", 20: "GND"})
    res(sh, "R905", "100", 50.8, 55.88, "EXP_UART_TX", "EXP_UART_TX_C", horiz=True)
    res(sh, "R906", "100", 50.8, 66.04, "EXP_UART_RX_C", "EXP_UART_RX", horiz=True)
    res(sh, "R901", "100", 50.8, 81.28, "EXP_GPIO1", "EXP_GPIO1_C", horiz=True)
    res(sh, "R902", "100", 50.8, 91.44, "EXP_GPIO2", "EXP_GPIO2_C", horiz=True)
    res(sh, "R903", "100", 50.8, 101.6, "EXP_GPIO3", "EXP_GPIO3_C", horiz=True)
    jp = sh.part("Jumper", "SolderJumper_2_Open", "JP901", "OPEN", 50.8, 124.46, fp=FP["JP_OPEN"],
                 fields=mfr("-", "-", "2-pad solder jumper, default OPEN: close to pass +5V_IN to J901 pins 17/18"))
    sh.connect(jp, {1: "+5V_IN", 2: "+5V_EXP"})
    notes(sh, 182.88, 50.8, ["1,2 +3V3_MAIN    3,4 GND",
                             "5 EXP_UART_TX   6 EXP_UART_RX (LPUART1)",
                             "7 SENSOR_SCL    8 SENSOR_SDA",
                             "9 CAN_H        10 CAN_L",
                             "11 GPIO1 (PC3) 12 GPIO2 (PA8)",
                             "13 GPIO3 (PA10) 14 GND",
                             "15,16 GND      17,18 +5V_EXP (JP901)",
                             "19,20 GND"])
    sh.rect(238.76, 25.4, 381.0, 152.4, "PDU INTERFACE + MECHANICAL")
    notes(sh, 241.3, 35.56, [
        "PDU (Project 03) -> OBC power: PDU J3 PAYLOAD_5V (JST XH 2-pin:",
        "pin 1 +5V_MAIN, pin 2 GND) -> OBC J101 (sheet 01) pin 1 +5V_IN, pin 2 GND.",
        "The PDU has no data or enable signals; its 5 V is monitored",
        "on VIN_SENSE (PC2 ADC). PDU J4 OBC_3V3 is NOT used by this OBC",
        "(the brief specifies a 5 V input with local regulation).",
        "",
        "Budget check: OBC worst case 0.33 A from 5 V < PDU 400 mA limit,",
        "but leaves only ~70 mA for the 5 V payload output J3 shares.",
        "",
        "H1-H4: M3 mounting holes (3.2 mm, NPTH, not grounded)",
        "on a 90 x 96 mm CubeSat-style board."])
    for k in range(4):
        sh.part("Mechanical", "MountingHole", "H%d" % (901 + k), "M3", 251.46 + k * 25.4, 116.84,
                fp="MountingHole:MountingHole_3.2mm_M3",
                fields=mfr("-", "-", "M3 clearance hole, NPTH 3.2 mm"))
    notes(sh, 20.32, 157.48, [
        "DESIGN NOTES - EXPANSION_CONNECTORS",
        "1. J901 carries the subsystem bus (CAN_H/CAN_L, sensor I2C, a UART) for the future telemetry & communication board.",
        "2. All MCU GPIO/UART lines leave through 100 Ohm series resistors (fault-current limiting).",
        "3. +5V_EXP is disconnected by default (JP901 open) so a fault on the expansion board cannot load the PDU 5 V rail.",
        "4. +3V3_MAIN on pins 1/2: expansion load must stay within the 100 mA allowance in the power budget.",
    ])
    return sh


# =============================================================================  ROOT
SHEETS = [
    ("POWER_INPUT", build_power, "01"), ("MCU_CORE", build_mcu, "02"), ("CLOCK_RESET", build_clock, "03"),
    ("MEMORY_STORAGE", build_memory, "04"), ("RTC", build_rtc, "05"), ("COMMUNICATION", build_comm, "06"),
    ("DEBUG_PROGRAMMING", build_debug, "07"), ("SENSOR_INTERFACES", build_sensor, "08"),
    ("EXPANSION_CONNECTORS", build_exp, "09"),
]


def sheet_symbol(root, child, x, y, w, pins_left, pins_right, page):
    h = max(len(pins_left), len(pins_right)) * 2.54 + 5.08
    su = uid("sheetsym", child.key)
    child.path = "/%s/%s" % (ROOT_UUID, su)
    s = "\t(sheet (at %s %s) (size %s %s) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (fields_autoplaced yes)\n" % (
        f(x), f(y), f(w), f(h))
    s += "\t\t(stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0.0000)) (uuid %s)\n" % q(su)
    s += "\t\t(property \"Sheetname\" %s (at %s %s 0) %s)\n" % (q(child.key), f(x), f(y - 0.7116), eff("left bottom"))
    s += "\t\t(property \"Sheetfile\" %s (at %s %s 0) %s)\n" % (q(child.filename), f(x), f(y + h + 0.5884), eff("left top"))
    for side, plist in (("left", pins_left), ("right", pins_right)):
        for k, name in enumerate(plist):
            py = y + 5.08 + 2.54 * k
            typ = child.shape(name)
            if side == "right":
                px, ang, j = x + w, 0, "right"
                root.wire((px, py), (px + 2.54, py))
                root.label(name, (px + 2.54, py), 0)
            else:
                px, ang, j = x, 180, "left"
                root.wire((px, py), (px - 2.54, py))
                root.label(name, (px - 2.54, py), 180)
            s += "\t\t(pin %s %s (at %s %s %d) (uuid %s) %s)\n" % (q(name), typ, f(px), f(py), ang, q(uid("sp", child.key, name)), eff(j))
    s += "\t\t(instances (project %s (path %s (page %s))))\n\t)" % (q(PROJECT), q("/" + ROOT_UUID), q(page))
    root.sheets.append(s)
    return h


def build_root(subs):
    root = Sheet("root", PROJECT + ".kicad_sch", "CubeSat OBC & Data Handling Board - 00 ROOT", paper="A2")
    by = {s.key: s for s in subs}
    mcu = by["MCU_CORE"]
    left = ["POWER_INPUT", "CLOCK_RESET", "MEMORY_STORAGE", "RTC"]
    right = ["COMMUNICATION", "DEBUG_PROGRAMMING", "SENSOR_INTERFACES", "EXPANSION_CONNECTORS"]
    order = lambda s: sorted(s)
    mleft = order(set().union(*[by[k].hier & mcu.hier for k in left]))
    mright = order(mcu.hier - set(mleft))
    pages = {k: str(int(n) + 1) for k, _, n in SHEETS}
    sheet_symbol(root, mcu, 254.0, 76.2, 76.2, mleft, mright, pages["MCU_CORE"])
    y = 50.8
    for k in left:
        h = sheet_symbol(root, by[k], 127.0, y, 63.5, [], order(by[k].hier), pages[k])
        y += h + 20.32
    y = 50.8
    for k in right:
        h = sheet_symbol(root, by[k], 419.1, y, 63.5, order(by[k].hier), [], pages[k])
        y += h + 20.32
    root.text("CUBESAT ON-BOARD COMPUTER (OBC) & DATA HANDLING BOARD - v1.0", 20.32, 17.78, size=3.0, bold=True)
    root.text("Educational design for a small Earth-observation CubeSat. NOT space qualified, NOT radiation tolerant, NOT flight ready.\n"
              "Sheet pins carry every signal between sheets; the rails +5V_IN, +3V3_MAIN and GND are global power symbols.",
              20.32, 25.4, size=1.5)
    root.text("SYSTEM ARCHITECTURE\n"
              "PDU J3 +5 V -> [01 POWER_INPUT] PTC, TVS, P-FET, ferrite -> TPS62162 buck -> +3V3_MAIN (1 A)\n"
              "+3V3_MAIN -> STM32L476RG [02], F-RAM + microSD [04], MCP7940N [05], TCAN332 + USB ESD [06],\n"
              "             SWD [07], sensor connectors [08], expansion header [09]\n"
              "[03] HSE 16 MHz / LSE 32.768 kHz / reset    [05] RTC on I2C1 + supercap backup\n"
              "[04] SPI1 microSD (Molex 104031-0811)  SPI2 F-RAM CY15B104Q (4 Mbit)\n"
              "[06] bxCAN -> TCAN332 -> CAN_H/CAN_L (J601/J602, J901)  USB FS device (USB-C)  USART2 (J604)\n"
              "[07] ARM 10-pin SWD, USART3 debug header, BOOT0 jumper\n"
              "[08] I2C2 + SPI3 + 4 interrupts -> magnetometer board (GH-6) and multi-sensor board (GH-15)\n"
              "[09] 2x10 expansion header (CAN, I2C, LPUART1, 3 GPIO, 3.3 V, optional 5 V), PDU interface notes, mounting",
              20.32, 290.0, size=1.5)
    root.text("POWER DISTRIBUTION (global rails)\n"
              "+5V_IN     sheet 01 (after Q101) -> U101 buck, VIN_SENSE divider, JP901 (sheet 09)\n"
              "+3V3_MAIN  sheet 01 (U101 + L101) -> every sheet; LED D102\n"
              "GND        common ground: L2 plane on the PCB\n"
              "Worst-case 3.3 V load 410 mA incl. 30 % margin (435 mA in a CAN bus fault); max 0.33 A from the 5 V input.",
              20.32, 345.0, size=1.5)
    return root


def write_project(out):
    pro = {
        "board": {"design_settings": {}},
        "boards": [],
        "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
        "meta": {"filename": PROJECT + ".kicad_pro", "version": 3},
        "net_settings": {"classes": [{"name": "Default", "clearance": 0.15, "track_width": 0.2,
                                      "via_diameter": 0.6, "via_drill": 0.3, "wire_width": 6,
                                      "bus_width": 12, "line_style": 0, "schematic_color": "rgba(0, 0, 0, 0.000)",
                                      "pcb_color": "rgba(0, 0, 0, 0.000)", "diff_pair_gap": 0.2,
                                      "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
                                      "microvia_diameter": 0.3, "microvia_drill": 0.1, "priority": 2147483647}],
                         "meta": {"version": 4}},
        "pcbnew": {"last_paths": {}, "page_layout_descr_file": ""},
        "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
        "sheets": [[ROOT_UUID, "Root"]] + [[uid("sheetsym", k), k] for k, _, _ in SHEETS],
        "text_variables": {},
    }
    path = os.path.join(out, PROJECT + ".kicad_pro")
    if os.path.exists(path):
        # keep settings a previous PCB step or the GUI added (board design rules, net classes)
        old = json.load(open(path, encoding="utf-8"))
        old["sheets"] = pro["sheets"]
        pro = old
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(pro, fh, indent=2)
    with open(os.path.join(out, "sym-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(sym_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_OBC")(type "KiCad")'
                 '(uri "${KIPRJMOD}/Libraries/Symbols/CubeSat_OBC.kicad_sym")(options "")'
                 '(descr "Project symbols: CY15B104Q-LHXI F-RAM, BAT54 SOT-23"))\n)\n')
    with open(os.path.join(out, "fp-lib-table"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write('(fp_lib_table\n\t(version 7)\n\t(lib (name "CubeSat_OBC")(type "KiCad")'
                 '(uri "${KIPRJMOD}/Libraries/Footprints/CubeSat_OBC.pretty")(options "")'
                 '(descr "Project footprints: Infineon TDFN-8 5x6, KEMET FT supercap"))\n)\n')


def main(root_dir):
    kp = os.path.join(root_dir, "01_KiCad_Project")
    K.CUSTOM_LIBS["CubeSat_OBC"] = os.path.join(kp, "Libraries", "Symbols", "CubeSat_OBC.kicad_sym")
    subs = [fn() for _, fn, _ in SHEETS]
    # nets used on more than one sheet become hierarchical
    count = {}
    for s in subs:
        for n in s.nets - set(POWER):
            count[n] = count.get(n, 0) + 1
    for s in subs:
        s.hier = {n for n in s.nets if count.get(n, 0) > 1}
    single = sorted(n for n, c in count.items() if c == 1)
    root = build_root(subs)
    os.makedirs(os.path.join(kp, "Schematic"), exist_ok=True)
    for sh in subs + [root]:
        cm = ("Sheet %s" % sh.title.split(" - ")[-1], "Parent: ROOT (" + PROJECT + ".kicad_sch)") if sh.key != "root" else (
            "Sheet 00 ROOT - system architecture", "Hierarchical sheets 01-09")
        with open(os.path.join(kp, sh.filename), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(sh.render(cm))
        print("wrote %-45s %3d symbols %3d labels %2d hier nets" % (sh.filename, len(sh.parts), len(sh.labels), len(sh.hier)))
    write_project(kp)
    print("sheet-local nets:", len(single))


if __name__ == "__main__":
    main(sys.argv[1])
