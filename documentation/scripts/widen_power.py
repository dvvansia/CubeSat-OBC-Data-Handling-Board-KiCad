"""
Widen power tracks that Freerouting necked down (it narrows tracks to enter fine-pitch pads).
Each segment of the listed nets is set to the widest of 0.4 / 0.3 / 0.25 mm that keeps
0.2 mm to all other-net copper on its layer; otherwise it is left as it is. KiCad DRC is the judge.

Run with KiCad python:  build_pcb.py calls widen(board) before zone fill.
"""
import pcbnew

NETS = ["/POWER_INPUT/SW_NODE", "/POWER_INPUT/VIN_BUCK", "/POWER_INPUT/VIN_FUSED",
        "/POWER_INPUT/VIN_CONN", "+5V_IN", "/COMMUNICATION/USB_VBUS", "/EXPANSION_CONNECTORS/+5V_EXP"]
WIDTHS = (0.4, 0.3, 0.25)
CLR = 0.2


def mm(v):
    return int(round(v * 1e6))


def widen(board):
    items = list(board.GetPads())
    for t in board.GetTracks():
        items.append(t)
    changed = 0
    for t in board.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T or t.GetNetname() not in NETS:
            continue
        if t.GetWidth() >= mm(WIDTHS[0]):
            continue
        layer = t.GetLayer()
        old = t.GetWidth()
        ok_w = None
        for w in WIDTHS:
            if mm(w) <= old:
                break
            t.SetWidth(mm(w))
            shp = t.GetEffectiveShape(layer)
            bb = t.GetBoundingBox()
            bb.Inflate(mm(CLR + 0.5))
            hit = False
            for it in items:
                if it is t or it.GetNetCode() == t.GetNetCode() and it.GetNetCode() != 0:
                    continue
                if not it.IsOnLayer(layer) or not bb.Intersects(it.GetBoundingBox()):
                    continue
                if shp.Collide(it.GetEffectiveShape(layer), mm(CLR)):
                    hit = True
                    break
            if not hit:
                ok_w = w
                break
        t.SetWidth(mm(ok_w) if ok_w else old)
        if ok_w:
            changed += 1
    print("power segments widened:", changed)
    for n in NETS:
        ws = sorted({round(t.GetWidth() / 1e6, 2) for t in board.GetTracks()
                     if t.Type() != pcbnew.PCB_VIA_T and t.GetNetname() == n})
        print("   %-32s widths %s" % (n, ws))


def reroute_sw_node(board):
    """Manual-review fix: Freerouting ran SW_NODE 2 mm at 0.15 mm along U101's pin row.
    Replace it by a direct run: 1 mm at 0.2 mm out of U101 pin 7, then 0.4 mm to L101 pin 1."""
    net = "/POWER_INPUT/SW_NODE"
    u = board.FindFootprintByReference("U101")
    l = board.FindFootprintByReference("L101")
    p7 = [p for p in u.Pads() if p.GetNumber() == "7"][0].GetPosition()
    p1 = [p for p in l.Pads() if p.GetNumber() == "1"][0].GetPosition()
    old = [t for t in board.GetTracks() if t.GetNetname() == net]
    if any(t.Type() == pcbnew.PCB_VIA_T or t.GetLayer() != pcbnew.F_Cu for t in old):
        print("SW_NODE uses a via or B.Cu: not rerouted")
        return
    for t in old:
        board.Delete(t)
    ni = board.FindNet(net)
    # U101 pin 6 (+3V3 sense) has its plane via just right of pin 7, so leave the pin row at
    # y - 0.09 mm with 0.2 mm (1 mm long), then 0.4 mm once clear of that via.
    y = p7.y - mm(0.09)
    a0 = pcbnew.VECTOR2I(p7.x + mm(0.15), y)
    a1 = pcbnew.VECTOR2I(p7.x + mm(1.15), y)
    for a, b, w in ((p7, a0, 0.2), (a0, a1, 0.2), (a1, pcbnew.VECTOR2I(p1.x, p1.y), 0.4)):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(a)
        t.SetEnd(b)
        t.SetWidth(mm(w))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(ni)
        t.SetLocked(True)
        board.Add(t)
    print("SW_NODE rerouted: U101.7 -> L101.1, 1 mm at 0.2 mm then 0.4 mm")
