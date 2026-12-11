"""
Silkscreen reference placement for the CubeSat OBC board.

For each footprint the reference text is tried at candidate spots around the courtyard
(above, below, left, right; then rotated 90 deg). A spot is accepted when the text box stays
inside the board, does not cover any copper pad / exposed copper and does not overlap another
reference already placed. If no spot works the silkscreen reference is hidden; the reference stays
on F.Fab (assembly drawing) so no information is lost. Values are moved to F.Fab only.
"""
import pcbnew

TXT_H = 0.8        # mm
TXT_T = 0.12
GAP = 0.15         # mm between text box and copper


def mm(v):
    return int(round(v * 1e6))


def _boxes_pads(board):
    out = []
    for m in board.GetFootprints():
        for p in m.Pads():
            bb = p.GetBoundingBox()
            bb.Inflate(mm(GAP))
            out.append(bb)
    for t in board.GetTracks():
        if t.GetLayer() == pcbnew.F_Cu or t.Type() == pcbnew.PCB_VIA_T:
            bb = t.GetBoundingBox()
            # tracks are covered by solder mask: silk over masked track is allowed
            if t.Type() == pcbnew.PCB_VIA_T:
                bb.Inflate(mm(GAP))
                out.append(bb)
    return out


def _ensure_fab_ref(m):
    """Add a ${REFERENCE} text on F.Fab (most library footprints already have one)."""
    for it in m.GraphicalItems():
        if isinstance(it, pcbnew.PCB_TEXT) and it.GetLayer() == pcbnew.F_Fab and "REFERENCE" in it.GetText():
            return
    t = pcbnew.PCB_TEXT(m)
    t.SetText("${REFERENCE}")
    t.SetLayer(pcbnew.F_Fab)
    t.SetPosition(m.GetPosition())
    t.SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
    t.SetTextThickness(mm(0.09))
    m.Add(t)


def place_refs(board, fps):
    edge = board.GetBoardEdgesBoundingBox()
    edge.Inflate(-mm(0.3))
    pads = _boxes_pads(board)
    placed = []
    hidden = []
    # other footprints' silkscreen graphics (outlines, polarity marks) are obstacles too
    silk_gfx = []
    for m in fps.values():
        for it in m.GraphicalItems():
            if it.GetLayer() == pcbnew.F_SilkS and not isinstance(it, pcbnew.PCB_TEXT):
                bb = it.GetBoundingBox()
                bb.Inflate(mm(0.1))
                silk_gfx.append((m.GetReference(), bb))
    # fab-only values
    for m in fps.values():
        v = m.Value()
        v.SetLayer(pcbnew.F_Fab)
        v.SetTextSize(pcbnew.VECTOR2I(mm(0.6), mm(0.6)))
        v.SetTextThickness(mm(0.09))
        _ensure_fab_ref(m)
    # big parts first: they have fewer good spots
    order = sorted(fps.values(), key=lambda m: -m.GetBoundingBox(False, False).GetArea())
    for m in order:
        r = m.Reference()
        r.SetLayer(pcbnew.F_SilkS)
        r.SetTextSize(pcbnew.VECTOR2I(mm(TXT_H), mm(TXT_H)))
        r.SetTextThickness(mm(TXT_T))
        r.SetKeepUpright(True)
        cy = m.GetCourtyard(pcbnew.F_CrtYd)
        bb = cy.BBox() if not cy.IsEmpty() else m.GetBoundingBox(False, False)
        cx, cyc = bb.Centre().x, bb.Centre().y
        L = len(m.GetReference())
        tw = mm(TXT_H * 0.95 * L)
        th = mm(TXT_H * 1.25)
        cands = []
        for ang in (0, 90):
            w, h = (tw, th) if ang == 0 else (th, tw)
            cands += [
                (ang, cx, bb.GetTop() - h // 2 - mm(0.15)),
                (ang, cx, bb.GetBottom() + h // 2 + mm(0.15)),
                (ang, bb.GetLeft() - w // 2 - mm(0.15), cyc),
                (ang, bb.GetRight() + w // 2 + mm(0.15), cyc),
            ]
            for dx in (-1, 1):
                for dy in (-1, 1):
                    cands.append((ang, cx + dx * (bb.GetWidth() // 2 + w // 2), cyc + dy * (bb.GetHeight() // 2 + h // 2)))
        ok = False
        for ang, x, y in cands:
            w, h = (tw, th) if ang == 0 else (th, tw)
            box = pcbnew.BOX2I(pcbnew.VECTOR2I(int(x - w // 2), int(y - h // 2)), pcbnew.VECTOR2L(int(w), int(h)))
            if not edge.Contains(box.GetOrigin()) or not edge.Contains(box.GetEnd()):
                continue
            if any(box.Intersects(p) for p in pads):
                continue
            if any(box.Intersects(p) for p in placed):
                continue
            if any(r_ != m.GetReference() and box.Intersects(bb_) for r_, bb_ in silk_gfx):
                continue
            r.SetTextAngleDegrees(ang)
            r.SetPosition(pcbnew.VECTOR2I(int(x), int(y)))
            r.SetVisible(True)
            placed.append(box)
            ok = True
            break
        if not ok:
            r.SetVisible(False)
            hidden.append(m.GetReference())
    # other silkscreen texts inside footprints (e.g. connector names) are left as the library made them
    print("silkscreen refs placed:", len(placed), " hidden (kept on F.Fab):", len(hidden), hidden)
    return hidden
