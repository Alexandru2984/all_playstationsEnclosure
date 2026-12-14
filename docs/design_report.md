# Preliminary design report

## Selected packaging

The proposed shell is **570 H × 410 W × 470 D mm** including 16 mm feet. The external bounding volume is **109.84 L**. This includes the closed panels and excludes the factory power cord, the open USB flap and installation/service space outside the shell. The width is driven by the launch PS5 and its side plenums next to two upright stock console assemblies. The height allows the 390 mm PS5 above a segregated power bay. The manufacturer-listed 420 mm power strip length drives depth and side withdrawal access.

| Envelope | H × W × D | Volume | Feasibility |
|---|---:|---:|---|
| Compact | 500 × 300 × 450 mm | 67.50 L | The PS5 and power-bay stack exceed height. The right assemblies and PS5 air gaps exceed width. The selected strip and service access exceed depth. |
| Balanced | 550 × 350 × 450 mm | 86.6 L | Depth and width still constrain the intact strip and console spacing. Height misses the PS5 upper installation envelope. |
| Spacious | 600 × 400 × 500 mm | 120.00 L | Passes gross screening at minimum width. The extra height and depth leave unused volume for this donor set. |
| Selected | 570 × 410 × 470 mm | 109.84 L | Keeps a 10 mm width allowance above the estimated screening minimum. Shortens the Spacious design by 30 mm in height and 30 mm in depth. |

A PS5 Slim and a measured shorter enclosed PDU could reopen the smaller-envelope study. The cited launch dimensions, owner revision uncertainty and current strip dimensions informed this first layout. The [generated geometric report](geometry_validation.md) has the numerical screening results.

## Mechanical arrangement and access

- Face the front with the PS5 on the left. Its padded side-load rail engages the original chassis support region. Preserve the original pressure stack, liquid metal containment, guides, shields, PSU path and paired disc assembly where fitted. Verify the removable front cassette panel's fit against the actual disc slot and button locations before adding a dedicated disc slot extension. Disc access in this preliminary layout is through the removable front service panel.
- The upright PS3 and PS4 sleds install from the right. PS3 slides out first for PS4 service. Reuse the stock stands or approved mounting points where they fit, then capture the assembly with padded brackets. Right-side fan cassettes or internal service braces may require removal for withdrawal. PS1 and PS2 slide out below on insulated board trays. PSP, Vita and PS TV are mounted to individually removable polymer cassettes at the front. Insulating standoffs shown for bare boards are provisional, with holes and underside clearances awaiting board measurements.
- The lower power compartment uses an enclosed ten-outlet strip with side-service tray and original group switches behind the front access hatch. A split rear cable plate retains the intact original cord. Four console adapter reserves and two upper inline-brick pockets for the router and auxiliary logic sit alongside the strip. The technical roof and power partition have discrete split-grommet passages for the original cords and detachable looms. The vertically stacked low-voltage decks on the right allow separate front or right service once their panel is removed. Recessed front USB has three shared USB-A, an optional PS5 USB-C extension and an independent charge-port position.
- Use cut 2020 T-slot extrusion with stock brackets and fasteners, 2 mm folded aluminum skins and lift-off panels, perforated vent cartridges, insulating feet and replaceable non-metallized ABS or polycarbonate window inserts. PCB trays are aluminum with electrical standoffs. Use revision-specific pads or modest printed duct transitions where needed. Verify strength, tip stability and brackets with measured masses before mechanical release. [Example extrusion specification](https://cdn.item24.com/product-assets/DOK_PROD_37003_%23SEN_%23AIN_%23V1.pdf)

## Cooling and wireless

Filtered left-side intake and a front wraparound plenum feed the two original PS5 fan faces. The model provides **43 mm** from the filter plane to the PS5 outer envelope and **33 mm** from the opposite envelope side to the divider. The rear transfer runs straight to the case outlet and has a lower port tunnel. It must mate with the exact stock rear exhaust and PSU vent features once the donor is known. The chamber shares its air boundaries with neither the PS3/PS4 exhaust cavities nor the lower technical bay.

The PS3 and PS4 use their original shrouds, fans and heatsinks. Two standard 120 mm right auxiliary intakes are a starting hypothesis. Their mounts are accessible and the internal fans can operate with auxiliary fans idle. Front and top make-up openings provide parallel cold-air paths. Short individual rear collars separate both exhaust streams from the shared intake. The lower bay and legacy board levels have passive passages. Cleanable intake filters add pressure loss that must be measured, including partially loaded media. Measure clearance against Sony's stock ventilation guidance before physical operation. The model has approximately 100 mm behind the case as a placement/recirculation reference. Sony advises at least 100 mm clear around each side of the stock PS5, so the enclosed plenum needs bench comparison to the stock system. [Sony PS5 ventilation guidance](https://www.playstation.com/en-ph/support/hardware/ps5-console-noise/)

RF sections are separate. The PS5 has provisional paths to the upper window and front fascia, plus an adjustable side ABS strip. PS4 has an unbacked front insert, PS3 has an upper right-side band, and the portable cassettes face the unbacked polymer fascia. The router has its own lower side window. Legacy adapter slots are oriented toward the right-side openings, where reception still depends on the grille and adapter construction. Preserve stock coax and antenna geometry where possible. Measure the antenna landmarks against the metal frame, PSU, guides and cables before any relocation. Exercise two dedicated controllers per system wherever supported and confirm coexistence, range and wake behavior. Project the PSP/Vita RF positions only after identifying the selected board and its stock antenna.

The airflow arrows are conceptual directions. Hard walls, internal assemblies, grilles, fans and wireframe air volumes are separate Blender objects, so the geometry can be simplified for a future airflow study. Installed behavior depends on loaded filters, original fan curves, vent loss, sealed interfaces, placement, and credible multi-console fault scenarios.

## Signal, control and power

```text
PS1 / PS2 / compatible PSP -> format-aware analog switch -> shared upscaler
                                                          -> shared HDMI switch
PS3 / PS4 / PS TV / optional Vita USB host ----------------> shared HDMI switch -> HDMI OUT 1

PS5 native HDMI socket -> open access and one Ultra High Speed HDMI cable -> HDMI OUT 2
```

The design has one analog selector, one shared upscaler, one shared 5–8-input HDMI selector and a reserve for adapters. The Vita USB host is an optional HDMI source whose hardware and software remain to be selected. The direct PS5 output has a recessed native socket with **94 mm** to the outer panel and a separate **86 mm** exterior service volume. Select the real cable body and its bend radius before committing to the replaceable port plate.

The front USB switch presents the shared downstream ports to one selected host among PS2, PS3, PS4 and PS5. Permanent storage is dedicated to its host. The router uses one uplink and four LAN ports for PS2/3/4/5. PS TV Ethernet would require reassigning a port or choosing a router with a fifth LAN port. The representative router has no USB storage host. An optional SMB datastore needs a suitable router or a separate host on the isolated segment. Verify legacy 2.4 GHz compatibility and keep obsolete Wi-Fi modes and older SMB clients isolated from the main network. The ESP32, IR window, display, separated interface board and sensor/fan headers define physical space for isolated button operation, source select and status. Original button connectors and system-specific interface design remain to be measured.

The strip budget is ten outlets, provisionally eight console supplies plus router and one suitable low-voltage auxiliary supply. Confirm the number and ratings of original adapters and eligible auxiliary loads before procurement. Large wall warts can overlap an opposing plug. Use compatible corded plugs and inline original adapters as planned, or reconsider the outlet/body layout if ten outlets are insufficient. The PDU drawing uses the manufacturer's non-packaged body dimensions and approximate plug spacing. Confirm the casing and inserted plugs in a physical mockup. Validate grounding or appropriate protective bonding of the aluminum enclosure, insulation, mains segregation, intact cord strain relief, heat, overload behavior and relevant product requirements through qualified electrical review before energizing a prototype. [European Commission electrical equipment safety overview](https://single-market-economy.ec.europa.eu/sectors/electrical-and-electronic-engineering-industries-eei/low-voltage-directive-lvd_en)

## Validation and measurements to collect

The automated mechanical checks cover enclosure bounds, separations of the installed packages, frame intersections, reserved cold/warm air and RF volumes, connector pockets, low-voltage cable routes, Schuko plug spacing and module withdrawal envelopes. Visibility rays also check for solid obstructions at the simplified original rear outlets. These checks use exposed rails and proxy geometry, with intended contacts excluded. Cutaway and exploded poses show service access and component identity. Use the main scene to inspect the installed configuration.

1. Record CFI, CECH and PSP labels from the owned hardware. Measure assembled stock PS5 support points, side and rear vent extents, power supply intake/exhaust, plug locations, coax length and antenna position. Measure the PS3 donor's duct and drive-related components.
2. Measure revision-specific PS4, PS1/PS2 and handheld outlines, connector bodies, mounts and underside clearances. Confirm drive access, PS1 PSU enclosure, controller support, battery-free portable operation and how essential peripherals remain connected.
3. Confirm strip body, lugs, switch travel and cable exit with the real strip. Mock up all plugs and original adapters together. Confirm selected HDMI, USB, Ethernet and AV tails with manufacturer bend specifications, latch access and real service loops.
4. Compare the ducted PS5 with a stock benchmark before routine use. Check PS3/PS4 auxiliary fan interaction, filter loading and recirculation. Validate the enclosure's response to additional consoles turning on accidentally, as well as fan obstruction or failure, with safe shutdown behavior and a qualified electrical review.

## V0.2.0 integration addendum

The original 410 × 470 × 570 mm exterior and console positions are retained. The [detailed integration report](integration_v0.2.0.md) supersedes the preliminary auxiliary layout, rear connector access, power assumptions and wired port allocation above. It describes the 10-outlet and auxiliary current budget, populated port maps, cabling, service hardware and remaining physical checks.
