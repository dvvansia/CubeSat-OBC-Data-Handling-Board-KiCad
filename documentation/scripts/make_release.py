"""
Assemble 07_GitHub_Release/ from the working folders (local only; nothing is published).
Vendor datasheet PDFs and datasheet text extracts are NOT copied: datasheets/README.md lists links instead.
Usage:  python make_release.py   (from 05_Documentation/scripts)
"""
import os
import re
import shutil

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
REL = os.path.join(ROOT, "07_GitHub_Release")
K = os.path.join(ROOT, "01_KiCad_Project")
D = os.path.join(ROOT, "05_Documentation")
E = os.path.join(ROOT, "06_Exports")


def cp(src, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copy2(src, dst)


def cptree(src, dst, skip=()):
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in skip]
        for f in files:
            if f in skip or f.endswith((".kicad_prl", ".lck")) or f == "fp-info-cache":
                continue
            s = os.path.join(base, f)
            cp(s, os.path.join(dst, os.path.relpath(s, src)))


# start clean: only ever deletes the release folder's own generated sub-folders
for sub in ("hardware", "firmware", "documentation", "datasheets", "images"):
    shutil.rmtree(os.path.join(REL, sub), ignore_errors=True)
os.makedirs(REL, exist_ok=True)

# hardware: the routed KiCad project, its project libraries, manufacturing outputs, STEP
H = os.path.join(REL, "hardware")
for f in ("CubeSat_OBC.kicad_pro", "CubeSat_OBC.kicad_sch", "CubeSat_OBC.kicad_pcb", "sym-lib-table", "fp-lib-table"):
    cp(os.path.join(K, f), os.path.join(H, f))
cptree(os.path.join(K, "Schematic"), os.path.join(H, "Schematic"))
cptree(os.path.join(K, "Libraries"), os.path.join(H, "Libraries"))
cptree(os.path.join(K, "Manufacturing"), os.path.join(H, "Manufacturing"))
cp(os.path.join(E, "CubeSat_OBC.step"), os.path.join(H, "CubeSat_OBC.step"))
cp(os.path.join(E, "CubeSat_OBC.net"), os.path.join(H, "CubeSat_OBC.net"))

# firmware
cptree(os.path.join(ROOT, "04_Firmware"), os.path.join(REL, "firmware"), skip=("build", "Debug", "Release", ".settings"))

# documentation
DOC = os.path.join(REL, "documentation")
for f in ("Engineering_Calculations.md", "MCU_Pin_Allocation.md"):
    cp(os.path.join(ROOT, "03_Engineering_Calculations", f), os.path.join(DOC, f))
for f in ("Component_Selection.md", "Interfaces_and_Communication.md", "PCB_Stackup_and_Rules.md",
          "Mechanical_Assumptions.md",
          "Test_Plan.md", "Design_Limitations.md", "Datasheet_References.md", "Documentation_Index.md"):
    cp(os.path.join(D, f), os.path.join(DOC, f))
cptree(os.path.join(D, "ERC_DRC"), os.path.join(DOC, "ERC_DRC"))
cp(os.path.join(D, "Freerouting", "freerouting.log"), os.path.join(DOC, "Freerouting", "freerouting.log"))
cptree(os.path.join(D, "scripts"), os.path.join(DOC, "scripts"), skip=("datasheet_extract", "__pycache__"))
for f in os.listdir(E):
    if f.endswith(".pdf"):
        cp(os.path.join(E, f), os.path.join(DOC, f))

# images
IMG = os.path.join(REL, "images")
cptree(os.path.join(E, "Renders"), IMG)
cptree(os.path.join(E, "Images"), IMG)
cp(os.path.join(D, "System_Architecture.svg"), os.path.join(IMG, "System_Architecture.svg"))

# BOM and README
cp(os.path.join(E, "CubeSat_OBC_BOM.csv"), os.path.join(REL, "BOM.csv"))
cp(os.path.join(D, "GitHub_README.md"), os.path.join(REL, "README.md"))
cp(os.path.join(ROOT, "00_Project", "Final_Engineering_Report.md"), os.path.join(DOC, "Final_Engineering_Report.md"))
cp(os.path.join(ROOT, "00_Project", "Design_Decisions.md"), os.path.join(DOC, "Design_Decisions.md"))

# datasheets: links only, taken from the schematic generator's datasheet table
src = open(os.path.join(D, "scripts", "gen_obc.py"), encoding="utf-8").read()
ds = re.findall(r'^\s+"([A-Za-z0-9_]+)": "(https?://[^"]+)",', src.split("DS = {", 1)[1].split("\n}", 1)[0], re.M)
os.makedirs(os.path.join(REL, "datasheets"), exist_ok=True)
with open(os.path.join(REL, "datasheets", "README.md"), "w", encoding="utf-8") as fh:
    fh.write("# Datasheets\n\nThe manufacturer PDFs are copyrighted and are not included in this repository.\n"
             "Download them from the manufacturers' pages below. Which datasheet revision and which tables were used\n"
             "is listed in [../documentation/Datasheet_References.md](../documentation/Datasheet_References.md).\n\n"
             "| Key | Link |\n|---|---|\n")
    for k, u in ds:
        fh.write("| %s | <%s> |\n" % (k, u))

# licences and notices (decision 2026-12-11: hardware CERN-OHL-P-2.0, firmware MIT, documentation CC BY 4.0)
LIC = os.path.join(D, "licenses")
cp(os.path.join(LIC, "LICENSE_root.md"), os.path.join(REL, "LICENSE.md"))
cp(os.path.join(LIC, "CERN-OHL-P-2.0.txt"), os.path.join(H, "LICENSE"))
cp(os.path.join(LIC, "NOTICE_hardware.txt"), os.path.join(H, "NOTICE"))
cp(os.path.join(LIC, "MIT.txt"), os.path.join(REL, "firmware", "LICENSE"))
cp(os.path.join(LIC, "CC-BY-4.0.txt"), os.path.join(DOC, "LICENSE"))
cp(os.path.join(LIC, "CC-BY-4.0.txt"), os.path.join(IMG, "LICENSE"))

with open(os.path.join(REL, ".gitignore"), "w", encoding="utf-8") as fh:
    fh.write("*-backups/\n*.kicad_prl\nfp-info-cache\n*.lck\n_autosave-*\n__pycache__/\nfirmware/tests/build/\nfirmware/Debug/\nfirmware/Release/\nfirmware/.settings/\n")

# remove local machine paths from text files (privacy / portability); the design files themselves hold no absolute paths
PAT = re.compile(r"[A-Za-z]:(\\\\|\\|/)Electronics_Engineering(\\\\|\\|/)")
for base, _, fs in os.walk(REL):
    for f in fs:
        if f.endswith((".md", ".log", ".net", ".py", ".sh", ".txt", ".csv")):
            fp = os.path.join(base, f)
            t = open(fp, encoding="utf-8", errors="surrogateescape").read()
            t2 = PAT.sub("<workspace>/", t)
            if t2 != t:
                open(fp, "w", encoding="utf-8", errors="surrogateescape").write(t2)

n = sum(len(fs) for _, _, fs in os.walk(REL))
print("release files:", n)
for base, _, fs in os.walk(REL):
    for f in fs:
        if f.lower().endswith(".pdf") and "datasheets" in base:
            raise SystemExit("vendor PDF found in release: " + os.path.join(base, f))
