# Preliminary bill of materials · v0.2.0

Dimensions are nominal packaging references in millimeters, in installed X × Y × Z order where applicable. Required means part of the modeled design. Optional needs separate selection or fitting. Unresolved means procurement depends on the donor revision, electrical rating or prototype result.

## Donors and internal electronics

| Component | Qty | Approximate size or interface | Installed location | Status |
|---|---:|---|---|---|
| PlayStation SCPH-55xx donor | 1 | 164 × 248 × 32 tray allowance, AV Multi, 2 controller and memory-card interfaces | Bottom legacy tray | Required, confirm board |
| PlayStation 2 Slim SCPH-700xx donor | 1 | 154 × 231 × 32 tray allowance, DC input, multi AV, RJ45 and 2 USB-A | Upper legacy tray | Required, keep stock heatsink, fan and PSU |
| PlayStation 3 Slim donor | 1 | 65 × 290 × 290, provisional C7, HDMI, RJ45 and USB | Right outer vertical sled | Required, verify inlet, drive, buttons and original cooling |
| PlayStation 4 Slim donor | 1 | 39 × 288 × 265, provisional C7, HDMI, RJ45 and USB | Right inner vertical sled | Required, verify inlet and original cooling |
| Launch-size PS5 donor | 1 | 104 × 260 × 390, provisional C7, rear native HDMI and RJ45, USB | Left vertical cradle | Required, confirm owner unit |
| PSP donor and TV-output lead | 1 each | 73 × 24 × 174 cassette, donor DC and component AV lead | Lower front cassette | Required board, output and external control unresolved |
| PS Vita PCH-2000 donor | 1 | 88 × 23 × 186 cassette, single Micro USB multi-use position | Upper front cassette | Required, capture and control unresolved |
| PlayStation TV VTE-1000 donor | 1 | 72 × 22 × 111 cassette, DC, HDMI, Ethernet and USB | Front inner cassette | Required |
| PS1/PS2 two-port wireless adapters | 2 | 50 × 20 × 1.6 PCB allowance, two separate native controller looms each | Front edge of legacy trays | Required, donor and adapter selection unresolved |
| Original memory card ports / cards | 4 | Two thin access apertures each on PS1 and PS2 | Legacy tray fronts | Ports required, cards optional |
| Commercial Schuko strip | 1 | Brennenstuhl 1153300120, 100 × 420 × 60, two switched banks | Left lower side-service tray | Required, measure actual case and fit |
| Original external inline adapters | 5 | PS2 34 × 76 × 31, PSP 32 × 68 × 29, Vita 34 × 65 × 28, PS TV 34 × 63 × 29, router 34 × 74 × 29 | Left lower adapter shelves | Required where donor needs them, dimensions provisional |
| Commercial auxiliary supply | 1 | A2133 form factor 27 × 112 × 68 rotated, 10 USB outputs, 5 V 12 A nameplate | Rear of left power bay | Required capacity, check regional SKU and individual loads |
| Component selector | 1 | 148 × 74 × 25, three inputs and one output, five paths per bank | Front video shelf | Required, exact selector and control unresolved |
| RGB-to-component transcoder | 1 | 103 × 50 × 24 envelope, SCART RGB, component and stereo analog audio, 5 V | Rear video shelf | Required if PS1 uses component bus |
| Shared scaler | 1 | 150 × 73 × 27 reserve, five RCA component/stereo, HDMI, Micro USB 5 V | Video shelf | Required, dimensions provisional |
| Shared HDMI selector | 1 | 151 × 53 × 23 reserve, 5 inputs and 1 output, 5 V provisional | Video shelf | Required, select capable switch |
| USB peripheral selector | 1 | StarTech HBS304A24A, 94 × 94 × 26. Four upstream USB-B, 4 downstream USB-A, optional 5 V | Front lower deck | Required |
| Router | 1 | MikroTik hAP ax², rotated 101 × 120 × 37, 5 gigabit ports and donor DC | Rear lower deck | Required |
| LAN expansion | 1 | TP-Link LS1005G, 90 × 72 × 23, 5 gigabit ports and 5 V | Lower deck | Required when all five wired consoles are present |
| ESP32 board | 1 | 57 × 28 × 14 provisional envelope | Lower control deck | Required |
| Select and isolation interfaces | 2 assemblies | 62 × 34 × 17 8-channel isolation carrier, 30 × 24 × 10 selector interface reserve | Lower control deck | Required. Donor daughterboard interface is unresolved |
| Display, IR receiver and main button | 1 each | Display under 117 × 64 bezel, IR lens and select button carrier | Front fascia | Required |
| Fan controller and thermistors | 1 controller + 3 probes | 54 × 29 × 15 board reserve, detachable 5 V PWM fan leads | Lower control deck. Left cold, right cold and technical bay | Required. Compatibility open |
| Auxiliary fans | 2 | Noctua NF-A12x25 5 V PWM geometry, 120 × 120 × 25, 105 hole pitch | Right fan cassettes | Required representative |
| Spare USB storage | 1 | 22 × 59 × 14. PS2 dedicated USB | Lower deck | Optional |
| Vita capture host and lead | 1 | 82 × 47 × 22 allowance, USB host, mini HDMI and 5 V | Lower deck | Optional / unresolved. Ampacity, PS Vita repatch and capture implementation |
| PS5 front USB-C path | 1 | Dedicated PS5 upstream and front connection point | Recessed front I/O | Optional, revision and USB compliance to verify |

## Structure, mounting and protection

| Component | Qty | Approximate size or interface | Installed location | Status |
|---|---:|---|---|---|
| Aluminum 2020 extrusion | 12 | 4 × 508 vertical, 4 × 384 cross-rails, 4 × 424 side-rails from nominal geometry | Main chassis | Required. order cut length after corner joint choice |
| Sheet panels and hatches | 6 primary + removable inserts and covers | Nominal 2 mm aluminum. Cut to installed shell and aperture dimensions | Exterior | Required. Release after panel flange and edge details |
| Radio-transparent inserts | 6 main zones plus front legacy inserts | Nominal 2 mm ABS or PC | PS5, other Sony units, router and legacy radios | Required where radios are installed |
| Legacy and modern console carriers | 5 trays/cradles | 2 drilled aluminum trays, 2 vertical sleds, 1 PS5 padded cradle | Upper console chamber | Required |
| Portable board cassettes | 3 | PSP, Vita, PlayStation TV board envelopes | Behind removable front RF panel | Required |
| Auxiliary decks and shelves | 2 decks + 5 adapter shelves + PDU cradle | 173 mm deck width, 105 × 421 mm PDU carrier nominal | Lower technical bay | Required |
| Corner angle kits | 8 sets | 2020 profile-line matched, M5 × 8 example | Chassis corners | Required |
| M3 hardware | Approx. 36 pieces, plus spacers | M3 × 6 typical board support, nylon shoulders and washers | PCBs, cassettes and clamps | Required. Counts and depths provisional |
| M4 hardware | Approx. 36 pieces | M4 × 8 panel and M4 × 10 tray locks, inserts and washers | Panels, trays and service rails | Required. Counts and depths provisional |
| M5 hardware | Approx. 20 pieces | M5 × 8 corner sets and M5 × 10 foot attachment, matching slide nuts | Extrusion and feet | Required |
| Feet | 4 | 48 mm diameter × 16 mm high | Bottom plate | Required |
| Filter assemblies | 4 | One PS5 side, two right side, one roof mesh with removable rims | Intake openings | Required representative |
| Split grommets, looms and clips | Approx. 8 passage frames plus 30 clamps/straps | Rounded split collars, low-profile replaceable clips | Partitions and edge channels | Required. Throat and tool clearance to verify |

## Cable quantities and lengths

The [generated cable schedule](cable_schedule.csv) lists every modeled run with both endpoints, interface, installed centerline length, a preliminary length allowance, jacket size, target and fitted bend radii, and open geometry notes. RCA legs belong to grouped five-conductor YPbPr plus stereo looms. Controller pairs use two console-side leads per console. Approximate centerline measurements start and end at modeled connector boots. The factory Schuko supply cord remains a separate intact 2 m candidate cordset, and the direct PS5 HDMI uses one external certified Ultra High Speed HDMI cable sized for the installation.
