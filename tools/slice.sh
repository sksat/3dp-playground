#!/usr/bin/env bash
# Slice a print-oriented STL with OrcaSlicer's CLI into a checked .gcode.3mf.
#
# Usage: tools/slice.sh PART.stl OUTDIR NAME [BLOCKER.stl ...]
#   PART.stl      the part, already in print orientation (bottom at Z = 0)
#   OUTDIR/NAME.gcode.3mf is written; BLOCKER.stl are support-blocker volumes
#   in the same coordinates (optional)
#
# Settings (environment, Bambu Studio preset names):
#   MACHINE   (Bambu Lab A1 mini 0.4 nozzle)   PROCESS (0.20mm Standard @BBL A1M)
#   FILAMENT  (Generic PETG @BBL A1M)          BED     (Textured PEI Plate)
#   SUPPORT   (tree(auto); "none" disables)    BED_CENTER ("90 90")
#   BBL_PROFILES (/opt/bambustudio-bin/resources/profiles/BBL)   ORCA (orca-slicer)
#
# The result is checked with tools/check_gcode.py against the machine the preset
# names; a file that fails is renamed REFUSED.gcode.3mf and the script fails.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 3 ] || { sed -n '2,17p' "$0"; exit 2; }
part=$1; outdir=$2; name=$3; shift 3
MACHINE=${MACHINE:-Bambu Lab A1 mini 0.4 nozzle}
PROCESS=${PROCESS:-0.20mm Standard @BBL A1M}
FILAMENT=${FILAMENT:-Generic PETG @BBL A1M}
BED=${BED:-Textured PEI Plate}
SUPPORT=${SUPPORT:-tree(auto)}
BED_CENTER=${BED_CENTER:-90 90}
BBL_PROFILES=${BBL_PROFILES:-/opt/bambustudio-bin/resources/profiles/BBL}
ORCA=${ORCA:-orca-slicer}

work="$outdir/.work"
rm -rf "$outdir"
mkdir -p "$work"
python3 "$here/bbl_profile.py" "$BBL_PROFILES" machine "$MACHINE" "$work/machine.json"
if [ "$SUPPORT" = none ]; then sup=(enable_support=0); else sup=(enable_support=1 "support_type=$SUPPORT"); fi
python3 "$here/bbl_profile.py" "$BBL_PROFILES" process "$PROCESS" "$work/process.json" "curr_bed_type=$BED" "${sup[@]}"
python3 "$here/bbl_profile.py" "$BBL_PROFILES" filament "$FILAMENT" "$work/filament.json"
# shellcheck disable=SC2086
python3 "$here/orca_project_3mf.py" "$part" "$work/$name.3mf" $BED_CENTER "$@"
"$ORCA" --load-settings "$work/machine.json;$work/process.json" --load-filaments "$work/filament.json" \
    --orient 0 --arrange 0 --slice 0 --export-statistics --export-3mf "$name.gcode.3mf" \
    --outputdir "$outdir" "$work/$name.3mf" > "$work/orca.log" 2>&1 || { tail -5 "$work/orca.log"; exit 1; }
python3 - "$outdir" <<'PY'
import json, sys
d = sys.argv[1]
r = json.load(open(f"{d}/result.json"))
s = json.load(open(f"{d}/plate_1.statistics.json"))["summary"]
print(r["error_string"], "%d min, %.1f g" % (s["time"] / 60, s["weight"]))
for w in r.get("warnings", []):
    print("warning:", w["text"])
PY
# expected machine: the preset's printer_model without the maker ("Bambu Lab A1 mini" -> "A1 mini")
machine_name=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["printer_model"].removeprefix("Bambu Lab ").strip())' "$work/machine.json")
python3 "$here/check_gcode.py" "$outdir/$name.gcode.3mf" "$machine_name" \
    || { mv "$outdir/$name.gcode.3mf" "$outdir/REFUSED.gcode.3mf"; exit 1; }
