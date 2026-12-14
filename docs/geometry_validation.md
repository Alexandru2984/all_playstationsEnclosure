# Mechanical validation

PASS means the stated modeled check passed. REVIEW identifies a procurement or physical test. Envelope checks use conservative axis-aligned boxes and explicit obstruction sets. Tray supports, housings, connectors and mating materials may contact intentionally.

| Result | Check | Finding |
|---|---|---|
| PASS | Closed exterior geometry | Measured mesh bounds including feet, excluding factory cord: 410.0 × 470.0 × 570.0 mm (W × D × H). |
| PASS | Scene and units | 23 scenes, metric, one Blender unit per meter. |
| PASS | Camera scene count | 01_hero, 02_front, 03_rear, 04_left, 05_right, 06_internal_cutaway, 07_airflow, 08_exploded, 09_top_internal, 10_connected_assembly, 11_power_distribution, 12_video_distribution, 13_router_ethernet, 14_controller_adapters, 15_control_wiring, 16_ps5_dual_intake, 17_antenna_placement, 18_tray_fasteners, 19_panel_attachment, 20_cable_routing, 21_exploded_service, 22_installed_top |
| PASS | Original system envelopes | PS1, PS2, PS3, PS4, PS5, PSP, Vita, PSTV |
| PASS | Presentation part identity | Each camera places each original part at most once using the installed object or a collection instance. |
| PASS | Handheld access in the editable scene | The Open enclosure view exposes the board cassettes. PSP, PS Vita and PS TV also have an isolated view layer. |
| PASS | Installed envelope overlap | 22 independent console and auxiliary boxes are pairwise disjoint. |
| PASS | Hardware stays inside enclosure | All package boxes fit. |
| PASS | Frame and divider intersections | No independent package intersects a modeled crossmember, upright or thermal partition. |
| PASS | Inlet reserved-volume intersections | 7 volumes with declared package obstruction sets. |
| PASS | Outlet reserved-volume intersections | 3 volumes with declared package obstruction sets. |
| PASS | Rf reserved-volume intersections | 10 volumes with declared package obstruction sets. |
| PASS | Connector reserved-volume intersections | 10 volumes with declared package obstruction sets. |
| PASS | Cable reserved-volume intersections | 0 volumes with declared package obstruction sets. |
| PASS | Tray reserved-volume intersections | 2 volumes with declared package obstruction sets. |
| PASS | PS3 modeled rear opening | 67% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS4 modeled rear opening | 67% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS5 modeled rear opening | 87% of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate. |
| PASS | PS5 cord and button harness panel passage | 30 × 43 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Right front control and USB panel passage | 39 × 42 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Rear signal and power looms panel passage | 47 × 45 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | Enclosed adapter pigtails panel passage | 26 × 21 mm modeled clear throat inside the split edge protection; check real molded connector dimensions. |
| PASS | PS5 upper window alignment | 10.5 mm minimum projected margin from provisional RF sight volume to insert edge. |
| PASS | PS5 front window alignment | 33.2 mm minimum projected margin from provisional RF sight volume to insert edge. |
| PASS | Other radio-window projections | PS4 front strip 3.5 mm, PS3 upper outer radiator 4.5 mm, Router internal RF region 4 mm, PS1 adapter edge antenna 2 mm, PS2 adapter edge antenna 2 mm, PSP original Wi-Fi edge 16.5 mm, Vita shoulder Wi-Fi antenna 16 mm, PS TV antenna reserve 10.5 mm. Projection clearance does not establish radio performance. |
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
| PASS | Inline adapter carriers clear seated plugs | 5 preliminary inline brick spaces; 11 mm minimum lateral separation from the plug field. |
| REVIEW | Oversize mains adapter beside populated sockets | Example 64 × 69 × 51 mm wall wart overlaps the plug at socket(s) [6]. Design relies on corded plugs and inline bricks. |
| REVIEW | Power strip length procurement | Modeled at manufacturer-listed 420 × 100 × 60 mm. Other listings disagree. Confirm hard body length, lug locations and cord exit orientation before purchasing. |
| REVIEW | Physical and operating validation | Confirm standoff holes and intake/antenna coordinates, port tooling, cable strain and radii, temperatures, filter restriction, RF performance, simultaneous accidental activation, bonding and electrical integration. |
| PASS | AC outlet capacity | Eight consoles, one router adapter and one commercial auxiliary supply. All ten Schuko positions populated. |
| PASS | Auxiliary USB source budget | 11.55 A allocated at 5 V vs 12 A nameplate. 2.30 A highest allocation vs 2.4 A per port. Confirm actual loads. |
| PASS | Network topology | Five wired console drops, one router WAN uplink and one router-to-switch patch. |
| PASS | PS5 HDMI remains direct | Native HDMI mating position remains accessible to an external cable. |
| PASS | Isolated original button looms | Eight conceptual isolated interfaces to original button carriers. Revision-specific electrical details are open. |
| PASS | Installed cable centerlines inside closed shell | All 109 installed centerlines remain inside the shell. The intact external strip cord is separate. |
| PASS | Round cable jackets inside closed shell | Sampled centerlines plus jacket radii fit for all 109 round cables. Ribbon width requires separate checking. |
| PASS | Detailed cable keep-out checks | 109 routed centerlines clear the shield, active cooling and protected package fields in the current model. |
| REVIEW | Cable static bend allowances | 9 runs have preliminary bends tighter than the target. AC-01, AC-03, AC-04, 5V-07, HD-04, NET-03, NET-07, CTL-03, FAN-01 |
| REVIEW | Cable-to-cable dressing screen | 39 sampled close-approach pairs across 26 runs. The cable schedule names the pairs. Separate individual jackets within shared grommets, clips and crossings on the prototype. |
| PASS | Connector body interference screen | 181 molded plug bodies are separated in a conservative AABB check. |
| PASS | Molded plug access next to installed hardware | Plug grips clear neighboring case envelopes. The mating body and internal RF terminations are intentional. |
| PASS | Cable clearance from representative screw shanks | Sampled centerlines clear the conservative head and shank boxes of 98 placed fasteners. |
| PASS | Service volumes modeled | 5 disconnected tray and module sweeps; 4 representative tool positions. |
| PASS | Representative driver volumes | Four driver volumes clear the installed package envelopes; confirm tool length with the real screws. |

## Vent open area

Per-grille projected geometry. Filter cells use the modeled strand pitch, which excludes real media loss, frame occlusion and pressure drop.
PS5 intake and PS3/PS4 exhaust remain separate, with removable lower connector hatches below the hot slots.

| Opening | Gross mm² | Unfiltered geometric open mm² | With modeled filter grid mm² |
|---|---:|---:|---:|
| PS5 full-height intake | 72540 | 55750 | 43912 |
| Power bay side service grille | 48564 | 38723 | — |
| Right cool-air intake 1 | 69778 | 54015 | 42546 |
| Right cool-air intake 2 | 24816 | 19486 | 15348 |
| Low-voltage bay inlet | 20400 | 16652 | — |
| Right make-up air | 3460 | 2733 | — |
| PS5 straight exhaust | 32175 | 25541 | — |
| PS4 exhaust | 9486 | 7023 | — |
| PS3 exhaust | 16968 | 12558 | — |
| Power bay outlet | 2964 | 2309 | — |
| Low-voltage outlet | 4002 | 3149 | — |
| Legacy outlet | 12201 | 9935 | — |
| PS3 and PS4 top make-up opening | 17812 | 14133 | 11132 |

## Packaging studies

Minimum H × W × D for this orientation and allowances is approximately 566 × 400 × 470 mm.

| Candidate | H × W × D (mm) | Volume | Geometric screen |
|---|---:|---:|---|
| Compact | 500 × 300 × 450 | 67.50 L | height short by 66 mm; width short by 100 mm; depth short by 20 mm |
| Balanced | 550 × 350 × 450 | 86.62 L | height short by 16 mm; width short by 50 mm; depth short by 20 mm |
| Spacious | 600 × 400 × 500 | 120.00 L | Passes preliminary gross screen |
| Selected | 570 × 410 × 470 | 109.84 L | Passes preliminary gross screen |
