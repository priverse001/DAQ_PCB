# ERC and DRC Report Notes

Reports (generated 2026-12-04 ~22:01 IST, KiCad 9):

- `Reports/ERC.rpt` - schematic electrical rules check
- `Reports/DRC.rpt` - PCB design rules check (`DAQ_PCB.kicad_pcb`)

## Summary

| Check | Errors | Warnings | Unconnected pads | Footprint errors |
|---|---|---|---|---|
| ERC | **0** | 159 | n/a | n/a |
| DRC | **0** | 49 | 0 | 0 |

There are no errors and no unconnected pads. All findings are warnings. In `DAQ_PCB.kicad_pro` these rule types are set to "warning" severity. Nothing below blocks fabrication, but items marked **Action** are worth fixing or confirming before release.

## ERC (159 warnings)

| Type | Count | Explanation | Verdict |
|---|---|---|---|
| `lib_symbol_mismatch` | 78 | The symbol placed in the schematic differs from the copy in its library (mostly generic `R` x32, `C` x32, `Conn_01x08` x8, plus `TCAN1044VDDFR`, `ESD2CANFD24DBZRQ1`, `AD7380BCPZ-R2`, `USB4105-GF-A`). Usually caused by edited fields/pin properties after placing, or a newer library version. | Cosmetic. Does not change the netlist. **Action:** run *Update Symbols from Library* (or *Change Symbols*) if you want the report clean. |
| `pin_to_pin` | 71 | A pin whose electrical type is set to "Unspecified" is wired to another pin (Passive, Power input, Output, Bidirectional, Tri-state, Unspecified). Seen on the Thermal sheet (NTC divider caps), the `U20` ADG726 mux, `U15` UCC12050 (`NCP`/`NCS`/`GNDS`), `U2` `REFCAP`, `R2`/`R3`, `U1`, `U7`-`U10`, `J1`/`J2`, `U3` and others. | Warning only: KiCad cannot check the connection because the pin type is Unspecified. Not a wiring error. **Action (optional):** set proper pin types in the symbol editor. |
| `multiple_net_names` | 5 | Two net names land on the same wire/pin, so KiCad picks one: `MAIN_IN-` + `GND1`, `MAIN_IN+` + `BUS+`, `MAIN_OUT+` + `BUS-`, `+5V` + `VBUS`, `GND` + `SHELL_GND`. | **Explain / waive** - see below. |
| `missing_unit` | 4 | `U7`, `U8`, `U9`, `U10` (OPA2328DGKR, dual op-amp) have "Unit B" unplaced. | **Waive** - see below. |
| `lib_symbol_issues` | 1 | `U20` (ADG726BSUZ) references symbol library `2026-12-01_17-28-05`, which is not in the current library configuration. | **Action:** the symbol is stored inside the schematic so the design is unaffected, but add/restore that library (or re-link the symbol) so it resolves. |

### Waiver explanations (ERC)

1. **Net aliases (`multiple_net_names`).** In the schematic sources, `GND1`, `BUS+` and `BUS-` are used on the Current_Voltage_Sensing sheet, while the top-level sheet uses `MAIN_IN-`, `MAIN_IN+`, `MAIN_OUT+`. Each pair is one physical node carrying two names (likely a sheet-to-sheet naming difference). KiCad resolves each to the first name (`MAIN_IN-`, `MAIN_IN+`, `MAIN_OUT+`, `+5V`, `GND`), and the PCB shows no unconnected pads, so the result is consistent. Two of these are worth a deliberate sign-off by the designer because they join nets people often keep separate:
   - `+5V` = `VBUS` (USB bus power feeds the +5V rail).
   - `GND` = `SHELL_GND` (connector shell tied to ground).
   I could not confirm the design intent from the reports alone - **designer to confirm** these two are intended.
2. **Unplaced second op-amp unit (`missing_unit`).** `OPA2328DGKR` is a dual package. Only unit A is used on `U7`-`U10`, so unit B is intentionally not placed. This is a known and common waiver. Best practice (not done) is to place unit B and tie its inputs to a safe level so the unused amplifier does not float.

## DRC (49 warnings, 0 errors, 0 unconnected pads)

| Type | Count | Explanation | Verdict |
|---|---|---|---|
| `silk_over_copper` | 19 | Silkscreen overlaps exposed copper and would be clipped by solder mask (includes `J1`, `J2`). | Cosmetic. The fab clips silk off pads; no electrical effect. |
| `silk_overlap` | 16 | Silkscreen text/outlines overlap (references `C35`, `C36`, `R13`, `R26`, `R27`, `R28`, `R61`, `R62`, `U11`, `U12`, `U18`, `U19`, `U22`, etc.). | Cosmetic. **Action (optional):** nudge reference designators. |
| `silk_edge_clearance` | 8 | Silkscreen of connectors `J3`, `J5`, `J7` is clipped by the board edge (`Edge.Cuts`). | Cosmetic. Expected for edge-mounted connectors; confirm the connector overhang is intended. |
| `track_dangling` | 4 | Tiny copper stubs with one unconnected end: `+3.3V` on F.Cu (0.354 mm, at 69.75, 58.5), `Net-(C33-Pad2)` on B.Cu (0.142 mm), `Net-(U21-VDDCR)` on F.Cu (0.177 mm), `ETH_TXD0` on B.Cu (0.025 mm). | **Action (recommended):** delete these stubs. The DRC reports 0 unconnected pads, so no net is left open, but dangling stubs are leftover routing and the 0.025 mm one is below any fab minimum. |
| `lib_footprint_mismatch` | 2 | Footprints `J1` and `J2` (`CONN5_T4141012051`) were locally modified vs. library `T4141012051-000_1`. | **Waive (if the edits were intended)** - the footprints were modified locally on the board; confirm the edits are deliberate. Re-save the edited footprint to the library to clear it. |

## Items to action before release

1. Remove the 4 dangling track stubs.
2. Add or re-link the symbol library `2026-12-01_17-28-05` for `U20`.
3. Designer to confirm `+5V`=`VBUS` and `GND`=`SHELL_GND` are intended.
4. Optional clean-up: update symbols from library, set real pin types, move overlapping silk text, save modified `J1`/`J2` footprint to the library.

*These notes are based only on the two report files and the project/schematic files in this folder. The design itself was not re-run through ERC/DRC.*
