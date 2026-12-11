"""
Grid maze router for the CubeSat OBC board (two signal layers F.Cu / B.Cu, through vias).

Not a general autorouter: it is a small, deterministic A* router written for this board because
no external autorouter was approved for download. It keeps a stricter clearance than the board rules
(0.20 mm router clearance vs 0.15 mm DRC minimum) so KiCad DRC is the final judge.

Model: a 0.25 mm grid per signal layer. For every probe radius (0.10 thin track half-width,
0.20 power track half-width, 0.30 via radius) an ownership map says which net may put a
centre line / via centre in that cell:  -1 free, -2 blocked, n = only net n.
"""
import heapq
import math
import numpy as np
import pcbnew

G = 0.25            # grid pitch, mm
CLR = 0.20          # router clearance, mm
W_THIN, W_FAT = 0.2, 0.4
VIA_D, VIA_DRILL = 0.6, 0.3
PROBES = (W_THIN / 2, W_FAT / 2, VIA_D / 2)
P_THIN, P_FAT, P_VIA = 0, 1, 2
EDGE_CLR = 0.3
VIA_COST = 6.0
WRONG_DIR = 1.6     # cost factor against the preferred direction (F.Cu horizontal, B.Cu vertical)
MAX_EXPAND = 600000


def nm2mm(v):
    return v / 1e6


def mm(v):
    return int(round(float(v) * 1e6))


class Router:
    def __init__(self, board, netinfo, power_nets, plane_nets, bbox):
        self.board = board
        self.netinfo = netinfo
        self.power_nets = power_nets
        self.plane_nets = plane_nets
        ox, oy, bw, bh = bbox
        self.x0, self.y0 = ox, oy
        self.nx = int(round(bw / G)) + 1
        self.ny = int(round(bh / G)) + 1
        self.bw, self.bh = bw, bh
        self.layers = [pcbnew.F_Cu, pcbnew.B_Cu]
        self.own = np.full((len(PROBES), 2, self.ny, self.nx), -1, dtype=np.int32)
        self.net_id = {n: i for i, n in enumerate(sorted(netinfo))}
        self.id_net = {i: n for n, i in self.net_id.items()}
        xs = self.x0 + np.arange(self.nx) * G
        ys = self.y0 + np.arange(self.ny) * G
        self.X, self.Y = np.meshgrid(xs, ys)
        self.tree = {}           # net -> set of (layer, j, i)
        self.n_tracks = 0
        self.n_vias = 0
        self.failed = []
        self._edges()

    # ------------------------------------------------------------------ marking
    def _edges(self):
        for k, pr in enumerate(PROBES):
            lim = EDGE_CLR + pr + 0.02
            m = (self.X - self.x0 < lim) | (self.x0 + self.bw - self.X < lim) | \
                (self.Y - self.y0 < lim) | (self.y0 + self.bh - self.Y < lim)
            self.own[k][:, m] = -2

    def _window(self, x1, y1, x2, y2, pad):
        i1 = max(0, int(math.floor((x1 - pad - self.x0) / G)))
        i2 = min(self.nx, int(math.ceil((x2 + pad - self.x0) / G)) + 1)
        j1 = max(0, int(math.floor((y1 - pad - self.y0) / G)))
        j2 = min(self.ny, int(math.ceil((y2 + pad - self.y0) / G)) + 1)
        return j1, j2, i1, i2

    def _mark(self, nid, layer_idx, bbox, dist_fn, clr=CLR):
        """dist_fn(X, Y) -> distance from the copper outline (negative inside)."""
        x1, y1, x2, y2 = bbox
        pad = clr + max(PROBES) + G
        j1, j2, i1, i2 = self._window(x1, y1, x2, y2, pad)
        if j1 >= j2 or i1 >= i2:
            return
        d = dist_fn(self.X[j1:j2, i1:i2], self.Y[j1:j2, i1:i2])
        for k, pr in enumerate(PROBES):
            m = d < clr + pr - 1e-6
            for li in layer_idx:
                o = self.own[k, li, j1:j2, i1:i2]
                if nid is None:
                    o[m] = -2
                    continue
                free = m & (o == -1)
                clash = m & (o != -1) & (o != nid)
                o[free] = nid
                o[clash] = -2

    @staticmethod
    def _seg_dist(ax, ay, bx, by, hw):
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy

        def f(X, Y):
            if L2 == 0:
                return np.hypot(X - ax, Y - ay) - hw
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / L2, 0, 1)
            return np.hypot(X - (ax + t * dx), Y - (ay + t * dy)) - hw
        return f

    def pad_geom(self, p):
        pos = p.GetPosition()
        cx, cy = nm2mm(pos.x), nm2mm(pos.y)
        sz = p.GetSize(pcbnew.F_Cu) if hasattr(p, "GetSize") else p.GetSize()
        w, h = nm2mm(sz.x), nm2mm(sz.y)
        ang = p.GetOrientation().AsDegrees()
        shape = p.GetShape(pcbnew.F_Cu) if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH else pcbnew.PAD_SHAPE_CIRCLE
        return cx, cy, w, h, ang, shape

    def pad_dist_fn(self, p):
        cx, cy, w, h, ang, shape = self.pad_geom(p)
        th = math.radians(ang)
        c, s = math.cos(th), math.sin(th)
        if shape in (pcbnew.PAD_SHAPE_CIRCLE,):
            r = max(w, h) / 2
            return (lambda X, Y: np.hypot(X - cx, Y - cy) - r), (cx - r, cy - r, cx + r, cy + r)
        if shape in (pcbnew.PAD_SHAPE_RECT, pcbnew.PAD_SHAPE_ROUNDRECT, pcbnew.PAD_SHAPE_CHAMFERED_RECT, pcbnew.PAD_SHAPE_OVAL):
            oval = shape == pcbnew.PAD_SHAPE_OVAL

            def f(X, Y):
                dx, dy = X - cx, Y - cy
                lx = dx * c - dy * s
                ly = dx * s + dy * c
                if oval:
                    if w >= h:
                        r = h / 2
                        ex = np.maximum(np.abs(lx) - (w / 2 - r), 0)
                        return np.hypot(ex, ly) - r
                    r = w / 2
                    ey = np.maximum(np.abs(ly) - (h / 2 - r), 0)
                    return np.hypot(lx, ey) - r
                ex = np.maximum(np.abs(lx) - w / 2, 0)
                ey = np.maximum(np.abs(ly) - h / 2, 0)
                inside = np.minimum(np.maximum(np.abs(lx) - w / 2, np.abs(ly) - h / 2), 0)
                return np.hypot(ex, ey) + inside
            R = math.hypot(w, h) / 2
            return f, (cx - R, cy - R, cx + R, cy + R)
        # custom / trapezoid: use the bounding box
        bb = p.GetBoundingBox()
        x1, y1, x2, y2 = nm2mm(bb.GetLeft()), nm2mm(bb.GetTop()), nm2mm(bb.GetRight()), nm2mm(bb.GetBottom())

        def g(X, Y):
            ex = np.maximum(np.maximum(x1 - X, X - x2), 0)
            ey = np.maximum(np.maximum(y1 - Y, Y - y2), 0)
            return np.hypot(ex, ey)
        return g, (x1, y1, x2, y2)

    def mark_pads(self, fps):
        self.pads = []
        for ref, m in fps.items():
            for p in m.Pads():
                net = p.GetNetname()
                nid = self.net_id.get(net) if net else None
                fn, bb = self.pad_dist_fn(p)
                lays = [li for li, L in enumerate(self.layers) if p.IsOnLayer(L)]
                if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    lays = [0, 1]
                    dr = p.GetDrillSize()
                    r = nm2mm(max(dr.x, dr.y)) / 2
                    pos = p.GetPosition()
                    hx, hy = nm2mm(pos.x), nm2mm(pos.y)
                    # drilled hole: keep every other net's copper 0.25 mm away (hole clearance)
                    self._mark(None if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH else nid, [0, 1],
                               (hx - r, hy - r, hx + r, hy + r),
                               (lambda X, Y, hx=hx, hy=hy, r=r: np.hypot(X - hx, Y - hy) - r), clr=0.3)
                if not lays:
                    continue
                self._mark(nid, lays, bb, fn)
                self.pads.append((ref, p, net, lays))

    def mark_track(self, nid, layer_idx, a, b, w):
        f = self._seg_dist(a[0], a[1], b[0], b[1], w / 2)
        self._mark(nid, [layer_idx], (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])), f)

    def mark_via(self, nid, x, y):
        r = VIA_D / 2
        self._mark(nid, [0, 1], (x - r, y - r, x + r, y + r), lambda X, Y: np.hypot(X - x, Y - y) - r)

    # ------------------------------------------------------------------ helpers
    def cell(self, x, y):
        return int(round((x - self.x0) / G)), int(round((y - self.y0) / G))

    def xy(self, i, j):
        return round(self.x0 + int(i) * G, 4), round(self.y0 + int(j) * G, 4)

    def pad_cells(self, p, lays, passable):
        """Grid cells whose centre is inside the pad copper and usable by the net."""
        fn, bb = self.pad_dist_fn(p)
        j1, j2, i1, i2 = self._window(*bb, 0)
        d = fn(self.X[j1:j2, i1:i2], self.Y[j1:j2, i1:i2])
        out = []
        for li in lays:
            ok = (d <= -0.02) & passable[li][j1:j2, i1:i2]
            jj, ii = np.nonzero(ok)
            out += [(li, j1 + a, i1 + b) for a, b in zip(jj, ii)]
        if not out:          # tiny or off-grid pad: nearest usable cell within 0.2 mm of the centre
            pos = p.GetPosition()
            cx, cy = nm2mm(pos.x), nm2mm(pos.y)
            i, j = self.cell(cx, cy)
            best = None
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    for li in lays:
                        jj, ii = j + dj, i + di
                        if 0 <= jj < self.ny and 0 <= ii < self.nx and passable[li][jj, ii]:
                            x, y = self.xy(ii, jj)
                            dd = math.hypot(x - cx, y - cy)
                            if dd < 0.2 and (best is None or dd < best[0]):
                                best = (dd, (li, jj, ii))
            if best:
                out = [best[1]]
        return out

    def passable(self, nid, probe):
        o = self.own[probe]
        return [(o[li] == -1) | (o[li] == nid) for li in (0, 1)]

    # ------------------------------------------------------------------ A*
    def astar(self, nid, sources, targets, probe, allow_via=True, max_len=None):
        pas = self.passable(nid, probe)
        pv = self.passable(nid, P_VIA)
        via_ok = pv[0] & pv[1]
        tset = set(targets)
        if not tset:
            return None
        tj = np.array([t[1] for t in targets])
        ti = np.array([t[2] for t in targets])
        tj1, tj2, ti1, ti2 = tj.min(), tj.max(), ti.min(), ti.max()

        def h(j, i):
            dj = 0 if tj1 <= j <= tj2 else min(abs(j - tj1), abs(j - tj2))
            di = 0 if ti1 <= i <= ti2 else min(abs(i - ti1), abs(i - ti2))
            return max(dj, di) + 0.414 * min(dj, di)

        nx, ny = self.nx, self.ny
        best = {}
        prev = {}
        heap = []
        for s in sources:
            best[s] = 0.0
            prev[s] = None
            heapq.heappush(heap, (h(s[1], s[2]), 0.0, s))
        dirs = [(0, 1, 1.0), (0, -1, 1.0), (1, 0, 1.0), (-1, 0, 1.0),
                (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        n = 0
        while heap:
            f, g, s = heapq.heappop(heap)
            if g > best.get(s, 1e18):
                continue
            if s in tset:
                path = []
                while s is not None:
                    path.append(s)
                    s = prev[s]
                return path[::-1]
            n += 1
            if n > MAX_EXPAND:
                return None
            li, j, i = s
            if max_len is not None and g > max_len:
                continue
            P = pas[li]
            for dj, di, c in dirs:
                jj, ii = j + dj, i + di
                if not (0 <= jj < ny and 0 <= ii < nx) or not P[jj, ii]:
                    continue
                if dj and di and not (P[j + dj, i] and P[j, i + di]):
                    continue
                horiz = dj == 0
                vert = di == 0
                if (li == 0 and vert) or (li == 1 and horiz):
                    c = c * WRONG_DIR
                elif dj and di:
                    c = c * 1.15
                ns = (li, jj, ii)
                ng = g + c
                if ng < best.get(ns, 1e18):
                    best[ns] = ng
                    prev[ns] = s
                    heapq.heappush(heap, (ng + h(jj, ii), ng, ns))
            if allow_via and via_ok[j, i]:
                ns = (1 - li, j, i)
                if pas[1 - li][j, i]:
                    ng = g + VIA_COST
                    if ng < best.get(ns, 1e18):
                        best[ns] = ng
                        prev[ns] = s
                        heapq.heappush(heap, (ng + h(j, i), ng, ns))
        return None

    # ------------------------------------------------------------------ commit
    def commit(self, net, path, w, start_pad=None, end_pad=None):
        nid = self.net_id[net]
        ni = self.netinfo[net]
        segs = []          # (layer_idx, (x,y), (x,y))
        vias = []
        cur = [path[0]]
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                vias.append(self.xy(a[2], a[1]))
                segs.append((cur[0][0], cur[0], a))
                cur = [b]
                continue
            if len(cur) >= 2:
                d0 = (cur[-1][1] - cur[-2][1], cur[-1][2] - cur[-2][2])
                d1 = (b[1] - a[1], b[2] - a[2])
                if d0 != d1:
                    segs.append((a[0], cur[0], a))
                    cur = [a]
            cur.append(b)
        segs.append((cur[0][0], cur[0], cur[-1]))
        out = []
        for li, a, b in segs:
            pa, pb = self.xy(a[2], a[1]), self.xy(b[2], b[1])
            if pa != pb:
                out.append((li, pa, pb))
        # stubs from the first / last grid cell to the pad centres
        for pad, cellp in ((start_pad, path[0]), (end_pad, path[-1])):
            if pad is None:
                continue
            pos = pad.GetPosition()
            pc = (nm2mm(pos.x), nm2mm(pos.y))
            pg = self.xy(cellp[2], cellp[1])
            if math.hypot(pc[0] - pg[0], pc[1] - pg[1]) > 1e-4:
                out.append((cellp[0], pg, pc))
        for li, pa, pb in out:
            t = pcbnew.PCB_TRACK(self.board)
            t.SetStart(pcbnew.VECTOR2I(mm(pa[0]), mm(pa[1])))
            t.SetEnd(pcbnew.VECTOR2I(mm(pb[0]), mm(pb[1])))
            t.SetWidth(mm(w))
            t.SetLayer(self.layers[li])
            t.SetNet(ni)
            self.board.Add(t)
            self.mark_track(nid, li, pa, pb, w)
            self.n_tracks += 1
        for (x, y) in vias:
            self.add_via(net, x, y)
        tr = self.tree.setdefault(net, set())
        for s in path:
            tr.add(s)
        for (x, y) in vias:
            i, j = self.cell(x, y)
            tr.add((0, j, i))
            tr.add((1, j, i))

    def add_via(self, net, x, y):
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetWidth(mm(VIA_D))
        v.SetDrill(mm(VIA_DRILL))
        v.SetNet(self.netinfo[net])
        self.board.Add(v)
        self.mark_via(self.net_id[net], x, y)
        self.n_vias += 1
        i, j = self.cell(x, y)
        self.tree.setdefault(net, set()).update({(0, j, i), (1, j, i)})

    # ------------------------------------------------------------------ jobs
    def fanout_plane(self, ref, p, net, lays):
        """SMD pad on a plane net: shortest track to a legal via position."""
        nid = self.net_id[net]
        pas = self.passable(nid, P_THIN)
        pv = self.passable(nid, P_VIA)
        via_ok = pv[0] & pv[1]
        src = self.pad_cells(p, lays, pas)
        if not src:
            return False
        targets = []
        cx, cy = self.xy(src[0][2], src[0][1])
        j0, i0 = src[0][1], src[0][2]
        R = 14
        sub = via_ok[max(0, j0 - R):j0 + R + 1, max(0, i0 - R):i0 + R + 1]
        jj, ii = np.nonzero(sub)
        fn, _ = self.pad_dist_fn(p)
        for a, b in zip(jj, ii):
            j, i = max(0, j0 - R) + a, max(0, i0 - R) + b
            x, y = self.xy(i, j)
            if fn(np.array([x]), np.array([y]))[0] < VIA_D / 2 + 0.05:
                continue                      # no via in pad
            for li in lays:
                if pas[li][j, i]:
                    targets.append((li, j, i))
        path = self.astar(nid, src, targets, P_THIN, allow_via=False)
        if path is None:
            return False
        w = 0.25
        last = path[-1]
        x, y = self.xy(last[2], last[1])
        if len(path) > 1:
            self.commit(net, path, w, start_pad=p)
        else:
            self.commit(net, path, w, start_pad=p)
        self.add_via(net, x, y)
        return True

    def route_net(self, net, pads):
        nid = self.net_id[net]
        fat = net in self.power_nets
        probe = P_FAT if fat else P_THIN
        w = W_FAT if fat else W_THIN
        # order: start at the pad nearest the net centre, then grow the tree (Prim)
        pts = [(nm2mm(p.GetPosition().x), nm2mm(p.GetPosition().y)) for _, p, _, _ in pads]
        done = [0]
        todo = list(range(1, len(pads)))
        ok = True
        while todo:
            # nearest remaining pad to any connected pad
            best = None
            for t in todo:
                for d in done:
                    dd = math.hypot(pts[t][0] - pts[d][0], pts[t][1] - pts[d][1])
                    if best is None or dd < best[0]:
                        best = (dd, t, d)
            _, t, d = best
            pas = self.passable(nid, probe)
            src = set(self.tree.get(net, set()))
            for k in done:
                src.update(self.pad_cells(pads[k][1], pads[k][3], pas))
            src = [s for s in src if pas[s[0]][s[1], s[2]]]
            tgt = self.pad_cells(pads[t][1], pads[t][3], pas)
            path = self.astar(nid, src, tgt, probe) if src and tgt else None
            if path is None:
                self.failed.append((net, pads[d][0] + "." + pads[d][1].GetNumber(), pads[t][0] + "." + pads[t][1].GetNumber()))
                ok = False
            else:
                spad = None
                for k in done:
                    if path[0] in set(self.pad_cells(pads[k][1], pads[k][3], pas)):
                        spad = pads[k][1]
                        break
                self.commit(net, path, w, start_pad=spad, end_pad=pads[t][1])
            done.append(t)
            todo.remove(t)
        return ok


PRIORITY = ["/USB_DP", "/USB_DM", "/OSC_IN", "/OSC_OUT", "/LSE_IN", "/LSE_OUT", "/RTC/RTC_X1", "/RTC/RTC_X2"]


def route(board, fps, netinfo, nets, power_nets, plane_nets, bbox, order_hint=None, only_nets=None):
    r = Router(board, netinfo, power_nets, plane_nets, bbox)
    r.mark_pads(fps)
    by_net = {}
    for ref, p, net, lays in r.pads:
        if net and net not in plane_nets:
            by_net.setdefault(net, []).append((ref, p, net, lays))
    if only_nets is not None:
        # pre-route a short list of critical nets only (the rest is left to Freerouting)
        for net in only_nets:
            if net in by_net and len(by_net[net]) > 1:
                r.route_net(net, by_net[net])
        print("pre-routed:", len(only_nets), "nets, tracks", r.n_tracks, "vias", r.n_vias, "failed", r.failed)
        return r
    # 0. short critical nets before anything else
    for net in PRIORITY:
        if net in by_net and len(by_net[net]) > 1:
            r.route_net(net, by_net[net])
    # 1. plane fan-outs
    nf = 0
    retry = []
    for ref, p, net, lays in r.pads:
        if net in plane_nets and p.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
            if not r.fanout_plane(ref, p, net, lays):
                retry.append((ref, p, net, lays))
            else:
                nf += 1
    # pads with no room for their own via: connect to the nearest copper of the same net
    for ref, p, net, lays in retry:
        nid = r.net_id[net]
        pas = r.passable(nid, P_THIN)
        src = r.pad_cells(p, lays, pas)
        tgt = [s for s in r.tree.get(net, ()) if pas[s[0]][s[1], s[2]]]
        path = r.astar(nid, src, tgt, P_THIN) if src and tgt else None
        if path is None:
            r.failed.append((net, ref + "." + p.GetNumber(), "plane via"))
        else:
            r.commit(net, path, 0.25, start_pad=p)
            nf += 1
    print("plane fan-outs:", nf)
    # 2. signal nets, shortest first (power nets first), nets that failed last time first

    def hpwl(item):
        net, pads = item
        xs = [p.GetPosition().x for _, p, _, _ in pads]
        ys = [p.GetPosition().y for _, p, _, _ in pads]
        return (0 if net in power_nets else 1, (max(xs) - min(xs)) + (max(ys) - min(ys)))
    order = sorted(((n, p) for n, p in by_net.items() if len(p) > 1 and n not in PRIORITY), key=hpwl)
    if order_hint:
        first = [x for x in order if x[0] in order_hint]
        first.sort(key=lambda x: order_hint.index(x[0]))
        order = first + [x for x in order if x[0] not in order_hint]
    for net, pads in order:
        r.route_net(net, pads)
    print("tracks:", r.n_tracks, "vias:", r.n_vias, "failed connections:", len(r.failed))
    for f in r.failed:
        print("   FAIL", f)
    return r
