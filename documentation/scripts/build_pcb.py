"""
CubeSat OBC - PCB builder (KiCad 9 pcbnew python).

Run with KiCad's python:
    "C:/Program Files/KiCad/9.0/bin/python.exe" build_pcb.py <project_root> [--no-route]

Steps: read the schematic netlist (06_Exports/CubeSat_OBC.net), create a 4-layer board,
load every footprint from the libraries named in the schematic, place it (PLACEMENT table),
assign pad nets and schematic paths (for DRC schematic parity), add mounting holes,
plane zones and silkscreen, route with route_pcb.py, fill zones and save
01_KiCad_Project/CubeSat_OBC.kicad_pcb.
"""
import os
import sys
import math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kisexpr as K          # noqa: E402
import pcbnew                # noqa: E402

SYS_FP = r"C:/Program Files/KiCad/9.0/share/kicad/footprints"
OX, OY = 100.0, 100.0        # board origin in the KiCad page
BW, BH = 90.17, 95.89        # 1U CubeSat PC/104-size card outline (mm)


def mm(v):
    return pcbnew.FromMM(v)


def V(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


# ---------------------------------------------------------------------------- placement
# ref: (x, y, rotation_deg) in board coordinates (mm from the top-left corner, y down). All parts on top.
PLACEMENT = {
    # --- 01 POWER_INPUT (top-left band)
    "J101": (12.0, 11.0, 0), "F101": (19.5, 6.5, 0), "D101": (20.0, 13.0, 180), "Q101": (26.5, 8.0, 90),
    "R101": (26.5, 14.0, 90), "C101": (32.0, 6.5, 0), "C102": (32.0, 10.5, 0), "FB101": (36.5, 8.5, 0),
    "C103": (41.0, 6.5, 0), "C104": (41.0, 10.5, 0), "R102": (45.5, 13.5, 0), "U101": (46.5, 8.5, 0),
    "L101": (52.5, 8.5, 0), "C105": (57.5, 5.5, 90), "C106": (60.5, 5.5, 90), "C107": (58.5, 11.5, 0),
    "R104": (45.5, 16.5, 0), "R103": (51.0, 15.0, 0), "D102": (55.5, 15.0, 0),
    "R105": (31.0, 15.0, 0), "R106": (31.0, 18.0, 0), "C110": (35.0, 16.5, 90),
    "TP101": (38.5, 13.0, 0), "TP102": (63.0, 11.0, 0), "TP103": (5.5, 17.0, 0),
    # --- 02 MCU_CORE (centre)
    "U201": (45.0, 46.0, 0),
    "C201": (45.0 + 0.0, 55.0, 0), "C202": (55.0, 52.0, 90), "C203": (37.5, 37.5, 0),
    "C204": (41.0, 34.5, 0), "C205": (52.0, 37.5, 0), "C206": (40.8, 37.2, 90),
    "FB201": (33.6, 52.6, 90), "C207": (36.5, 52.5, 0), "C208": (36.5, 55.0, 0),
    "R201": (44.5, 34.5, 0), "R209": (66.0, 20.5, 0), "R210": (66.0, 23.5, 0),
    "D201": (70.5, 20.5, 0), "D202": (70.5, 23.5, 0),
    # --- 03 CLOCK_RESET (left of the MCU)
    "Y301": (34.3, 47.6, 0), "C301": (30.6, 46.4, 180), "C302": (30.6, 48.8, 180),
    "Y302": (34.2, 42.0, 0), "C303": (34.9, 39.6, 180), "C304": (31.4, 39.6, 180),
    "SW301": (25.5, 53.0, 0), "C305": (30.0, 52.0, 90), "TP301": (25.5, 58.0, 0),
    # --- 04 MEMORY_STORAGE (F-RAM right of the MCU, microSD bottom-left)
    "U401": (64.0, 52.0, 0), "R401": (64.0, 45.0, 0), "R402": (64.0, 59.0, 0), "R403": (69.5, 59.0, 0),
    "C401": (69.5, 49.5, 90), "C402": (72.0, 49.5, 90), "TP403": (58.5, 60.0, 0), "TP404": (60.0, 43.0, 0),
    "J401": (17.0, 87.5, 0), "U402": (24.5, 80.5, 0), "D401": (4.5, 80.0, 90),
    "R404": (27.0, 75.0, 90), "R405": (29.5, 75.0, 90), "R406": (32.0, 75.0, 90), "R407": (34.5, 75.0, 90),
    "R408": (37.0, 75.0, 90), "R411": (4.5, 76.0, 90), "C403": (28.5, 89.0, 90), "C404": (31.5, 89.0, 90),
    "TP401": (34.5, 85.0, 0), "TP402": (37.5, 85.0, 0),
    # --- 05 RTC (left column)
    "U501": (14.0, 50.0, 0), "Y501": (8.0, 48.5, 270), "C501": (5.0, 46.0, 0), "C502": (5.0, 51.5, 0),
    "C503": (14.0, 44.0, 0), "R502": (19.5, 43.5, 90), "R503": (22.0, 43.5, 90), "R504": (24.5, 43.5, 90),
    "JP501": (20.0, 57.5, 0), "R501": (8.0, 57.0, 0), "D501": (13.0, 58.0, 0), "C504": (12.0, 68.0, 0),
    "C505": (17.5, 56.0, 90), "TP501": (24.5, 61.0, 0), "TP502": (21.0, 65.0, 0),
    # --- 06 COMMUNICATION (CAN left, USB top, UART bottom-right)
    "U601": (16.0, 31.0, 0), "C601": (16.0, 25.5, 0), "C602": (20.5, 25.5, 0), "D601": (11.5, 38.5, 0),
    "R601": (13.0, 22.0, 0), "JP601": (6.0, 22.0, 90),
    "J601": (4.5, 30.0, 270), "J602": (4.5, 40.0, 270),
    "J603": (70.0, 0.0, 180), "U603": (70.0, 13.0, 0), "R602": (63.0, 15.5, 90), "R603": (77.0, 15.5, 90),
    "R604": (75.5, 21.0, 0), "R605": (75.5, 24.0, 0), "C603": (79.5, 10.5, 90), "R606": (61.0, 1.8, 0), "C605": (79.0, 1.8, 0),
    "J604": (74.5, 92.0, 270), "R607": (76.0, 86.5, 0), "R608": (80.0, 86.5, 0),
    "TP601": (10.5, 26.5, 0), "TP602": (11.0, 45.0, 0), "TP603": (82.0, 22.0, 0),
    # --- 07 DEBUG_PROGRAMMING (SWD top-right, debug UART bottom)
    "J701": (82.5, 30.5, 0), "J702": (40.0, 64.0, 90), "JP701": (40.0, 30.0, 90),
    "TP701": (74.5, 33.0, 0), "TP702": (74.5, 29.0, 0), "TP703": (35.5, 30.0, 0),
    # --- 08 SENSOR_INTERFACES (right edge)
    "J802": (86.0, 50.0, 270), "J801": (86.0, 68.5, 270),
    "U801": (77.0, 41.0, 180), "U802": (77.0, 50.0, 180), "U803": (77.0, 59.0, 180),
    "JP801": (77.5, 69.5, 90), "C801": (78.5, 77.5, 0), "C802": (74.0, 77.5, 0),
    "R801": (72.5, 64.5, 90), "R802": (75.0, 64.5, 90),
    "TP801": (70.5, 69.5, 0), "TP802": (72.0, 73.0, 0), "TP803": (68.5, 73.0, 0), "TP804": (80.5, 63.0, 0),
    # --- 09 EXPANSION (bottom edge)
    "J901": (53.0, 90.0, 270), "R901": (44.0, 81.0, 0), "R902": (48.0, 81.0, 0), "R903": (52.0, 81.0, 0),
    "R905": (56.0, 81.0, 0), "R906": (60.0, 81.0, 0), "JP901": (64.0, 84.0, 0),
    "H901": (4.0, 4.0, 0), "H902": (86.17, 4.0, 0), "H903": (4.0, 91.89, 0), "H904": (86.17, 91.89, 0),
}

# nets that carry supply current: wider tracks (router uses this list)
POWER_NETS = {"+5V_IN", "/POWER_INPUT/VIN_CONN", "/POWER_INPUT/VIN_FUSED", "/POWER_INPUT/VIN_BUCK",
              "/POWER_INPUT/SW_NODE", "/EXPANSION_CONNECTORS/+5V_EXP", "/COMMUNICATION/USB_VBUS"}
PLANE_NETS = {"GND": "In1.Cu", "+3V3_MAIN": "In2.Cu"}


def read_netlist(path):
    t = K.parse(open(path, encoding="utf-8").read())
    comps = {}
    for c in K.find(K.find1(t, "components"), "comp"):
        ref = K.find1(c, "ref")[1]
        fp = K.find1(c, "footprint")[1]
        val = K.find1(c, "value")[1]
        sp = K.find1(c, "sheetpath")
        sheet_ts = K.find1(sp, "tstamps")[1]
        sheet_nm = K.find1(sp, "names")[1]
        sym_ts = K.find1(c, "tstamps")[1]
        props = {}
        for pr in K.find(c, "property"):
            nm = K.find1(pr, "name")[1]
            v = K.find1(pr, "value")
            props[nm] = v[1] if v else ""
        comps[ref] = dict(fp=fp, value=val, path=sheet_ts + sym_ts, sheet=sheet_nm, props=props)
    nets = {}
    pad_net = {}
    for n in K.find(K.find1(t, "nets"), "net"):
        name = K.find1(n, "name")[1]
        nodes = [(K.find1(x, "ref")[1], K.find1(x, "pin")[1]) for x in K.find(n, "node")]
        nets[name] = nodes
        for r, p in nodes:
            pad_net[(r, p)] = name
    return comps, nets, pad_net


def short_name(name):
    """Netlist names carry the sheet path for local nets; the board keeps them unchanged."""
    return name


def setup_board(board):
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetCopperLayerCount(4)
    for lid, nm in ((pcbnew.F_Cu, "F.Cu"), (pcbnew.In1_Cu, "In1.Cu"), (pcbnew.In2_Cu, "In2.Cu"), (pcbnew.B_Cu, "B.Cu")):
        board.SetLayerName(lid, nm)
    board.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER)
    board.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
    ds.m_TrackMinWidth = mm(0.15)
    ds.m_MinClearance = mm(0.15)
    ds.m_ViasMinSize = mm(0.5)
    ds.m_ViasMinAnnularWidth = mm(0.1)
    ds.m_MinThroughDrill = mm(0.25)   # U101 library footprint has 0.25 mm thermal vias
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_HoleClearance = mm(0.25)
    ds.m_HoleToHoleMin = mm(0.25)
    ds.m_SilkClearance = mm(0.0)
    ds.m_MinSilkTextHeight = mm(0.8)
    ds.m_MinSilkTextThickness = mm(0.12)
    ds.SetBoardThickness(mm(1.6))
    ns = ds.m_NetSettings
    nc = ns.GetDefaultNetclass()
    nc.SetClearance(mm(0.2))          # routing clearance; board minimum stays 0.15
    nc.SetTrackWidth(mm(0.2))
    nc.SetViaDiameter(mm(0.6))
    nc.SetViaDrill(mm(0.3))
    pw = pcbnew.NETCLASS("Power")
    pw.SetClearance(mm(0.2))
    pw.SetTrackWidth(mm(0.4))
    pw.SetViaDiameter(mm(0.8))
    pw.SetViaDrill(mm(0.4))
    ns.SetNetclass("Power", pw)
    for n in sorted(POWER_NETS):
        ns.SetNetclassPatternAssignment(n, "Power")


def outline(board):
    pts = [(0, 0), (BW, 0), (BW, BH), (0, BH)]
    for a, b in zip(pts, pts[1:] + pts[:1]):
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*b))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(mm(0.1))
        board.Add(s)


def load_fp(root, lib_id):
    lib, name = lib_id.split(":")
    if lib == "CubeSat_OBC":
        path = os.path.join(root, "01_KiCad_Project", "Libraries", "Footprints", "CubeSat_OBC.pretty")
    else:
        path = os.path.join(SYS_FP, lib + ".pretty")
    m = pcbnew.FootprintLoad(path, name)
    if m is None:
        raise RuntimeError("cannot load footprint " + lib_id)
    m.SetFPID(pcbnew.LIB_ID(lib, name))
    return m


def place_all(board, root, comps, pad_net, nets):
    netinfo = {}
    for name in sorted(nets):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni
    fps = {}
    missing = sorted(set(comps) - set(PLACEMENT))
    assert not missing, "no placement for " + ", ".join(missing)
    for ref, c in sorted(comps.items()):
        m = load_fp(root, c["fp"])
        m.SetReference(ref)
        m.SetValue(c["value"])
        m.SetPath(pcbnew.KIID_PATH(c["path"]))
        m.SetSheetname(c["sheet"].strip("/"))
        m.SetSheetfile(c["props"].get("Sheetfile", ""))
        if "dnp" in c["props"]:
            m.SetDNP(True)
        if "exclude_from_bom" in c["props"]:
            m.SetExcludedFromBOM(True)
        x, y, rot = PLACEMENT[ref]
        board.Add(m)
        m.SetOrientationDegrees(rot)
        m.SetPosition(V(x, y))
        cy = m.GetCourtyard(pcbnew.F_CrtYd)          # place by courtyard centre (header origins are pin 1)
        if not cy.IsEmpty():
            c0 = cy.BBox().Centre()
            m.Move(pcbnew.VECTOR2I(V(x, y).x - c0.x, V(x, y).y - c0.y))
        for p in m.Pads():
            key = (ref, p.GetNumber())
            if key in pad_net:
                p.SetNet(netinfo[pad_net[key]])
        fps[ref] = m
    # USB-C: put the receptacle mouth on the top board edge
    j = fps["J603"]
    bb = j.GetCourtyard(pcbnew.F_CrtYd).BBox()
    j.Move(pcbnew.VECTOR2I(0, mm(OY) - bb.GetTop() - mm(0.0)))
    # microSD: card slot on the bottom edge
    j = fps["J401"]
    bb = j.GetCourtyard(pcbnew.F_CrtYd).BBox()
    j.Move(pcbnew.VECTOR2I(0, mm(OY + BH) - bb.GetBottom()))
    return fps, netinfo


def add_zone(board, netinfo, net, layer_name, margin=0.5):
    z = pcbnew.ZONE(board)
    z.SetLayer(board.GetLayerID(layer_name))
    z.SetNet(netinfo[net])
    ol = z.Outline()
    ol.NewOutline()
    for (x, y) in ((margin, margin), (BW - margin, margin), (BW - margin, BH - margin), (margin, BH - margin)):
        ol.Append(mm(OX + x), mm(OY + y))
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.3))
    z.SetThermalReliefSpokeWidth(mm(0.4))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(net + "_" + layer_name)
    board.Add(z)
    return z


def courtyard_overlaps(fps):
    items = []
    for ref, m in fps.items():
        cy = m.GetCourtyard(pcbnew.F_CrtYd)
        if cy.IsEmpty():
            continue
        items.append((ref, cy.BBox()))
    bad = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            a, b = items[i][1], items[j][1]
            if a.Intersects(b):
                bad.append((items[i][0], items[j][0]))
    return bad


def edge_violations(fps):
    bad = []
    for ref, m in fps.items():
        cy = m.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if not cy.IsEmpty() else m.GetBoundingBox(False, False)
        if ref in ("J603", "J401"):
            continue
        if bb.GetLeft() < mm(OX) or bb.GetTop() < mm(OY) or bb.GetRight() > mm(OX + BW) or bb.GetBottom() > mm(OY + BH):
            bad.append(ref)
    return bad


def build(root, route=True, hint=None, quiet=False):
    kp = os.path.join(root, "01_KiCad_Project")
    pcb_path = os.path.join(kp, "CubeSat_OBC.kicad_pcb")
    comps, nets, pad_net = read_netlist(os.path.join(root, "06_Exports", "CubeSat_OBC.net"))
    board = pcbnew.NewBoard(pcb_path)
    setup_board(board)
    outline(board)
    fps, netinfo = place_all(board, root, comps, pad_net, nets)
    ov = courtyard_overlaps(fps)
    print("courtyard bbox overlaps:", len(ov))
    for a, b in ov:
        print("   ", a, b)
    print("outside board:", edge_violations(fps))
    zones = [add_zone(board, netinfo, n, l) for n, l in PLANE_NETS.items()]
    failed = []
    if route:
        import route_pcb
        r = route_pcb.route(board, fps, netinfo, nets, POWER_NETS, PLANE_NETS, (OX, OY, BW, BH), order_hint=hint)
        failed = r.failed
    return board, fps, pcb_path, failed


def fix_npth_layers(pcb_path, root):
    """pcbnew saves every NPTH pad as '*.Cu'; library footprints that declare 'F&B.Cu' then
    fail DRC's library-match check on a 4-layer board. Rewrite those pads as in the library."""
    import re
    txt = open(pcb_path, encoding="utf-8").read()
    out, pos, n = [], 0, 0
    for mm_ in re.finditer(r'\n\t\(footprint "([^"]+)"', txt):
        lib, name = mm_.group(1).split(":")
        lp = os.path.join(SYS_FP, lib + ".pretty", name + ".kicad_mod")
        if not os.path.exists(lp) or '"F&B.Cu"' not in open(lp, encoding="utf-8").read():
            continue
        start = mm_.start()
        end = txt.find("\n\t(footprint ", start + 5)
        end = len(txt) if end < 0 else end
        block = txt[start:end]
        new_block, k = re.subn(r'(\(pad "[^"]*" np_thru_hole[^\n]*\n(?:\t\t\t[^\n]*\n)*?\t\t\t\(layers )"\*\.Cu"',
                               r'\1"F&B.Cu"', block)
        n += k
        out.append(txt[pos:start] + new_block)
        pos = end
    out.append(txt[pos:])
    open(pcb_path, "w", encoding="utf-8").write("".join(out))
    print("NPTH pads set back to F&B.Cu:", n)


def postprocess(root):
    """Apply rule / library / silkscreen fixes to the routed board without re-routing."""
    kp = os.path.join(root, "01_KiCad_Project")
    path = os.path.join(kp, "CubeSat_OBC.kicad_pcb")
    board = pcbnew.LoadBoard(path)
    board.GetDesignSettings().m_MinThroughDrill = mm(0.25)
    fps = {m.GetReference(): m for m in board.GetFootprints()}
    finish(board, fps, path, root)


def finish(board, fps, pcb_path, root=None):
    import widen_power
    widen_power.reroute_sw_node(board)
    widen_power.widen(board)
    import silk_pcb
    silk_pcb.place_refs(board, fps)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())
    board.Save(pcb_path)
    fix_npth_layers(pcb_path, root)
    print("saved", pcb_path)


# routed first by route_pcb.py (short, direct, locked), then Freerouting does the rest
CRITICAL_NETS = ["/OSC_IN", "/OSC_OUT", "/LSE_IN", "/LSE_OUT", "/RTC/RTC_X1", "/RTC/RTC_X2",
                 "/USB_DP", "/USB_DM", "/MCU_CORE/VDDA"]
FREEROUTING = os.environ.get("FREEROUTING_CLI", r"<workspace>/_Tools/Freerouting/freerouting-cli.exe")  # override with FREEROUTING_CLI


def freeroute(root, passes=100):
    """Route the preserved unrouted copy with Freerouting v2.6.0 CLI and save CubeSat_OBC.kicad_pcb."""
    import subprocess
    import time
    kp = os.path.join(root, "01_KiCad_Project")
    src = os.path.join(kp, "CubeSat_OBC_unrouted.kicad_pcb")
    out = os.path.join(kp, "CubeSat_OBC.kicad_pcb")
    work = os.path.join(root, "05_Documentation", "Freerouting")
    os.makedirs(work, exist_ok=True)
    dsn = os.path.join(work, "CubeSat_OBC.dsn")
    ses = os.path.join(work, "CubeSat_OBC.ses")
    board = pcbnew.LoadBoard(src)
    # 1. pre-route the critical nets short and lock them (Freerouting keeps locked wiring)
    import route_pcb
    fps = {m.GetReference(): m for m in board.GetFootprints()}
    netinfo = {str(n): board.FindNet(str(n)) for n in board.GetNetsByName().keys() if str(n)}
    r = route_pcb.route(board, fps, netinfo, None, POWER_NETS, PLANE_NETS, (OX, OY, BW, BH),
                        only_nets=CRITICAL_NETS)
    for t in board.GetTracks():
        t.SetLocked(True)
    if r.failed:
        raise RuntimeError("critical pre-route failed: %s" % r.failed)
    board.Save(os.path.join(work, "CubeSat_OBC_prerouted.kicad_pcb"))
    if not pcbnew.ExportSpecctraDSN(board, dsn):
        raise RuntimeError("DSN export failed")
    if os.path.exists(ses):
        os.remove(ses)
    t0 = time.time()
    with open(os.path.join(work, "freerouting.log"), "w", encoding="utf-8") as log:
        subprocess.run([FREEROUTING, "-de", dsn, "-do", ses, "-mp", str(passes)], stdout=log,
                       stderr=subprocess.STDOUT, check=False)
    print("freerouting finished in %.0f s" % (time.time() - t0))
    if not os.path.exists(ses):
        raise RuntimeError("no .ses produced, see freerouting.log")
    if not pcbnew.ImportSpecctraSES(board, ses):
        raise RuntimeError("SES import failed")
    fps = {m.GetReference(): m for m in board.GetFootprints()}
    finish(board, fps, out, root)


def main(root, route=True, passes=6):
    if not route:
        board, fps, path, _ = build(root, route=False)
        unrouted = path.replace("CubeSat_OBC.kicad_pcb", "CubeSat_OBC_unrouted.kicad_pcb")
        finish(board, fps, unrouted)      # preserved original: placement, zones, no tracks
        return
    hint, best = [], None
    for k in range(passes):
        board, fps, path, failed = build(root, True, hint)
        nets_failed = []
        for f in failed:
            if f[0] not in nets_failed:
                nets_failed.append(f[0])
        print("pass", k + 1, "failed connections", len(failed), nets_failed)
        if best is None or len(failed) < best[0]:
            best = (len(failed), list(hint))
        if not failed:
            break
        hint = nets_failed + [n for n in hint if n not in nets_failed]
    if failed and best[1] != hint:
        board, fps, path, failed = build(root, True, best[1])
    finish(board, fps, path)
    print("final failed connections:", len(failed))


if __name__ == "__main__":
    if "--post" in sys.argv:
        postprocess(sys.argv[1])
    elif "--freeroute" in sys.argv:
        freeroute(sys.argv[1])
    else:
        main(sys.argv[1], route="--no-route" not in sys.argv)
