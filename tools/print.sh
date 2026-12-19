#!/usr/bin/env bash
# Send a sliced file to the printer with the bambu CLI, but only after checking it
# (tools/check_gcode.py) against the model of the printer it is going to.
#
# Usage: tools/print.sh FILE.gcode.3mf [bambu job start options...]
#   e.g. tools/print.sh out.gcode.3mf --ams-map 0 --dry-run
#        tools/print.sh out.gcode.3mf --ams-map 0 --confirm
# --printer NAME, if given, picks the bambu profile (and so the model checked against).
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
[ $# -ge 1 ] || { sed -n '2,8p' "$0"; exit 2; }
file=$1; shift
prof=()
args=("$@")
for i in "${!args[@]}"; do
    if [ "${args[$i]}" = --printer ]; then prof=(--printer "${args[$((i + 1))]}"); fi
done
model=$(bambu config show "${prof[@]}" --json | python3 -c 'import json,sys; print(json.load(sys.stdin)["model"])')
# bambu profile model -> machine name in Bambu's start G-code
case "$model" in
    a1mini) machine="A1 mini" ;;
    a1) machine="A1" ;;
    p1p) machine="P1P" ;;
    p1s) machine="P1S" ;;
    *) echo "print.sh: no machine name known for printer model '$model'; add it here first" >&2; exit 1 ;;
esac
python3 "$here/check_gcode.py" "$file" "$machine" || { echo "print.sh: not sending $file" >&2; exit 1; }
exec bambu job start --upload "$file" "$@"
