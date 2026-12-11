#!/usr/bin/env bash
# Regenerate the schematic and run every schematic check. Run from this folder.
# Usage: bash build_sch.sh [preview_dir]
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
PRJ="$HERE/../.."
KCLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
SCH="$PRJ/01_KiCad_Project/CubeSat_OBC.kicad_sch"
PREV="${1:-}"

python "$HERE/gen_obc.py" "$PRJ"
"$KCLI" sch erc --severity-all --exit-code-violations -o "$PRJ/05_Documentation/ERC_DRC/ERC_report.rpt" "$SCH" || true
grep -E "^\*\* ERC messages|Errors|Warnings|^\[" "$PRJ/05_Documentation/ERC_DRC/ERC_report.rpt" | head -40
"$KCLI" sch export netlist -o "$PRJ/06_Exports/CubeSat_OBC.net" "$SCH" >/dev/null
python "$HERE/verify_nets.py" "$PRJ" | grep -E "checked|nets:|MISMATCH|WRONG| BAD"
"$KCLI" sch export pdf -o "$PRJ/06_Exports/CubeSat_OBC_Schematic.pdf" "$SCH" >/dev/null
if [ -n "$PREV" ]; then
  python - "$PRJ/06_Exports/CubeSat_OBC_Schematic.pdf" "$PREV" <<'EOF'
import sys, pymupdf
d = pymupdf.open(sys.argv[1])
for i, p in enumerate(d):
    p.get_pixmap(dpi=110).save("%s/sch%d.png" % (sys.argv[2], i))
print("previews:", len(d))
EOF
fi
