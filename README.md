# PlayStation All-in-One · v0.2.0

An editable Blender enclosure for eight original PlayStation systems. The closed envelope is **410 W × 470 D × 570 H mm** including the feet, or **109.84 L**. The design prioritizes one active console at a time and uses a graphite, ribbed front fascia derived from the owner's industrial design reference.

## Open the project

Run from the project directory.

```bash
/snap/bin/blender models/playstation_all_in_one.blend
```

The file opens on **00 Editable assembly**, with the **Open enclosure** view layer active. Use the view layer selector in the top-right of Blender to switch to **Closed enclosure** or **PSP, PS Vita and PS TV**. The portable consoles are labeled board cassettes behind the front panel. Their editable collections are **08_PSP**, **09_PS_Vita**, and **10_PS_TV**.

Enable **19_Clearance_Volumes** to inspect wireframe allowances, **20_Airflow_Visualization** for directional paths, and **21_Dimensions** for elevation dimensions. Scenes **01–22** contain the presentation cameras, connected assembly, hardware close-ups and service positions. They display the same editable parts through collection instances where a pose moves. To edit a component, select it in **00 Editable assembly**.

## Regenerate, check and render

Blender 5.3.1 was used in background mode. The generator and render script resolve paths relative to their own location.

```bash
/snap/bin/blender --background --factory-startup --threads 5 --python-exit-code 1 --python scripts/generate_model.py
/snap/bin/blender --background models/playstation_all_in_one.blend --python-exit-code 1 --python scripts/validate_geometry.py
/snap/bin/blender --background models/playstation_all_in_one.blend --python-exit-code 1 --python scripts/render_views.py -- --preview
/snap/bin/blender --background models/playstation_all_in_one.blend --python-exit-code 1 --python scripts/render_views.py
```

The generator writes [the cable schedule](docs/cable_schedule.csv). The validator writes [the geometry report](docs/geometry_validation.md). Append `-- 03 06` to the render command to render only the rear and cutaway. Append `-- --samples 24` to increase sample count. Renders use CPU Cycles with five render threads and no external assets. The editable file is overwritten by the generator. Save manual Blender work to a separate file before regeneration.

## Change dimensions and revisions

- [enclosure_config.json](data/enclosure_config.json) defines the body, standard profile and panels, equipment positions, clearances and fan positions. The bay details and offsets are generated around this baseline.
- [hardware_dimensions.json](data/hardware_dimensions.json) defines installed envelopes, published product dimensions, methods and source URLs. Source confidence applies to each dimension or group of dimensions.
- Select an alternative by adding its exact catalog key as `revision` under the console in `enclosure_config.json`. Set `layout_xyz` there to override the envelope and `center_xy` / `bottom_z` to move it. The generator uses millimeters and converts them to Blender meters.
- Selecting a revision changes the packaging envelope. The simplified cooling, mounting, antenna and port details remain revision-specific tasks. For a PS5 change, check `fan_from_front_bottom` and `fan_size` overrides, stock vent alignment and the rear plate. Large changes can require a different bay configuration. Re-run the validator and inspect the scene after edits.

## What is inside

The PS5 has a vertical chamber with side filtration, space to feed both sides of its stock fan and a short isolated rear path. An upright PS4 Slim and PS3 Slim share the other chamber's cold supply, with separate rear exhaust collars. PS1 and PS2 use removable board trays. PSP, Vita and PlayStation TV use front cassettes. A lower technical bay contains a ten-outlet strip segregated from the video, network, USB and ESP32 decks. V0.2.0 adds its commercial auxiliary supply, all modeled cable families, the five-port Ethernet expansion, donor-specific controller carriers, rear connector service and mounted tray hardware. See the [integration notes](docs/integration_v0.2.0.md) and [preliminary BOM](docs/bill_of_materials.md).

The provisional donors are PS1 SCPH-55xx/PU-18, PS2 SCPH-700xx Slim, PS3 CECH-20xx/21xx Slim, PS4 CUH-22xx Slim, a launch disc PS5 packaging baseline, a PSP-3000-shaped allowance, Vita PCH-2000 and PS TV VTE-1000. The owner's PS3, PS5 and PSP labels still need to be recorded.

[Hardware research](docs/hardware_research.md) records evidence and revision tradeoffs. The [design report](docs/design_report.md) describes the packaging, interfaces and outstanding physical tests. The sample display is illustrative. Geometry checks apply to the modeled envelopes and clearances. Thermal performance, RF, electrical integration and fabrication details require validation on the selected hardware.

## Rendered views

| View | File |
|---|---|
| Product and USB flap | [01_hero.png](renders/01_hero.png) |
| Front dimensions and controls | [02_front.png](renders/02_front.png) |
| Rear ports and exhaust | [03_rear.png](renders/03_rear.png) |
| PS5 intake side | [04_left.png](renders/04_left.png) |
| Right service side | [05_right.png](renders/05_right.png) |
| Internal cutaway | [06_internal_cutaway.png](renders/06_internal_cutaway.png) |
| Conceptual airflow | [07_airflow.png](renders/07_airflow.png) |
| Exploded assembly | [08_exploded.png](renders/08_exploded.png) |
| Internal top plan | [09_top_internal.png](renders/09_top_internal.png) |
# all_playstationsEnclosure

| Connected internal assembly | [10_connected_assembly.png](renders/10_connected_assembly.png) |
| Power distribution | [11_power_distribution.png](renders/11_power_distribution.png) |
| Analog and HDMI hardware | [12_video_distribution.png](renders/12_video_distribution.png) |
| Router and Ethernet | [13_router_ethernet.png](renders/13_router_ethernet.png) |
| Legacy controller adapters | [14_controller_adapters.png](renders/14_controller_adapters.png) |
| ESP32 and control wiring | [15_control_wiring.png](renders/15_control_wiring.png) |
| PS5 intake clearances | [16_ps5_dual_intake.png](renders/16_ps5_dual_intake.png) |
| Antenna placement | [17_antenna_placement.png](renders/17_antenna_placement.png) |
| Drilled trays and retained fasteners | [18_tray_fasteners.png](renders/18_tray_fasteners.png) |
| Panel attachment | [19_panel_attachment.png](renders/19_panel_attachment.png) |
| Installed cable routing | [20_cable_routing.png](renders/20_cable_routing.png) |
| Exploded service assembly | [21_exploded_service.png](renders/21_exploded_service.png) |
| Installed auxiliary plan | [22_installed_top.png](renders/22_installed_top.png) |
