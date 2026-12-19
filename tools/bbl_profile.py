#!/usr/bin/env python3
"""Flatten a Bambu Lab system preset into one JSON for OrcaSlicer's CLI.

Bambu Studio ships its presets as JSON files that inherit from one another
(`inherits`) and pull parts from template files (`include`, e.g. a printer's
start/end G-code). OrcaSlicer's own copy is packed (.opc), and its CLI takes plain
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
        # `include` pulls settings (e.g. the machine's start/end G-code) from template files
        # in the same folder; the preset's own keys override them
        for inc in d.get("include", []):
            with open(os.path.join(base, kind, inc + ".json"), encoding="utf-8") as f:
                t = json.load(f)
            merged.update({k: v for k, v in t.items() if k not in ("name", "instantiation")})
        merged.update(d)
    merged.pop("inherits", None)
    merged.pop("include", None)
    merged["name"] = name
    merged["from"] = "User"
    for kv in overrides:
        k, _, v = kv.partition("=")
        merged[k] = v
    with open(out, "w", encoding="utf-8") as f:
        json.dump(merged, f, indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
