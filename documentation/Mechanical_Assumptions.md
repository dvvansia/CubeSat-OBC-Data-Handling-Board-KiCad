# Mechanical assumptions (provisional)

Status 2026-12-11: **provisional.** The avionics stack's mechanical envelope has not been confirmed, so the outline and
mounting holes below are placeholders. No universal CubeSat internal mounting pattern is assumed.

## 1. What the previous projects define

The earlier boards were inspected for dimensions, mounting holes, connectors and clearances:

| Project | PCB layout? | Mechanical data found |
|---|---|---|
| 01 Buck converter (LTspice) | no | none |
| 02 CubeSat PDU (LTspice) | no | none |
| 03 CubeSat PDU (KiCad) | schematic only | no outline or holes; J3 PAYLOAD_5V JST XH 2-pin, J4 OBC_3V3 |
| 04 Magnetometer interface (KiCad) | schematic only | no outline or holes; J2 OBC_IF JST GH 6-pin |
| 05 Multi-sensor board (KiCad) | schematic only | no outline or holes; J2 OBC_IF JST GH 15-pin; report asks for the BMI088 near the board centre and a mounting hole |

So there is **no existing board outline, hole pattern or stacking connector** to match. The only conventions the
earlier projects set are the **cable connectors** (JST XH for 5 V power, JST GH for sensor data), and the OBC uses the
same families and the same pin orders. All links between the boards are cables except the expansion header J901.

## 2. Current OBC outline and holes

| Item | Value | Basis |
|---|---|---|
| Outline | 90.17 × 95.89 mm rectangle, square corners | PC/104 card size, a common size for 1U CubeSat stack cards. Chosen as a starting size only; **not** confirmed against any structure |
| Mounting holes H901–H904 | 3.2 mm NPTH (M3 clearance), unplated, not connected to GND | KiCad `MountingHole_3.2mm_M3` |
| Hole centres (from the top-left board corner) | (4.05, 4.05), (86.22, 4.05), (4.05, 91.94), (86.22, 91.94) mm | **provisional**: symmetric 4 mm corner inset, not a PC/104 or vendor pattern |
| Outer-layer copper / parts near holes | nearest part body 3.5 mm (J604 at H904), nearest copper ≥ 5.3 mm from a hole centre | keeps an M3 screw head or a 7 mm washer clear of copper on L1/L4 |
| Inner planes near holes | GND / +3V3 planes stop 0.2 mm from the hole edge | not in contact with a standoff (unplated hole); increase to a ≥ 1 mm keep-out if a metal standoff passes through |

## 3. Connector positions and access

| Ref | Function | Position (centre, mm from top-left) | Side / access |
|---|---|---|---|
| J101 | 5 V input (JST XH 2-pin, vertical) | (10.8, 10.5) | top-left corner, cable from PDU |
| J603 | USB-C (horizontal) | (70.1, 4.3) | top edge, opening faces out of the board edge |
| J601 / J602 | CAN (JST GH 3-pin) | (4.6, 30.1) / (4.6, 40.1) | left edge |
| JP601 | CAN termination shunt | (4.8, 22.1) | left edge |
| J701 | SWD 2×5 1.27 mm | (82.6, 30.6) | right side, needs ~10 mm cable clearance above |
| J802 / J801 | multi-sensor / magnetometer (JST GH 15 / 6-pin) | (86.1, 50.1) / (86.1, 68.6) | right edge |
| J401 | microSD (Molex 104031-0811) | (17.1, 89.3) | bottom edge, card inserted from the edge |
| J901 | expansion 2×10 2.54 mm | (64.5, 88.8) | bottom edge area, board-to-board or ribbon |
| J604 | UART 1×6 2.54 mm | (80.9, 92.1) | bottom-right corner |
| J702, JP701 | debug UART, BOOT0 | (37.5, 64.1), (38.8, 30.1) | inside the board: reachable only with the stack open |

## 4. Heights

- Tallest part with a known datasheet height: **C504 KEMET FT supercap, 8.5 mm max** (KEMET/YAGEO spec). If the
  Abracon ADCH-S05R5SA105R 1 F part is approved it is 6.0 mm high (Abracon datasheet).
- Pin headers (J604, J702, J901, JP601, JP701), the JST connectors with mated plugs and the USB-C plug must be added
  from their drawings once the stack pitch is known. Mated cables on vertical GH connectors need extra height.
- All parts are on the top side (L1). The bottom side (L4) has only copper and silkscreen, so bottom clearance is
  limited only by solder joints of through-hole parts.

## 5. Assumptions to confirm

1. Which structure and stack the boards go into (vendor, card size, hole pattern, stack pitch, board-to-board connector).
2. Whether the stack uses card-edge or through-board stacking connectors; J901 is a plain 2.54 mm header placeholder.
3. Required keep-outs for rails, standoffs and the structure's frame.
4. Which connectors must stay accessible with the stack assembled (USB, SWD, microSD).
5. Whether mounting holes should be grounded (plated, to chassis) or isolated as now.

Once these are known, the outline, holes and edge connectors will be moved and the board re-checked (DRC, courtyards,
3D model). Until then the board is **not** to be ordered.
