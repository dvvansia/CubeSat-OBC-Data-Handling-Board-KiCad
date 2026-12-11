#!/usr/bin/env bash
# Manufacturing and documentation exports for the CubeSat OBC (KiCad 9 kicad-cli).
# Usage:  cd 05_Documentation/scripts && bash export_all.sh
set -e
PRJ="$(cd ../.. && pwd)"
CLI="/c/Program Files/KiCad/9.0/bin/kicad-cli.exe"
PCB="$PRJ/01_KiCad_Project/CubeSat_OBC.kicad_pcb"
SCH="$PRJ/01_KiCad_Project/CubeSat_OBC.kicad_sch"
MFG="$PRJ/01_KiCad_Project/Manufacturing"
EXP="$PRJ/06_Exports"
mkdir -p "$MFG/Gerbers" "$MFG/Drill" "$MFG/Assembly" "$EXP/Renders" "$PRJ/05_Documentation/ERC_DRC"

echo "== ERC / DRC"
"$CLI" sch erc --severity-all -o "$PRJ/05_Documentation/ERC_DRC/ERC_report.rpt" "$SCH" | grep -E "violations|messages" || true
"$CLI" pcb drc --schematic-parity --severity-all -o "$PRJ/05_Documentation/ERC_DRC/DRC_report.rpt" "$PCB" | grep -E "Found" || true
"$CLI" pcb drc --schematic-parity --severity-all --format json -o "$PRJ/05_Documentation/ERC_DRC/DRC_report.json" "$PCB" >/dev/null

echo "== Gerbers + drill"
rm -f "$MFG"/Gerbers/* "$MFG"/Drill/*
"$CLI" pcb export gerbers --layers "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" \
      --subtract-soldermask -o "$MFG/Gerbers" "$PCB" >/dev/null
"$CLI" pcb export drill --format excellon --excellon-units mm --excellon-separate-th --generate-map --map-format pdf \
      --drill-origin absolute -o "$MFG/Drill/" "$PCB" >/dev/null
"$CLI" pcb export pos --side both --format csv --units mm --exclude-dnp -o "$MFG/Assembly/CubeSat_OBC_pos.csv" "$PCB" >/dev/null
( cd "$MFG" && rm -f CubeSat_OBC_Gerbers_Drill.zip && python -c "
import zipfile,os
z=zipfile.ZipFile('CubeSat_OBC_Gerbers_Drill.zip','w',zipfile.ZIP_DEFLATED)
for d in ('Gerbers','Drill'):
    for f in sorted(os.listdir(d)): z.write(os.path.join(d,f), os.path.join(d,f))
z.close()" )

echo "== PDFs"
"$CLI" sch export pdf -o "$EXP/CubeSat_OBC_Schematic.pdf" "$SCH" >/dev/null
"$CLI" pcb export pdf --layers "F.Cu,Edge.Cuts,F.Silkscreen" --include-border-title -o "$EXP/CubeSat_OBC_PCB_L1_Top.pdf" "$PCB" >/dev/null
"$CLI" pcb export pdf --layers "In1.Cu,Edge.Cuts" --include-border-title -o "$EXP/CubeSat_OBC_PCB_L2_GND.pdf" "$PCB" >/dev/null
"$CLI" pcb export pdf --layers "In2.Cu,Edge.Cuts" --include-border-title -o "$EXP/CubeSat_OBC_PCB_L3_3V3.pdf" "$PCB" >/dev/null
"$CLI" pcb export pdf --layers "B.Cu,Edge.Cuts,B.Silkscreen" --mirror --include-border-title -o "$EXP/CubeSat_OBC_PCB_L4_Bottom.pdf" "$PCB" >/dev/null
"$CLI" pcb export pdf --layers "F.Fab,Edge.Cuts" --include-border-title -o "$EXP/CubeSat_OBC_PCB_Assembly_Top.pdf" "$PCB" >/dev/null
python -c "
import pymupdf,sys,glob
out=pymupdf.open()
for f in ['L1_Top','L2_GND','L3_3V3','L4_Bottom','Assembly_Top']:
    out.insert_pdf(pymupdf.open(sys.argv[1]+'/CubeSat_OBC_PCB_'+f+'.pdf'))
out.save(sys.argv[1]+'/CubeSat_OBC_PCB.pdf')" "$EXP"

echo "== STEP"
"$CLI" pcb export step --subst-models --force -o "$EXP/CubeSat_OBC.step" "$PCB" 2>&1 | grep -iE "error|warn|could not|missing" | head -20 || true

echo "== BOM"
"$CLI" sch export bom -o "$EXP/CubeSat_OBC_BOM.csv" \
      --fields 'Reference,Value,${QUANTITY},Manufacturer,MPN,Spec,Footprint,${DNP}' \
      --labels 'References,Value,Qty,Manufacturer,MPN,Description,Footprint,DNP' \
      --group-by 'Value,Footprint,MPN,${DNP}' --ref-range-delimiter '' "$SCH" >/dev/null
"$CLI" sch export netlist -o "$EXP/CubeSat_OBC.net" "$SCH" >/dev/null

echo "== 3D renders"
for v in "top::" "bottom::" "iso:315,0,45:" ; do
  IFS=: read -r side rot _ <<< "$v"
  if [ -n "$rot" ]; then
    "$CLI" pcb render --quality high --rotate "$rot" --perspective -w 2000 -h 1500 --background opaque -o "$EXP/Renders/CubeSat_OBC_3D_iso.png" "$PCB" >/dev/null 2>&1
  else
    "$CLI" pcb render --quality high --side "$side" -w 2000 -h 2000 --background opaque -o "$EXP/Renders/CubeSat_OBC_3D_$side.png" "$PCB" >/dev/null 2>&1
  fi
done
ls -la "$EXP" "$EXP/Renders" "$MFG/Gerbers" "$MFG/Drill" "$MFG/Assembly"
