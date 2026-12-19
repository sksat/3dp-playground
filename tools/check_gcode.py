#!/usr/bin/env python3
"""Refuse a sliced G-code that does not belong to the intended printer.

Checks a .gcode or .gcode.3mf (plate 1) before it is sent to a printer:
  1. the start G-code names the expected machine (Bambu presets begin it with
     ";===== machine: <name> =====");
  2. every move stays inside the machine's travel: the printable area widened by
     MARGIN (the start/end G-code legitimately parks, wipes and purges just
     outside the bed), and Z at most the printable height.
Positions are tracked through G90/G91 and G92; homing (G28) forgets the axes it
homes until they are set again.

Usage:
  check_gcode.py FILE MACHINE_NAME [--margin MM]
    MACHINE_NAME  as in the start G-code, e.g. "A1 mini"

Exit status 1 with the offending lines when a check fails.
"""
import re
import sys
import zipfile

AXES = "XYZ"


def load(path):
    if path.endswith(".3mf"):
        with zipfile.ZipFile(path) as z:
            return z.read("Metadata/plate_1.gcode").decode()
    with open(path, encoding="utf-8") as f:
        return f.read()


def config(text, key):
    m = re.search(rf"^; {key} = (.*)$", text, re.M)
    return m.group(1).strip() if m else None


def main() -> None:
    args = sys.argv[1:]
    margin = 25.0
    if "--margin" in args:
        i = args.index("--margin")
        margin = float(args[i + 1])
        del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    path, machine = args
    text = load(path)
    errors = []

    # 1. machine named in the start G-code
    m = re.search(r";=+ machine: ([^=\n]+?) =", text)
    named = m.group(1).strip() if m else None
    if named != machine:
        errors.append(f"start G-code is for machine {named!r}, expected {machine!r}")

    # 2. travel limits from the embedded config
    area = config(text, "printable_area")
    height = config(text, "printable_height")
    if not area or not height:
        errors.append("printable_area / printable_height missing from the G-code config")
        xs = ys = [0.0]
        zmax = 0.0
    else:
        pts = [tuple(map(float, p.split("x"))) for p in area.split(",")]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zmax = float(height)
    lo = {"X": min(xs) - margin, "Y": min(ys) - margin, "Z": -margin}
    hi = {"X": max(xs) + margin, "Y": max(ys) + margin, "Z": zmax}

    pos = {a: None for a in AXES}
    relative = False
    bad = []
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.split(";", 1)[0].strip()
        if not line:
            continue
        word = line.split()[0].upper()
        vals = {a: float(v) for a, v in re.findall(r"\b([XYZ])(-?\d*\.?\d+)", line.upper())}
        if word == "G90":
            relative = False
        elif word == "G91":
            relative = True
        elif word == "G28":
            for a in (vals.keys() or AXES) if vals else AXES:
                pos[a] = None
        elif word == "G92":
            pos.update(vals)
        elif word in ("G0", "G1", "G2", "G3"):
            for a, v in vals.items():
                if relative:
                    pos[a] = None if pos[a] is None else pos[a] + v
                else:
                    pos[a] = v
                p = pos[a]
                if p is not None and not (lo[a] - 1e-6 <= p <= hi[a] + 1e-6):
                    bad.append(f"  line {n}: {raw.strip()}  ({a} = {p:g}, allowed {lo[a]:g}..{hi[a]:g})")
    if bad:
        errors.append(f"{len(bad)} moves leave the machine's travel:")
        errors.extend(bad[:20])

    if errors:
        print(f"{path}: REFUSED", file=sys.stderr)
        for e in errors:
            print(e, file=sys.stderr)
        sys.exit(1)
    print(f"{path}: ok (machine {named}, moves within X {lo['X']:g}..{hi['X']:g}, "
          f"Y {lo['Y']:g}..{hi['Y']:g}, Z up to {hi['Z']:g})")


if __name__ == "__main__":
    main()
