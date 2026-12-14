# Mechanical validation

PASS means the stated modeled check passed. REVIEW identifies a procurement or physical test. Envelope checks use conservative axis-aligned boxes and explicit obstruction sets. Tray supports, housings, connectors and mating materials may contact intentionally.

| Result | Check | Finding |
|---|---|---|
| PASS | Closed exterior geometry | Measured mesh bounds including feet, excluding factory cord: 410.0 × 470.0 × 570.0 mm (W × D × H). |
| PASS | Scene and units | 10 scenes, metric, one Blender unit per meter. |
| PASS | Camera scene count | 01_hero, 02_front, 03_rear, 04_left, 05_right, 06_internal_cutaway, 07_airflow, 08_exploded, 09_top_internal |
| PASS | Original system envelopes | PS1, PS2, PS3, PS4, PS5, PSP, Vita, PSTV |
| PASS | Presentation part identity | Each camera places each original part at most once using the installed object or a collection instance. |
| PASS | Handheld access in the editable scene | The Open enclosure view exposes the board cassettes. PSP, PS Vita and PS TV also have an isolated view layer. |
| PASS | Installed envelope overlap | 19 independent console and auxiliary boxes are pairwise disjoint. |
| PASS | Hardware stays inside enclosure | All package boxes fit. |
| PASS | Frame and divider intersections | No independent package intersects a modeled crossmember, upright or thermal partition. |
| PASS | Inlet reserved-volume intersections | 7 volumes with declared package obstruction sets. |
| PASS | Outlet reserved-volume intersections | 3 volumes with declared package obstruction sets. |
| PASS | Rf reserved-volume intersections | 10 volumes with declared package obstruction sets. |
| PASS | Connector reserved-volume intersections | 16 volumes with declared package obstruction sets. |
| PASS | Cable reserved-volume intersections | 3 volumes with declared package obstruction sets. |
| PASS | Tray reserved-volume intersections | 2 volumes with declared package obstruction sets. |
| PASS | PS3 modeled rear opening | 67% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS4 modeled rear opening | 67% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS5 modeled rear opening | 87% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS5 cord and button harness panel passage | 27 × 34 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Right front control and USB panel passage | 25 × 22 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Rear signal and power looms panel passage | 34 × 33 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Enclosed adapter pigtails panel passage | 26 × 21 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | PS5 upper window alignment | 10.5 mm minimum projected margin from provisional RF sight volume to insert edge. |
| PASS | PS5 front window alignment | 33.2 mm minimum projected margin from provisional RF sight volume to insert edge. |
| PASS | PS5 two-sided inlet gap | 43 mm from left filter plane to retail envelope; 33 mm to divider on right. Right reserve 31 mm. |
| PASS | PS5 direct plug/rear route | 94 mm native port to panel; 86 mm exterior service volume. Cable-specific curvature requires a real plug. |
| PASS | Right auxiliary discharge depth | 17 mm worst case from fan body to console envelope. |
| PASS | PS1 geometric withdrawal | Aperture edge margin 47.0 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PS2 geometric withdrawal | Aperture edge margin 49.5 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PS3 geometric withdrawal | Aperture edge margin 10.0 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PS4 geometric withdrawal | Aperture edge margin 19.0 mm, other package blockers []. Remove PS3 first. |
| PASS | PS5 geometric withdrawal | Aperture edge margin 5.0 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PSP geometric withdrawal | Aperture edge margin 8.5 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | Vita geometric withdrawal | Aperture edge margin 2.5 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PSTV geometric withdrawal | Aperture edge margin 1.0 mm, other package blockers []. Disconnect cables and remove the applicable service parts. |
| PASS | PDU tray lifts over lower 2020 extrusion | 17 mm lift; 1.0 mm aperture margin with modeled seated low-profile plugs. Cord service slack required. |
| PASS | Ten corded Schuko plug bodies | 8 mm minimum conservative horizontal body separation; 19.8 mm vertical clearance over seated grips. |
| PASS | Inline adapter carriers clear seated plugs | 6 preliminary inline brick spaces; 10.5 mm minimum lateral separation from the plug field. |
| REVIEW | Oversize mains adapter beside populated sockets | Example 64 × 69 × 51 mm wall wart overlaps the plug at socket(s) [6]. Design relies on corded plugs and inline bricks. |
| REVIEW | Power strip length procurement | Modeled at manufacturer-listed 420 × 100 × 60 mm. Other listings disagree. Confirm hard body length, lug locations and cord exit orientation before purchasing. |
| REVIEW | Physical and operating validation | Confirm standoff holes and intake/antenna coordinates, port tooling, cable strain and radii, temperatures, filter restriction, RF performance, simultaneous accidental activation, bonding and electrical integration. |

## Packaging studies

Minimum H × W × D for this orientation and allowances is approximately 566 × 400 × 470 mm.

| Candidate | H × W × D (mm) | Volume | Geometric screen |
|---|---:|---:|---|
| Compact | 500 × 300 × 450 | 67.50 L | height short by 66 mm; width short by 100 mm; depth short by 20 mm |
| Balanced | 550 × 350 × 450 | 86.62 L | height short by 16 mm; width short by 50 mm; depth short by 20 mm |
| Spacious | 600 × 400 × 500 | 120.00 L | Passes preliminary gross screen |
| Selected | 570 × 410 × 470 | 109.84 L | Passes preliminary gross screen |
