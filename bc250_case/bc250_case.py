# BC-250 case: board standing on its straight long edge with the power tab at the top, PSU at the far end with its rear on the end plate.
# Frame (bottom tray, end plates, top plate) + side panels, split for an A1 mini (180 mm cube).
# Run as a FreeCAD macro (or exec it in the Python console): write_print_parts() rebuilds print/*.FCStd,
# which bc250_case.FCStd links. build() alone returns {part name: shape} in case coordinates.
#
# Case coordinates (same as bc250_case.FCStd, the assembly):
#   X: length, 0 = inside face of the I/O end; Y: across, heatsink/fan side is +Y; Z: up, 0 = inside floor.
# Contents:
#   PCB Y 0..1.6; straight edge (board y=122) at Z 3, main top edge Z 125 over X 0..207, power tab up to Z 147.
#   Heatsink Y 1.6..27.6, Z 5.5..123.5; backplate Y -4.5..-2.
#   Heatsink fans X 47..287, Y 27.6..52.6, Z 4.5..124.5 (exhaust +Y); backplate fan X 165..285, Y -31.5..-6.5.
#   PSU X 340..480 (rear face against the inside of the end plate), Y -35.5..50.5, Z 5..155, fan toward -Y.
#
# Assembly: tray pieces slid together at the dovetail seams and screwed -> end plates -> board drops in from above (bracket into the open slot,
# bracket tab onto the ledge, straight edge onto the floor rail, rear holes onto the floor block) -> PSU onto the
# cradles, rear screwed to the end plate -> cables -> top plate (clamps catch the board's top edges) -> side
# panels with the fans.
import math

import FreeCAD as App
import Part

V = App.Vector

P = dict(
    wall=3.0, corner_r=4.0,
    ix0=0.0, ix1=517.0, iy0=-37.5, iy1=52.6, iz0=0.0, iz1=187.0,
    tray_h=20.0, tray_rim=(4.0, 10.0), top_rim=(7.0, 10.0),   # rims (width, height): panel screws sit mid-height, 5 mm from each seam
    # four pieces a row: seams clear of the fans, the PSU (no room for seam ears beside it), the PSU intake and the
    # top's intake slots; every piece within 180 mm including the dovetail tongues and the I/O ledge
    split_tray=(140.0, 300.0, 350.0), split_top=(136.0, 271.0, 400.0),
    split_fan=(167.0, 330.0, 420.0), split_back=(155.0, 315.0, 378.0),
    m3_clear=3.4, insert_d=4.2, insert_depth=6.0,
    fan_hole=5.0, fan_pitch=105.0, fan_open=117.0,   # clearance for 5 mm self-tapping fan screws
    shelves=(146.0, 161.0),      # top faces of the cable shelves on the fan-side panel (harness_route.py)
    guard_cell=10.0, guard_rib=1.8, guard_t=2.4,   # honeycomb: 10 mm across flats, about 72 % open
    pcb_t=1.6, clr=0.4, io_slot_clr=0.3,          # PCB slots: walls print vertically (CLAUDE.md: 0.4-0.5 on vertical faces)
    rim_gap=0.3,                 # panels and end plates slide over the rims
    seam_gap=0.2,                # between split pieces: size error and elephant's foot
    psu_clr=0.8, psu_stop_clr=0.5,   # ATX PSUs vary about +-0.5 mm
    dovetail_y=(-15.0, 17.0), dovetail_clr=0.25,   # clear of the back wall ears and the fan pads; flank clearance ~0.2 mm
    # 70 mm between the board's end (X 307) and the PSU's socket face, so its cables can leave straight and bend gently
    psu=(377.0, 517.0, -35.5, 50.5, 5.0, 155.0),   # rear face on the inside of the end plate, screwed through it
)
SIDE_SCREW_X = (20.0, 120.0, 200.0, 290.0, 360.0, 450.0, 500.0)


# Every screw, nut and heat-set insert, recorded where its hole is cut: dicts with type/size/length, the position of
# the head bearing face (screws), the top face (inserts) or the bottom face (nuts), and the direction the part points
# into the material. place_fasteners() turns them into Fasteners Workbench objects in the assembly.
FASTENERS = []


def fastener(kind, size, pos, direction, length=None, group=""):
    FASTENERS.append(dict(kind=kind, size=size, length=length, pos=pos, dir=direction, group=group))


def box(x0, y0, z0, x1, y1, z1):
    return Part.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(c, d, h, axis):
    return Part.makeCylinder(d / 2, h, V(*c), V(*axis))


def build():
    w = P["wall"]; th = P["tray_h"]; t = P["pcb_t"]; clr = P["clr"]
    ix0, ix1, iy0, iy1, iz0, iz1 = (P[k] for k in ("ix0", "ix1", "iy0", "iy1", "iz0", "iz1"))
    px0, px1, py0, py1, pz0, pz1 = P["psu"]
    m3, ins_d, ins_l = P["m3_clear"], P["insert_d"], P["insert_depth"]
    big = 2000.0
    FASTENERS.clear()

    outer = box(ix0 - w, iy0 - w, iz0 - w, ix1 + w, iy1 + w, iz1 + w)
    outer = outer.makeFillet(P["corner_r"], outer.Edges)
    shell = outer.cut(box(ix0, iy0, iz0, ix1, iy1, iz1))
    reg = {
        "tray": box(-big, -big, -big, big, big, th),
        "top": box(-big, -big, iz1, big, big, big),
        "end_io": box(-big, iy0 - w - 1, th, ix0, iy1 + w + 1, iz1),
        "end_psu": box(ix1, iy0 - w - 1, th, big, iy1 + w + 1, iz1),
        "side_fan": box(ix0, iy1, th, ix1, big, iz1),
        "side_back": box(ix0, -big, th, ix1, iy0, iz1),
    }
    parts = {k: shell.common(r) for k, r in reg.items()}

    rt, rh = P["tray_rim"]; tt, trh = P["top_rim"]
    g = P["rim_gap"]
    # the tray rim stays joined to the tray walls below Z 20 and steps in by rim_gap above, where the panels sit
    # (from the floor up, so it needs no support when the tray prints floor-down)
    tray_rim = box(ix0, iy0, 0.0, ix1, iy1, th).fuse(box(ix0 + g, iy0 + g, th - 0.01, ix1 - g, iy1 - g, th + rh))
    tray_rim = tray_rim.cut(box(ix0 + rt, iy0 + rt, -1.0, ix1 - rt, iy1 - rt, th + rh + 1))
    top_rim = box(ix0 + g, iy0 + g, iz1 - trh, ix1 - g, iy1 - g, iz1 + 0.01).cut(box(ix0 + tt, iy0 + tt, iz1 - trh - 1, ix1 - tt, iy1 - tt, iz1 + 1))
    # the tray rim must not hit what sits low: fans (Z >= 4.5) and backplate fan on the sides, PSU cradle lips
    tray_rim = tray_rim.cut([box(46.0, iy1 - rt - 1, -1.0, 288.0, iy1 + 1, th + rh + 1),
                             box(164.0, iy0 - 1, -1.0, 286.0, iy0 + rt + 1, th + rh + 1),
                             box(px0 - 2.0, iy0 - 1, -1.0, ix1 + 1, iy1 + 1, th + rh + 1),     # PSU is 2 mm off the walls
                             box(ix0 - 1, -2.5, -1.0, ix0 + rt + 1, 28.0, th + rh + 1)])    # board and bracket at the I/O end

    # ---- I/O end: slot open to the top for the bracket (Y -1..26.5, Z 8..120), tab fold at the bottom ----
    # the bracket is 27.5 mm wide (Y -1.0..26.5); the board's rail, not the slot, locates it, so the slot only has to
    # clear it: 0.3 mm a side
    sy0, sy1 = -1.0 - P["io_slot_clr"], 26.5 + P["io_slot_clr"]
    io_slot = box(-w - 1, sy0, 7.0, 1.0, sy1, iz1 + 1.0)
    tab_notch = box(-w - 1, 1.5, 6.5, 1.0, 26.5, 8.5)
    # the screw lines up with the hole in the bracket's fold: board x -12.3, 6.7 mm from the PCB's back face (torassk's
    # board STEP). The ledge stops at -16.5 so tray_1 stays within the A1 mini bed; the fold's tip overhangs it by 1.6 mm.
    io_hole = (-12.3, 6.7)
    ledge = box(-w - 13.5, 1.5, -w, -w + 0.01, 26.5, 6.5).cut(cyl((*io_hole, 6.5 - ins_l), ins_d, ins_l + 1, (0, 0, 1)))
    fastener("IUTHeatInsert", "M3", (*io_hole, 6.5), (0, 0, -1), group="I/O bracket")
    fastener("ISO7045", "M3", (*io_hole, 8.0), (0, 0, -1), "6", group="I/O bracket")
    parts["end_io"] = parts["end_io"].cut([io_slot, tab_notch])

    # ---- far end: PSU rear opening + 4 screws (ATX rear holes) ----
    rear_open = box(ix1 - 1, py0 + 9.0, pz0 + 9.0, ix1 + w + 1, py1 - 9.0, pz1 - 9.0)   # plate keeps a border for the 4 screws
    psu_screws = [cyl((ix1 - 1, y, z), 3.8, w + 2, (1, 0, 0)) for y in (py1 - 6.0, py0 + 6.0) for z in (pz1 - 6.0, pz0 + 6.0)]   # #6-32 clearance
    for y in (py1 - 6.0, py0 + 6.0):
        for z in (pz1 - 6.0, pz0 + 6.0):
            fastener("ASMEB18.6.3.16A", "#6", (ix1 + w, y, z), (-1, 0, 0), "1/4in", group="PSU")
    parts["end_psu"] = parts["end_psu"].cut([rear_open] + psu_screws)

    # ---- side panels: fan openings, PSU intake, backplate fan standoffs ----
    s = P["fan_pitch"] / 2
    def fan_screws(xc, zc, outward, length):
        # the fans' own #6 thread-forming screws, cutting into the 4.3 mm frame holes
        for dx in (-s, s):
            for dz in (-s, s):
                y_out = iy1 + w if outward > 0 else iy0 - w
                fastener("ASMEB18.6.3.16A", "#6", (xc + dx, y_out, zc + dz), (0, -outward, 0), length, group="fans")
    def fan_cut(xc, zc, y_face, axis):
        c = [cyl((xc, y_face, zc), P["fan_open"], w + 2, (0, axis, 0))]
        c += [cyl((xc + dx, y_face, zc + dz), P["fan_hole"], w + 2, (0, axis, 0)) for dx in (-s, s) for dz in (-s, s)]
        return c
    def fan_guard(xc, zc, y_outer, inward):
        # finger guard in the opening: a honeycomb flush with the outer face. 10 mm hexagons stay under the 12 mm
        # test finger; straight ribs print cleanly in PETG. The plate reaches 0.8 mm into the wall around it.
        cell, rib, gt = P["guard_cell"], P["guard_rib"], P["guard_t"]
        y0 = y_outer if inward > 0 else y_outer - gt
        r_out = P["fan_open"] / 2 + 0.8
        plate = cyl((xc, y0, zc), 2 * r_out, gt, (0, 1, 0))
        pitch = cell + rib
        rc = cell / math.sqrt(3)              # hexagon corner radius from its flat-to-flat size
        holes = []
        n = int(r_out / pitch) + 2
        for j in range(-n, n + 1):
            for i in range(-n, n + 1):
                # columns run vertically with flat-topped cells: where the guard prints upright (in the tray wall)
                # the cell sides stand at 60 deg and the tops are short bridges
                cx = xc + j * pitch * math.sqrt(3) / 2
                cz = zc + (i + (0.5 if j % 2 else 0.0)) * pitch
                if math.hypot(cx - xc, cz - zc) > r_out + rc:
                    continue
                pts = [V(cx + rc * math.cos(math.radians(a_)), y0 - 1.0, cz + rc * math.sin(math.radians(a_))) for a_ in range(0, 361, 60)]
                holes.append(Part.Face(Part.makePolygon(pts)).extrude(V(0, gt + 2.0, 0)))
        g = plate.cut(Part.makeCompound(holes))
        # keep only the honeycomb inside the opening (the 0.8 mm rim overlaps the wall)
        return g.common(cyl((xc, y0 - 0.01, zc), 2 * r_out, gt + 0.02, (0, 1, 0)))
    # the fans reach down into the tray wall (Z < 20): openings, screw holes and guards are shared with the tray
    fz = 125.0 - 60.5          # centred on the heatsink fins (case Z 5.5..123.5)
    for xc in (107.0, 227.0):
        fan_screws(xc, fz, 1, "3/8in")
    low = box(-big, -big, -big, big, big, th)
    fan_side_cuts = fan_cut(107.0, fz, iy1 - 1, 1) + fan_cut(227.0, fz, iy1 - 1, 1)
    fan_side_guards = fan_guard(107.0, fz, iy1 + w, -1).fuse(fan_guard(227.0, fz, iy1 + w, -1))
    parts["side_fan"] = parts["side_fan"].cut(fan_side_cuts).fuse(fan_side_guards.cut(low))
    parts["tray"] = parts["tray"].cut(fan_side_cuts).fuse(fan_side_guards.common(low))
    bfx, bfz = 225.0, 125.0 - 61.0     # centred on the backplate (case Z 3.7..124.2)
    fan_screws(bfx, bfz, -1, "1/2in")                      # through the 6 mm standoffs
    back_cuts = fan_cut(bfx, bfz, iy0 - w - 1, 1) + [cyl((px1 - 75.0, iy0 - w - 1, 155.0 - 75.0), P["fan_open"], w + 2, (0, 1, 0))]
    back_guard = fan_guard(bfx, bfz, iy0 - w, 1).fuse(fan_guard(px1 - 75.0, 155.0 - 75.0, iy0 - w, 1))   # backplate fan, PSU intake
    sb = parts["side_back"].cut(back_cuts).fuse(back_guard.cut(low))
    parts["tray"] = parts["tray"].cut(back_cuts).fuse(back_guard.common(low))
    for dx in (-s, s):
        for dz in (-s, s):
            c = (bfx + dx, iy0 - 0.01, bfz + dz)
            boss = cyl(c, 9.0, 6.0, (0, 1, 0)).cut(cyl((c[0], iy0 - 1, c[2]), 3.6, 9.0, (0, 1, 0)))
            sb = sb.fuse(boss.cut(low))                       # the lower pair stands on the tray wall
            parts["tray"] = parts["tray"].fuse(boss.common(low))
    parts["side_back"] = sb

    # ---- tray: rim, floor rail for the board's straight edge, rear-hole block, PSU cradles, feet, ledge ----
    tray = parts["tray"].fuse(tray_rim)
    # rail: PCB edge sits at Z 3; lips 2.3 mm up on the heatsink side (heatsink starts Z 5.5) and in the 2 mm gap
    # between PCB and backplate on the other side
    rail = box(ix0, -1.9, 0.0, 307.0, 4.0, 3.0)
    rail = rail.fuse([box(ix0, t + clr, 2.9, 307.0, 4.0, 5.3), box(ix0, -1.8, 2.9, 307.0, -clr, 5.3)])
    tray = tray.fuse(rail)
    # original rear-bracket holes (board 298.5, y 93.5/103.5 -> Z 31.5/21.5), screws from the heatsink side
    for z in (125.0 - 93.5, 125.0 - 103.5):
        fastener("IUTHeatInsert", "M3", (298.5, 0.0, z), (0, -1, 0), group="board")
        fastener("ISO7045", "M3", (298.5, t, z), (0, -1, 0), "6", group="board")
    rb = box(289.0, -14.0, 0.0, 306.0, -0.01, 38.5).cut(   # backplate returns above Z 39
        [cyl((298.5, 0.5, z), ins_d, ins_l + 0.5, (0, -1, 0)) for z in (125.0 - 93.5, 125.0 - 103.5)])
    tray = tray.fuse(rb)
    for x0 in (px0 + 2.0, px1 - 17.0):
        cr = box(x0, iy0, 0.0, x0 + 15.0, iy1, pz0).fuse(
            [box(x0, iy0, pz0 - 0.01, x0 + 15.0, py0 - P["psu_clr"], pz0 + 12.0), box(x0, py1 + P["psu_clr"], pz0 - 0.01, x0 + 15.0, iy1, pz0 + 12.0)])
        tray = tray.fuse(cr)
    tray = tray.fuse(box(px0 - 5.0, -34.0, 0.0, px0 - P["psu_stop_clr"], -9.0, 30.0))      # stop at the PSU's socket face, below the sockets
    tray = tray.cut(box(-w - 1, 1.5, 6.5, 1.0, 26.5, th + rh + 1)).cut(box(-w - 1, sy0, 7.0, 1.0, sy1, th + rh + 1)).fuse(ledge)
    tray = tray.cut([rear_open] + psu_screws)   # opening and the two lower PSU screws are in the low end wall
    # raised floor under the fans: their 120 mm frames sit 4.5 mm (backplate fan 4 mm) above the floor, centred on the
    # heatsink and backplate; pads 0.1 mm under the frames carry them instead of the screws alone
    half = 60.0
    pads = [box(fx - half, 27.55, -0.01, fx + half, iy1, fz - half - 0.1) for fx in (107.0, 227.0)]
    pads.append(box(bfx - half, iy0, -0.01, bfx + half, -6.45, bfz - half - 0.1))
    # the fan model's frame has a 0.5 mm cable-exit bump in the middle of its lower edge: relieve the pads there
    pads = [p_.cut(box(p_.BoundBox.Center.x - 8.0, -big, p_.BoundBox.ZMax - 0.6, p_.BoundBox.Center.x + 8.0, big, big)) for p_ in pads]
    tray = tray.fuse(pads)
    parts["tray"] = tray

    # ---- top plate: rim, clamps over the board's top edges, intake slots over the heatsink side ----
    def clamp(x0, x1, z_edge):
        # back jaw only in the 2 mm gap between PCB and backplate (Y -2..0)
        c = box(x0, -1.8, z_edge - 3.0, x1, 5.0, iz1 + 0.01).fuse(box(x0, -6.0, z_edge + 2.0, x1, 5.0, iz1 + 0.01))
        return c.cut(box(x0 - 1, -clr, z_edge - 3.1, x1 + 1, t + clr, z_edge + clr))
    # the bracket only fills the I/O slot up to Z 120 (the PCB top edge is at Z 125); the top plate brings a filler
    # down into the rest of the slot once the board is in
    slot_filler = box(-w, sy0 + clr, 120.3, 0.0, sy1 - clr, iz1 + 0.01)
    top = parts["top"].fuse([top_rim, clamp(33.0, 38.5, 125.0), clamp(207.5, 223.5, 147.0), slot_filler])
    top = top.cut([box(50.0 + k * 15.0, 8.0, iz1 - 1, 58.0 + k * 15.0, 46.0, iz1 + w + 1) for k in range(16)])
    parts["top"] = top

    # beside the PSU the side panels have no rim to screw into: a rabbet holds their bottom edge instead. The tray
    # wall keeps its outer half up to Z 20; its inner half stops 6 mm lower and the panel's inner half comes down there.
    rab_x0, rab_h, half, rc = px0 - 2.0, 6.0, w / 2, 0.2
    for side in (1, -1):
        y_in = iy1 if side > 0 else iy0
        y0, y1 = sorted((y_in, y_in + side * half))
        parts["tray"] = parts["tray"].cut(box(rab_x0, y0, th - rab_h, ix1, y1, th + 0.01))
        key = "side_fan" if side > 0 else "side_back"
        ly0, ly1 = sorted((y_in, y_in + side * (half - rc)))
        parts[key] = parts[key].fuse(box(rab_x0 + rc, ly0, th - rab_h + rc, ix1 - rc, ly1, th + 0.01))

    # ---- extra vents in the side panels, away from the fans: intake towards the heatsink's fin ends (X 47 and 287)
    # and along the backplate. Same honeycomb as the guards; the panels print flat, so the cells are plain through
    # holes. Kept 8 mm from screws, rims, the panel seams and the cable shelves ----
    def vent(x0, x1, z0, z1, y_face):
        cell, rib = P["guard_cell"], P["guard_rib"]
        pitch, rc = cell + rib, cell / math.sqrt(3)
        holes = []
        j = 0
        cx = x0 + rc
        while cx + rc <= x1:
            cz = z0 + cell / 2 + (pitch / 2 if j % 2 else 0.0)
            while cz + cell / 2 <= z1:
                pts = [V(cx + rc * math.cos(math.radians(a_)), y_face - 1.0, cz + rc * math.sin(math.radians(a_))) for a_ in range(0, 361, 60)]
                holes.append(Part.Face(Part.makePolygon(pts)).extrude(V(0, w + 2.0, 0)))
                cz += pitch
            cx += pitch * math.sqrt(3) / 2
            j += 1
        return holes
    parts["side_fan"] = parts["side_fan"].cut(vent(8.0, 40.0, 38.0, 135.0, iy1 - 0.5) + vent(293.0, 318.0, 38.0, 135.0, iy1 - 0.5))
    parts["side_back"] = parts["side_back"].cut(vent(8.0, 148.0, 38.0, 170.0, iy0 - w - 0.5))

    # ---- cable shelves on the fan-side panel: the PCIe lead's slack lies on them (harness_route.py) ----
    # two shelves above the fans (frame top Z 124.5) and under the top rim (Z 177), each with a lip rising at 45 deg
    # away from the panel, so the panel still prints outer face down without support
    for z_top in P["shelves"]:
        shx0, shx1, shy0 = 40.0, 300.0, iy1 - 12.6
        prof = [(iy1 + 0.01, z_top - 2.0), (shy0, z_top - 2.0), (shy0 - 4.0, z_top + 2.0), (shy0 - 2.6, z_top + 3.0),
                (shy0 + 1.2, z_top), (iy1 + 0.01, z_top)]
        shelf = Part.Face(Part.makePolygon([V(shx0, y_, z_) for y_, z_ in prof] + [V(shx0, prof[0][0], prof[0][1])])).extrude(V(shx1 - shx0, 0, 0))
        parts["side_fan"] = parts["side_fan"].fuse(shelf)

    # ---- screws: panels into the rims, end plates into the rims, inserts in the rims ----
    z_bot, z_top = th + rh / 2, iz1 - trh / 2
    def thru_y(x, z, side):
        y = iy1 + w + 1 if side > 0 else iy0 - w - 1
        return cyl((x, y, z), m3, w + 1.01, (0, -side, 0))
    def ins_y(x, z, side):
        y = iy1 + 0.01 if side > 0 else iy0 - 0.01
        return cyl((x, y, z), ins_d, ins_l, (0, -side, 0))
    blocked_bot = {1: (46.0, 288.0), -1: (164.0, 286.0)}      # no tray rim there (fans)
    for key, side in (("side_fan", 1), ("side_back", -1)):
        lo, hi = blocked_bot[side]
        # no bottom screws beside the PSU (no rim there: the PSU is 2 mm off the walls); a rabbet holds that edge
        xs_bot = [x for x in SIDE_SCREW_X if not lo <= x <= hi and x < px0 - 2.0] + ([320.0] if side > 0 else [60.0, 320.0])   # clear of the tray and panel seams
        parts[key] = parts[key].cut([thru_y(x, z_bot, side) for x in xs_bot] + [thru_y(x, z_top, side) for x in SIDE_SCREW_X])
        for x, z in [(x, z_bot) for x in xs_bot] + [(x, z_top) for x in SIDE_SCREW_X]:
            fastener("ISO7380-1", "M3", (x, iy1 + w if side > 0 else iy0 - w, z), (0, -side, 0), "8", group="panels")
            fastener("IUTHeatInsert", "M3", (x, iy1 - P["rim_gap"] if side > 0 else iy0 + P["rim_gap"], z), (0, -side, 0), group="panels")
        parts["tray"] = parts["tray"].cut([ins_y(x, z_bot, side) for x in xs_bot])
        parts["top"] = parts["top"].cut([ins_y(x, z_top, side) for x in SIDE_SCREW_X])
    # the I/O end's halves screw into the tray and top rims through their end faces
    xo, xi = ix0 - w - 1, ix0 - 0.01
    for y in (iy0 + 15.0, iy1 - 15.0):
        for z, tgt in ((z_bot, "tray"), (z_top, "top")):
            parts["end_io"] = parts["end_io"].cut(cyl((xo, y, z), m3, w + 1.01, (1, 0, 0)))
            parts[tgt] = parts[tgt].cut(cyl((xi, y, z), ins_d, ins_l, (1, 0, 0)))
            fastener("ISO7380-1", "M3", (xo + 1, y, z), (1, 0, 0), "8", group="end plates")
            fastener("IUTHeatInsert", "M3", (ix0 + P["rim_gap"], y, z), (1, 0, 0), group="end plates")

    # ---- the I/O end plate's two halves (either side of the bracket slot) belong to the side panels: each panel prints
    # flat with its half standing up, and the panels close round the bracket from the sides once the board is in ----
    eb = parts["end_io"].common(box(-big, -big, -big, big, sy0, big))
    ef = parts["end_io"].common(box(-big, sy1, -big, big, big, big))
    gz0, gz1, gl = th + rh + 0.5, iz1 - trh - 0.5, 4.0     # inside-corner gussets between the rims
    gusset_b = Part.Face(Part.makePolygon([V(0.0, iy0, gz0), V(gl, iy0, gz0), V(0.0, iy0 + gl, gz0), V(0.0, iy0, gz0)])).extrude(V(0, 0, gz1 - gz0))
    gusset_f = Part.Face(Part.makePolygon([V(0.0, iy1, gz0), V(gl, iy1, gz0), V(0.0, iy1 - gl, gz0), V(0.0, iy1, gz0)])).extrude(V(0, 0, gz1 - gz0))
    parts["side_back"] = parts["side_back"].fuse([eb, gusset_b])
    parts["side_fan"] = parts["side_fan"].fuse([ef, gusset_f])

    # ---- the PSU end plate is a frame round the PSU's rear: its two uprights belong to the side panels (standing up
    # when they print flat, like the I/O end), the bar over the window hangs from the top plate. Nothing bridges the
    # window. The PSU's lower rear screws go through the tray's end wall, the upper ones through the top's bar ----
    zs, sg2 = pz1 - 9.0, P["seam_gap"] / 2
    parts["top"] = parts["top"].fuse(parts["end_psu"].common(box(-big, -big, zs + sg2, big, big, big)))
    parts["side_back"] = parts["side_back"].fuse(parts["end_psu"].common(box(-big, -big, -big, big, 0.0, zs - sg2)))
    parts["side_fan"] = parts["side_fan"].fuse(parts["end_psu"].common(box(-big, 0.0, -big, big, big, zs - sg2)))

    # ---- split for the bed ----
    out = {}
    splits = {"tray": P["split_tray"], "top": P["split_top"], "side_fan": P["split_fan"], "side_back": P["split_back"]}
    for key, sp in splits.items():
        sx = (-big,) + sp + (big,)
        for i in range(len(sp) + 1):
            sg = P["seam_gap"] / 2
            x0 = sx[i] + (sg if i > 0 else 0.0)
            x1 = sx[i + 1] - (sg if i < len(sp) else 0.0)
            out[f"{key}_{i + 1}"] = parts[key].common(box(x0, -big, -big, x1, big, big)).removeSplitter()
    # floor seams: dovetail tongues through the whole floor thickness on the left piece; the right piece is lowered onto
    # them into matching through-sockets. Nothing roofs over a cavity, so both pieces print floor-down without bridges.
    # The joint takes the pull and the shear across the seam; the side panels and the top, split elsewhere and screwed
    # to both rims, keep the pieces from parting vertically. The floor is thickened to Z 3.5 around the joint, clear of
    # the board rail and the fan pads.
    sg = P["seam_gap"] / 2
    band_z = 3.5                       # top of the thickened floor
    dc = P["dovetail_clr"]
    # the bands stay clear of the backplate (Z 3.7 at Y -4.5..-2) and of the fan pads: heatsink fans from Y 27.55,
    # backplate fan from X 164.5
    y_bands = ((iy0 + P["rim_gap"], -5.0), (7.0, 27.0))
    def tongue(xs, yc, grow=0.0):
        # flanks flare about 22 deg: the 0.25 mm flank clearance then lets the seam open about 0.6 mm before they bear
        pts = [V(xs - 0.5, yc - 3.5 - grow, 0), V(xs + 12.0 + grow, yc - 8.5 - grow, 0),
               V(xs + 12.0 + grow, yc + 8.5 + grow, 0), V(xs - 0.5, yc + 3.5 + grow, 0)]
        return Part.Face(Part.makePolygon(pts + [pts[0]]))
    for i, xs in enumerate(P["split_tray"]):
        left, right = f"tray_{i + 1}", f"tray_{i + 2}"
        lb = [box(xs - 20.0, y0, -w, xs - sg, y1, band_z) for y0, y1 in y_bands]
        rb_ = [box(xs + sg, y0, -w, xs + 14.0, y1, band_z) for y0, y1 in y_bands]
        out[left] = out[left].fuse(lb).removeSplitter()
        out[right] = out[right].fuse(rb_).removeSplitter()
        for yc in P["dovetail_y"]:
            t = tongue(xs, yc).extrude(V(0, 0, band_z + w))
            t.translate(V(0, 0, -w))
            sock = tongue(xs, yc, dc).extrude(V(0, 0, band_z + w + 2.0))
            sock.translate(V(0, 0, -w - 1.0))
            out[left] = out[left].fuse(t)
            out[right] = out[right].cut(sock)
        # the dovetails locate the seam; an M3 x 16 across each side pulls it shut and stops the pieces parting
        # vertically. Where the wall is free, ears stand on its inside face; where the heatsink fan stands against the
        # wall, the bolt runs through the fan pad instead, its head and nut in pockets open to the top (the fans go in
        # later). Both bolt holes have a teardrop top so they print without a bridge.
        for side in (1, -1):
            y_wall = iy1 if side > 0 else iy0
            under_fan = side > 0 and 46.5 < xs < 287.5
            # bolt axis 7.5 mm in from the wall (5 mm in the fan pad): the head and a hex key clear the 4 mm rim
            yb = y_wall - side * (5.0 if under_fan else 7.5)
            zb = (-w + 4.4) / 2 if under_fan else 11.0             # mid-height of the pad, or of the ear
            hole = cyl((xs - 9.0, yb, zb), m3, 18.0, (1, 0, 0)).fuse(
                Part.Face(Part.makePolygon([V(xs - 9.0, yb - 1.2, zb + 1.2), V(xs - 9.0, yb, zb + 2.4), V(xs - 9.0, yb + 1.2, zb + 1.2),
                                            V(xs - 9.0, yb - 1.2, zb + 1.2)])).extrude(V(18.0, 0, 0)))
            if under_fan:
                # the head pocket is an open-top channel as long as the bolt (16 + 3 mm head): lay the bolt in it and
                # push it along into the hole
                head_p = box(xs - 8.0 - 19.5, yb - 3.2, zb - 3.0, xs - 8.0, yb + 3.2, 10.0)
                nut_p = box(xs + 5.6, yb - 3.05, zb - 3.3, xs + 8.4, yb + 3.05, 10.0)    # 5.5 mm flats + 0.3, upright
                out[left] = out[left].cut([hole, head_p])
                out[right] = out[right].cut([hole, nut_p])
            else:
                y0, y1 = sorted((y_wall, y_wall - side * 12.0))
                le = box(xs - 8.0, y0, band_z - 0.01, xs - sg, y1, 18.0)
                re_ = box(xs + sg, y0, band_z - 0.01, xs + 8.0, y1, 18.0)
                r_ = 3.35
                nut_p = Part.Face(Part.makePolygon([V(xs + 5.6, yb + r_ * math.cos(math.radians(a_)), zb + r_ * math.sin(math.radians(a_)))
                                                    for a_ in range(30, 391, 60)])).extrude(V(3.0, 0, 0))
                out[left] = out[left].fuse(le).cut(hole)
                out[right] = out[right].fuse(re_).cut([hole, nut_p])
            fastener("ISO7380-1", "M3", (xs - 8.0, yb, zb), (1, 0, 0), "16", group="floor seams")
            fastener("ISO4032", "M3", (xs + 5.6, yb, zb), (-1, 0, 0), group="floor seams")
        out[left] = out[left].removeSplitter(); out[right] = out[right].removeSplitter()
    return out


def fits_a1mini(shape, bed=180.0):
    b = shape.BoundBox
    dims = sorted((b.XLength, b.YLength, b.ZLength))
    return dims[-1] <= bed and dims[-2] <= bed, [round(v, 1) for v in dims]



def place_fasteners(doc, assembly, group_name="Fasteners"):
    """Add FASTENERS to the assembly as Fasteners Workbench objects (needs the workbench on FreeCAD's Mod path)."""
    import FastenersCmd
    old = doc.getObject(group_name)
    if old is not None:
        for g in list(old.Group):              # groups do not own their members: remove them explicitly
            for o in list(getattr(g, "Group", [])):
                doc.removeObject(o.Name)
            doc.removeObject(g.Name)
        doc.removeObject(old.Name)
    grp = assembly.newObject("App::DocumentObjectGroup", group_name)
    sub = {}
    for f in FASTENERS:
        if f["group"] not in sub:
            g = doc.addObject("App::DocumentObjectGroup", f["group"].replace(" ", "_").replace("/", "_"))
            g.Label = f["group"]
            grp.addObject(g)
            sub[f["group"]] = g
        o = doc.addObject("Part::FeaturePython", f["kind"].replace(".", "_").replace("-", "_"))
        FastenersCmd.FSScrewObject(o, f["kind"], None)
        o.Diameter = f["size"]
        o.recompute()                  # the Length choices depend on the diameter
        if f["length"] is not None and hasattr(o, "Length"):
            o.Length = f["length"]
            o.recompute()
            if str(o.Length) != f["length"]:
                raise ValueError(f'{f["kind"]} {f["size"]}: length {f["length"]} not available (got {o.Length})')
        if App.GuiUp:
            FastenersCmd.FSViewProviderTree(o.ViewObject)
        # Fasteners models point their shank (or the insert / nut body) along -Z from the origin
        o.Placement = App.Placement(V(*f["pos"]), App.Rotation(V(0, 0, -1), V(*f["dir"])))
        sub[f["group"]].addObject(o)
    doc.recompute()
    return len(FASTENERS)


COLORS = {"tray": (0.85, 0.85, 0.88), "top": (0.85, 0.85, 0.88), "end": (0.3, 0.3, 0.32),
          "side": (0.55, 0.6, 0.65)}


def write_print_parts(out_dir):
    """Regenerate print/<name>.FCStd. Each file holds an App::Part named like the file, which the assembly links to."""
    import os
    shapes = build()
    for name, shape in shapes.items():
        path = os.path.join(out_dir, f"{name}.FCStd")
        doc = next((d for d in App.listDocuments().values() if d.FileName == path), None)
        if doc is None:
            doc = App.openDocument(path) if os.path.exists(path) else App.newDocument(name)
        part = next((o for o in doc.Objects if o.TypeId == "App::Part"), None)
        if part is None:
            part = doc.addObject("App::Part", name)
        body = doc.getObject("Body") or doc.addObject("Part::Feature", "Body")
        body.Shape = shape
        if body not in part.Group:
            part.addObject(body)
        if App.GuiUp:
            body.ViewObject.ShapeColor = COLORS[name.split("_")[0]]
            body.ViewObject.DisplayMode = "Shaded"
        doc.recompute()
        doc.saveAs(path) if doc.FileName != path else doc.save()
    return sorted(shapes)


if __name__ == "__main__":
    # freecad --console / FreeCAD macro: regenerate the printed parts next to this script
    import os
    write_print_parts(os.path.join(os.path.dirname(os.path.abspath(__file__)), "print"))
