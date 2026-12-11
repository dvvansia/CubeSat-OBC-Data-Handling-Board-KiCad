"""Build the project library of the CubeSat OBC (Project 06).

Writes (paths relative to 01_KiCad_Project):
  Libraries/Symbols/CubeSat_OBC.kicad_sym
      CY15B104Q-LHXI  Infineon 4-Mbit SPI F-RAM, 8-pin TDFN (pinout: datasheet 001-94240 Rev *E, Figure 2 / Table 1)
      BAT54_SOT23     Diodes Inc. BAT54 single Schottky, SOT-23: pin 1 anode, pin 2 NC, pin 3 cathode (DS11005)
  Libraries/Footprints/CubeSat_OBC.pretty/
      Infineon_TDFN-8_5x6mm_P1.27mm.kicad_mod   package outline 001-85579 *A (5.00 x 6.00 x 0.75 mm, 8 terminals
                                                0.40 x 0.60 mm, pitch 1.27 mm). The exposed pad is NOT connected to the
                                                die and must be left floating (datasheet Table 1), so no EP land is placed.
      KEMET_FT_Radial_D11.5mm_P5.08mm.kicad_mod KEMET/YAGEO FT0H104ZF supercapacitor (D 11.5 mm, H 8.5 mm, pitch
                                                5.08 mm, flat pin leads 0.4 x 1.2 mm -> 1.4 mm drilled holes)
Usage: python gen_lib.py <project_root>
"""
import os
import sys
import uuid

NS = uuid.UUID("0b5c6f4e-6a1d-4c33-9a2e-6f1d2c7b0a61")


def u(*p):
    return str(uuid.uuid5(NS, "/".join(map(str, p))))


def font(sz=1.27):
    return "(effects (font (size %s %s)))" % (sz, sz)


def prop(name, val, x, y, hide=False, just=None):
    e = "(effects (font (size 1.27 1.27))%s%s)" % (" (justify %s)" % just if just else "", " (hide yes)" if hide else "")
    return '\t\t(property "%s" "%s" (at %s %s 0) %s)\n' % (name, val, x, y, e)


def pin(etype, x, y, ang, name, num, length=2.54):
    return ('\t\t\t(pin %s line (at %s %s %s) (length %s) (name "%s" %s) (number "%s" %s))\n'
            % (etype, x, y, ang, length, name, font(), num, font()))


def symbol(name, ref, value, fp, ds, desc, kw, filt, body, pins):
    s = '\t(symbol "%s" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n' % name
    s += prop("Reference", ref, body[0], body[1] + 1.27, just="left")
    s += prop("Value", value, body[0], body[3] - 1.27, just="left top")
    s += prop("Footprint", fp, 0, 0, hide=True)
    s += prop("Datasheet", ds, 0, 0, hide=True)
    s += prop("Description", desc, 0, 0, hide=True)
    s += prop("ki_keywords", kw, 0, 0, hide=True)
    s += prop("ki_fp_filters", filt, 0, 0, hide=True)
    s += '\t\t(symbol "%s_0_1"\n' % name
    if body[2] != body[0]:
        s += ("\t\t\t(rectangle (start %s %s) (end %s %s) (stroke (width 0.254) (type default)) (fill (type background)))\n"
              % body)
    s += "\t\t)\n"
    s += '\t\t(symbol "%s_1_1"\n' % name
    s += "".join(pins)
    s += "\t\t)\n\t\t(embedded_fonts no)\n\t)\n"
    return s


def build_symbols():
    out = "(kicad_symbol_lib\n\t(version 20241209)\n\t(generator \"cubesat_obc_gen_lib\")\n\t(generator_version \"9.0\")\n"
    # CY15B104Q: body -7.62..7.62 x, 7.62..-7.62 y
    pins = [
        pin("input", -10.16, 5.08, 0, "~{CS}", "1"),
        pin("input", -10.16, 2.54, 0, "SCK", "6"),
        pin("input", -10.16, 0, 0, "SI", "5"),
        pin("tri_state", 10.16, 0, 180, "SO", "2"),
        pin("input", -10.16, -2.54, 0, "~{WP}", "3"),
        pin("input", -10.16, -5.08, 0, "~{HOLD}", "7"),
        pin("power_in", 0, 10.16, 270, "VDD", "8"),
        pin("power_in", 0, -10.16, 90, "VSS", "4"),
    ]
    out += symbol("CY15B104Q-LHXI", "U", "CY15B104Q-LHXI", "CubeSat_OBC:Infineon_TDFN-8_5x6mm_P1.27mm",
                  "https://www.infineon.com/part/CY15B104Q-LHXI",
                  "4-Mbit (512K x 8) SPI F-RAM, 2.0-3.6 V, 40 MHz, SPI mode 0/3, 8-pin TDFN 5x6 mm (EP not connected)",
                  "FRAM F-RAM nonvolatile SPI memory Infineon Cypress", "*TDFN*5x6mm*P1.27mm*",
                  (-7.62, 7.62, 7.62, -7.62), pins)
    # BAT54 single, SOT-23: triangle drawn in the generic diode style
    s = symbol("BAT54_SOT23", "D", "BAT54", "Package_TO_SOT_SMD:SOT-23",
               "https://www.diodes.com/assets/Datasheets/ds11005.pdf",
               "30 V 200 mA Schottky diode, single, SOT-23 (pin 1 anode, pin 2 NC, pin 3 cathode)",
               "diode Schottky", "SOT?23*", (0, 0, 0, 0),
               [pin("passive", 3.81, 0, 180, "A", "1"), pin("no_connect", 0, -2.54, 90, "NC", "2", length=0),
                pin("passive", -3.81, 0, 0, "K", "3")])
    s = s.replace('\t\t(symbol "BAT54_SOT23_0_1"\n\t\t)\n',
                  '\t\t(symbol "BAT54_SOT23_0_1"\n'
                  '\t\t\t(polyline (pts (xy 1.27 1.27) (xy 1.27 -1.27) (xy -1.27 0) (xy 1.27 1.27)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
                  '\t\t\t(polyline (pts (xy -1.905 0.635) (xy -1.905 1.27) (xy -1.27 1.27) (xy -1.27 -1.27) (xy -0.635 -1.27) (xy -0.635 -0.635)) (stroke (width 0.254) (type default)) (fill (type none)))\n'
                  '\t\t\t(polyline (pts (xy 1.27 0) (xy -1.27 0)) (stroke (width 0) (type default)) (fill (type none)))\n'
                  '\t\t)\n')
    s = s.replace('(at 0 1.27 0)', '(at 0 2.54 0)').replace('(at 0 -1.27 0)', '(at 0 -3.81 0)')
    out += s
    return out + ")\n"


def fp_header(name, descr, tags, attr="smd"):
    return ('(footprint "%s"\n\t(version 20241229)\n\t(generator "cubesat_obc_gen_lib")\n\t(generator_version "9.0")\n'
            '\t(layer "F.Cu")\n\t(descr "%s")\n\t(tags "%s")\n'
            '\t(property "Reference" "REF**" (at 0 -4.6 0) (layer "F.SilkS") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(property "Value" "%s" (at 0 4.6 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n'
            '\t(attr %s)\n') % (name, descr, tags, u(name, "ref"), name, u(name, "val"), attr)


def line(x1, y1, x2, y2, layer, w, tag):
    return '\t(fp_line (start %.3f %.3f) (end %.3f %.3f) (stroke (width %s) (type solid)) (layer "%s") (uuid "%s"))\n' % (
        x1, y1, x2, y2, w, layer, u(tag, x1, y1, x2, y2, layer))


def rect(x1, y1, x2, y2, layer, w, tag):
    return "".join(line(*seg, layer, w, tag) for seg in
                   [(x1, y1, x2, y1), (x2, y1, x2, y2), (x2, y2, x1, y2), (x1, y2, x1, y1)])


def tdfn():
    name = "Infineon_TDFN-8_5x6mm_P1.27mm"
    s = fp_header(name, "Infineon/Cypress 8-pin TDFN 5.00 x 6.00 x 0.75 mm, pitch 1.27 mm, package outline 001-85579 *A "
                  "(CY15B104Q-LHXI). Exposed pad not connected to the die: left floating, no land.",
                  "TDFN DFN 8 F-RAM CY15B104Q")
    # pins 1-4 along the bottom edge (y = +), left to right; pins 5-8 along the top edge, right to left (top view)
    xs = [-1.905, -0.635, 0.635, 1.905]
    pads = []
    for i, x in enumerate(xs):
        pads.append((str(i + 1), x, 2.825))
        pads.append((str(8 - i), x, -2.825))
    for num, x, y in sorted(pads, key=lambda p: int(p[0])):
        s += ('\t(pad "%s" smd roundrect (at %.3f %.3f) (size 0.55 0.95) (layers "F.Cu" "F.Mask" "F.Paste") '
              '(roundrect_rratio 0.25) (uuid "%s"))\n') % (num, x, y, u(name, "pad", num))
    s += rect(-2.5, -3.0, 2.5, 3.0, "F.Fab", 0.1, name + "fab")
    s += line(-2.5, 2.2, -1.9, 3.0, "F.Fab", 0.1, name + "chamfer")
    # silk: left and right body edges only (clear of pads) + pin-1 dot marker
    s += line(-2.6, -2.2, -2.6, 2.2, "F.SilkS", 0.12, name + "sl")
    s += line(2.6, -2.2, 2.6, 2.2, "F.SilkS", 0.12, name + "sr")
    s += ('\t(fp_circle (center -2.6 3.55) (end -2.45 3.55) (stroke (width 0.3) (type solid)) (fill solid) '
          '(layer "F.SilkS") (uuid "%s"))\n') % u(name, "dot")
    s += rect(-2.85, -3.55, 2.85, 3.55, "F.CrtYd", 0.05, name + "crt")
    s += '\t(fp_text user "${REFERENCE}" (at 0 0 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n' % u(name, "fabref")
    s += ('\t(model "${KICAD9_3DMODEL_DIR}/Package_DFN_QFN.3dshapes/DFN-8-1EP_6x5mm_P1.27mm_EP4x4mm.step"\n'
          '\t\t(offset (xyz 0 0 0)) (scale (xyz 1 1 1)) (rotate (xyz 0 0 90)))\n')
    return name, s + "\t(embedded_fonts no)\n)\n"


def supercap():
    name = "KEMET_FT_Radial_D11.5mm_P5.08mm"
    s = fp_header(name, "KEMET/YAGEO FT series supercapacitor, radial pin leads, D 11.5 mm, H 8.5 mm max, lead pitch 5.08 mm, "
                  "flat leads 0.4 x 1.2 mm (FT0H104ZF spec sheet)", "supercapacitor EDLC radial KEMET FT", attr="through_hole")
    for num, x in (("1", 0.0), ("2", 5.08)):
        shape = "rect" if num == "1" else "circle"
        s += ('\t(pad "%s" thru_hole %s (at %.2f 0) (size 2.2 2.2) (drill 1.4) (layers "*.Cu" "*.Mask") (uuid "%s"))\n'
              % (num, shape, x, u(name, "pad", num)))
    cx = 2.54
    s += ('\t(fp_circle (center %.2f 0) (end %.2f 0) (stroke (width 0.1) (type solid)) (fill none) (layer "F.Fab") (uuid "%s"))\n'
          % (cx, cx + 5.75, u(name, "fab")))
    s += ('\t(fp_circle (center %.2f 0) (end %.2f 0) (stroke (width 0.12) (type solid)) (fill none) (layer "F.SilkS") (uuid "%s"))\n'
          % (cx, cx + 5.87, u(name, "silk")))
    s += ('\t(fp_circle (center %.2f 0) (end %.2f 0) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd") (uuid "%s"))\n'
          % (cx, cx + 6.25, u(name, "crt")))
    s += line(-2.2, -2.6, -0.8, -2.6, "F.SilkS", 0.12, name + "plus1")
    s += line(-1.5, -3.3, -1.5, -1.9, "F.SilkS", 0.12, name + "plus2")
    s += '\t(fp_text user "${REFERENCE}" (at %.2f 0 0) (layer "F.Fab") (uuid "%s") (effects (font (size 1 1) (thickness 0.15))))\n' % (cx, u(name, "fabref"))
    s += ('\t(model "${KICAD9_3DMODEL_DIR}/Capacitor_THT.3dshapes/CP_Radial_D12.5mm_P5.00mm.step"\n'
          '\t\t(offset (xyz 0 0 0)) (scale (xyz 0.92 0.92 0.68)) (rotate (xyz 0 0 0)))\n')
    return name, s + "\t(embedded_fonts no)\n)\n"


def main(root):
    lib = os.path.join(root, "01_KiCad_Project", "Libraries")
    os.makedirs(os.path.join(lib, "Symbols"), exist_ok=True)
    pretty = os.path.join(lib, "Footprints", "CubeSat_OBC.pretty")
    os.makedirs(pretty, exist_ok=True)
    with open(os.path.join(lib, "Symbols", "CubeSat_OBC.kicad_sym"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(build_symbols())
    for name, txt in (tdfn(), supercap()):
        with open(os.path.join(pretty, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(txt)
    print("library written")


if __name__ == "__main__":
    main(sys.argv[1])
