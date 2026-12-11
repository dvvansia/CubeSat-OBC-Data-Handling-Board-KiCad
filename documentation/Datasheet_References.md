# Datasheet references

All PDFs are in `02_Datasheets/` for local engineering use. They are vendor documents and are **not** redistributed in the GitHub release folder: `07_GitHub_Release/datasheets/README.md` lists the official links instead.

| Ref(s) | Part | File | Revision seen | What was checked |
|---|---|---|---|---|
| U201 | ST STM32L476RGT6 | ST_STM32L476xx_DS10198.pdf | DS10198 Rev 11 | LQFP-64 pinout (Fig. 16, Table 16), AF tables 17–18, SPI max 24 MHz, RθJA 45 °C/W, run currents (Table 51), LSE gm limits |
| U201 | ST AN4555 | ST_AN4555_STM32L4_HW_Getting_Started.pdf | Rev 9 | Decoupling, VBAT, NRST 100 nF, BOOT0, VDDA filtering |
| Y301, Y302 | ST AN2867 | ST_AN2867_Oscillator_Design.pdf | Rev 25 | Crystal gm-critical calculation, load capacitors |
| Y301 | Abracon ABM8 16 MHz | Abracon_ABM8.pdf | — | CL, ESR, C0 for the HSE gm check |
| Y302, Y501 | Abracon ABS07 32.768 kHz | Abracon_ABS07.pdf | — | CL, ESR, C0 for the LSE / RTC |
| U401 | Infineon CY15B104Q-LHXI | Infineon_CY15B104Q_EN.pdf (JA copy also saved) | 001-94240 Rev *E | TDFN-8 pinout and EP, opcodes (Table 1), device ID (Table 6), 40 MHz SPI, 2.0–3.6 V |
| U501 | Microchip MCP7940N | Microchip_MCP7940N.pdf | DS20005010G | Pinout, register map (Table 5-1), VBAT switchover, I2C 0x6F, oscillator start rule |
| C504 | KEMET FT supercap 0.1 F | KEMET_FT_Supercap.pdf | — | Capacitance, rated voltage, leakage 0.15 mA after 30 min (hold-time lower bound) |
| D501 | Diodes BAT54 | Diodes_BAT54.pdf | DS11005 Rev 35 | VF / IR for the supercap charge path |
| U601 | TI TCAN332 | TI_TCAN332.pdf | see PDF | Pinout (SOIC-8), 3.3 V supply, loop delay, bus fault protection |
| D601 | TI ESD2CAN24-Q1 | TI_ESD2CAN24-Q1.pdf | see PDF | CAN bus ESD, ±24 V working voltage, SOT-23 pinout |
| J603 | GCT USB4105-GF-A | GCT_USB4105_Drawing.pdf | Revision P | USB-C 2.0 receptacle pads, CC pins |
| U603 | ST USBLC6-2SC6 | ST_USBLC6-2.pdf | Rev 7 | USB ESD array, pinout, VBUS pin |
| U402, U801–U803 | TI TPD4E05U06 | TI_TPD4E05U06.pdf | see PDF | 4-channel ESD, USON-10 pinout, capacitance for SPI/I2C |
| D401 | TI TPD1E05U06 | TI_TPD1E05U06.pdf | see PDF | Single-line ESD for CARD_DETECT |
| U101 | TI TPS62162 | TI_TPS6216x.pdf | see PDF | Fixed 3.3 V buck, WSON-8 pinout, 1 A, inductor and capacitor ranges, PG |
| L101 | Bourns SRN4018-2R2M | Bourns_SRN4018.pdf | — | 2.2 µH, Isat, DCR |
| F101 | Bourns MF-MSMF050-2 | Bourns_MF-MSMF.pdf | — | Ihold / Itrip, R1max, temperature derating |
| D101 | Vishay SMAJ5.0A | Vishay_SMAJ5.0A.pdf | Doc. 88390 | 5.0 V stand-off TVS on the input |
| Q101 | Diodes DMP3099L | Diodes_DMP3099L.pdf | DS36081 Rev 5 | P-MOSFET reverse-polarity protection, VGS(th), RDS(on) |
| — | Diodes DMG2301L | Diodes_DMG2301L.pdf | DS37540 Rev 4 | Downloaded as a Q101 alternative; not used |
| SW301 | C&K PTS810 | CK_PTS810.pdf | — | Reset switch footprint |
| D102, D201, D202 | Kingbright APT2012SGC | Kingbright_APT2012SGC.pdf | Rev N | LED VF and current |
| J401 | Molex 104031-0811 | Molex_104031-0811_ProductSpec_Page.pdf | product page | microSD pinout and detect switch (the full drawing could not be downloaded: request blocked) |
| J101 | JST B2B-XH-A | JST_XH_Connector.pdf | — | 2-pin power input, mates the PDU payload 5 V connector |
| J601, J602, J801, J802 | JST GH (BM03B / BM06B / BM15B-GHS-TBT) | JST_GH_Connector.pdf | — | CAN daisy-chain and sensor board connectors (pin order matches Projects 04 and 05) |
| J701 | Samtec FTSH (1.27 mm 2×5) | Samtec_FTSH_SMT.pdf | — | Cortex debug connector |
| — | Würth 693072010801 | Wurth_693072010801.pdf | **not a datasheet** | The download returned an "Access Denied" page saved as PDF. Part not used; file kept only as a record and can be deleted |
| (candidate C504) | Abracon ADCH-S05R5S 5.5 V coin supercaps | Abracon_ADCH-S05R5S_Supercap.pdf | Rev B, 11/18/2025 | Leakage max after 72 h at UR; evaluated for a 24 h RTC target (calculations §8.1); not fitted |
| FB201, FB101 | Murata BLM18PG221SN1D | not saved | — | Values taken from the Murata product page (link in the schematic Datasheet field) |

"—" means the PDF has no revision code on its first page. Where a value from a datasheet is used in a calculation, the section in `03_Engineering_Calculations/Engineering_Calculations.md` names the table it came from.
