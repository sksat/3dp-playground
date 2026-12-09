# Cable routes in parts/harness.FCStd, laid on what holds them in the case: the PCIe lead's slack on the two cable
# shelves of the fan-side panel, the fan leads' slack folded on the fan frames under the shelves, the backplate fan's
# lead across the tops of the backplate fan, the board edge and the heatsink. Run in FreeCAD with bc250_case.FCStd open.
import math
import os

import FreeCAD as App
import Part

V = App.Vector
HERE = os.path.dirname(os.path.abspath(__file__))
SHELF_LO, SHELF_HI = 146.0, 161.0      # top faces of the two shelves (bc250_case.py: P["shelves"])
PITCH = 3.1                            # 18 AWG PCIe conductors, 3.0 mm OD, 2 x 4
R_PCIE, R_FAN = 7.5, 1.8               # bend radii on the centreline: a thin fan lead folds flat on itself
FAN_OD = 3.5


def filleted(pts, radii):
    """Polyline through pts with an arc of the given radius at each inner corner."""
    P = [V(*p) for p in pts]
    tang, arcs, probs = [0.0] * len(P), {}, []
    for i in range(1, len(P) - 1):
        a = P[i] - P[i - 1]; a.normalize()
        b = P[i + 1] - P[i]; b.normalize()
        c = max(-1.0, min(1.0, a.dot(b)))
        th = math.acos(c)
        if th < 1e-6:
            continue
        R = radii[i - 1]
        t = R * math.tan(th / 2)
        tang[i] = t
        T1, T2 = P[i] - a * t, P[i] + b * t
        n = b - a * c; n.normalize()
        C = T1 + n * R
        m = (T1 + T2) * 0.5 - C; m.normalize()
        arcs[i] = (T1, C + m * R, T2)
    for i in range(len(P) - 1):
        if (P[i + 1] - P[i]).Length + 1e-6 < tang[i] + tang[i + 1]:
            probs.append(f"segment {i} too short for its bends")
    edges, cur = [], P[0]
    for i in range(1, len(P)):
        if i in arcs:
            T1, M, T2 = arcs[i]
            if (T1 - cur).Length > 1e-6:
                edges.append(Part.LineSegment(cur, T1).toShape())
            edges.append(Part.Arc(T1, M, T2).toShape())
            cur = T2
        elif (P[i] - cur).Length > 1e-6:
            edges.append(Part.LineSegment(cur, P[i]).toShape())
            cur = P[i]
    return Part.Wire(edges), probs


def tube(wire, r, offset=V(0, 0, 0)):
    e0 = wire.Edges[0]
    s = wire.makePipeShell([Part.Wire(Part.makeCircle(r, e0.valueAt(e0.FirstParameter) + offset, e0.tangentAt(e0.FirstParameter)))], True, False)
    if s.Volume < 0:
        s = Part.Solid(s.Shells[0].reversed())
    return s


def serp(x0, x1, y, z0, pitch, legs):
    pts = []
    for i in range(legs):
        a, b = (x0, x1) if i % 2 == 0 else (x1, x0)
        pts += [(a, y, z0 + i * pitch), (b, y, z0 + i * pitch)]
    return pts


def routes():
    # PCIe 8-pin: 2 conductors across (Y) and 4 high (Z), the way it leaves the PSU's socket
    yc = 52.6 - 0.5 - PITCH                                 # against the panel
    z_lo = SHELF_LO + 2 * PITCH + 0.3                       # bundle centre on each shelf
    z_hi = SHELF_HI + 2 * PITCH + 0.3
    assert abs((z_hi - z_lo) - 2 * R_PCIE) < 0.6, (z_lo, z_hi)
    # it leaves the PSU's socket (face at X 377) straight for 25 mm, climbs to the lower shelf past the shelf's end
    # (X 300) with a 20 mm bend, turns over at X 32 past the shelves' other end (X 40) and comes back on the upper one
    pcie = [(360, 19, 130), (335, 19, 130), (310, yc, z_lo), (32, yc, z_lo), (32, yc, z_hi), (234, yc, z_hi),
            (234, 22, 176), (234, 7.35, 176), (234, 7.35, 163)]
    pcie_r = [20.0, 20.0, R_PCIE, R_PCIE, R_PCIE, R_PCIE, R_PCIE]
    # fan leads: the slack folds flat on the fan frame (top at Z 124.5), each layer on the one below, under the shelf
    # (lengths close to the usual 300 mm fan lead)
    f1 = [(160, 42, 125), (160, 48, 127.0)] + serp(150, 112, 48, 127.0, 3.6, 3)[1:] + [(122, 41, 127.0), (160, 38, 127.0), (245, 37, 127.0), (255, 37, 128)]   # Y 37-41: inboard of fan 2's folds
    f2 = [(280, 42, 125), (276, 48, 127.0)] + serp(245, 190, 48, 127.0, 3.6, 3)[1:] + [(196, 43, 127.0), (250, 43, 127.0), (255, 43, 128)]
    # backplate fan: folds flat on its own frame, then lies across the backplate, the PCB edge (Z 125) and the heatsink
    bp = [(200, -20, 124.5), (198, -25, 127.0)] + serp(190, 100, -25, 127.0, 3.6, 2)[1:] + [(200, -12, 126.8), (200, 20, 126.8), (245, 22, 126.8), (255, 34, 128)]
    sp = [(289.6, 25.6, 142.0), (289.6, 30.0, 140.0), (275.0, 38.0, 133.0), (269.0, 39.0, 131.0)]
    return {"pcie": (pcie, pcie_r), "Fan1_lead": (f1, R_FAN), "Fan2_lead": (f2, R_FAN), "Backplate_fan_lead": (bp, R_FAN), "Splitter_lead": (sp, 6.0)}


def build(doc_name="bc250_case"):
    a = App.getDocument(doc_name)
    hd = next(d for d in App.listDocuments().values() if d.FileName.endswith("bc250_case/parts/harness.FCStd"))
    hp = next(o for o in hd.Objects if o.TypeId == "App::Part")
    info = {}
    for name, (pts, R) in routes().items():
        w, probs = filleted(pts, R if isinstance(R, list) else [R] * (len(pts) - 2))
        info[name] = (round(w.Length), probs)
        if name == "pcie":
            offs = [V(0, dy, dz) for dy in (-PITCH / 2, PITCH / 2) for dz in (-1.5 * PITCH, -0.5 * PITCH, 0.5 * PITCH, 1.5 * PITCH)]
            for i, off in enumerate(offs):
                o = hd.getObject(f"PCIe_wire_{i + 1}")
                o.Shape = tube(w, 1.5, off)
        else:
            hd.getObject(name).Shape = tube(w, FAN_OD / 2)
    # the plug in the PSU's socket: its back end 1 mm off the PSU's socket face (X 377)
    pg = hd.getObject("PCIe_plug_PSU")
    s = pg.Shape.copy()
    s.translate(V(376.0 - s.BoundBox.XMax, 0, 0))
    pg.Shape = s
    # the splitter's junction sits on the second fan's frame
    j = hd.getObject("Splitter_junction")
    s = j.Shape.copy()
    s.translate(V(0, 0, 124.6 - s.BoundBox.ZMin))
    j.Shape = s
    hd.recompute()
    hd.save()
    a.recompute()
    return info


if __name__ == "__main__":
    print(build())
