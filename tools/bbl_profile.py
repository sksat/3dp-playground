#!/usr/bin/env python3
"""Flatten a Bambu Lab system preset into one JSON for OrcaSlicer's CLI.

Bambu Studio ships its presets as JSON files that inherit from one another
(`inherits`). OrcaSlicer's own copy is packed (.opc), and its CLI takes plain
JSON, so this resolves the chain and writes a single file.

Usage:
  bbl_profile.py PROFILES_DIR {machine,process,filament} NAME OUT.json [key=value ...]

  PROFILES_DIR  e.g. /opt/bambustudio-bin/resources/profiles/BBL
  key=value     settings to override after flattening (string values, as in the presets)
"""
import json
import os
import sys


def main() -> None:
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    base, kind, name, out, *overrides = sys.argv[1:]
    chain = []
    n = name
    while n:
        path = os.path.join(base, kind, n + ".json")
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        chain.append(d)
        n = d.get("inherits")
    merged: dict = {}
    for d in reversed(chain):
        merged.update(d)
    merged.pop("inherits", None)
    merged["name"] = name
    merged["from"] = "User"
    for kv in overrides:
        k, _, v = kv.partition("=")
        merged[k] = v
    with open(out, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
