"""Reopen the Blender model and check explicit package and service volumes."""
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT/"data/enclosure_config.json").read_text())
CATALOG = json.loads((ROOT/"data/hardware_dimensions.json").read_text())
TOL = 0.05


def limits(package):
    c,s = package
    return tuple(tuple(v+sign*d/2 for v,d in zip(c,s)) for sign in (-1,1))


def penetration(one,two):
    (a,b),(c,d) = limits(one),limits(two)
    return tuple(min(y,v)-max(x,u) for x,y,u,v in zip(a,b,c,d))


def intersects(one,two):
    return min(penetration(one,two)) > TOL


def gap(a,b):
    return min(penetration(a,b))


def fits(planar_rect, package, axes):
    lo,hi = limits(package)
    u,v = axes
    a,b,c,d = planar_rect
    return min(lo[u]-a,b-hi[u],lo[v]-c,d-hi[v])


def swept(package, axis, endpoint):
    low, high = limits(package)
    low,high = list(low),list(high)
    low[axis] = min(low[axis], endpoint)
    high[axis] = max(high[axis], endpoint)
    return tuple((a+b)/2 for a,b in zip(low,high)), tuple(b-a for a,b in zip(low,high))


def collection_bounds(collection_names):
    points = []
    for name in collection_names:
        for obj in bpy.data.collections[name].all_objects:
            if obj.type != "MESH":
                continue
            points.extend(tuple(v*1000 for v in obj.matrix_world @ Vector(corner))
                          for corner in obj.bound_box)
    return tuple((min(vals),max(vals)) for vals in zip(*points))


def rear_open_fraction(system, assets):
    """Sample the final millimeters of editable outlet geometry for solid plugs."""
    group = {"PS3": "05_PS3", "PS4": "06_PS4", "PS5": "07_PS5"}[system]
    (x,y,z),(w,d,h) = assets[system]
    back = y+d/2
    obstacles = []
    for obj in bpy.data.collections[group].objects:
        if obj.type != "MESH":
            continue
        coords = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        if max(v.y for v in coords) < (back-4)/1000:
            continue
        local = obj.matrix_world.inverted()
        direction = local.to_3x3() @ Vector((0,1,0))
        obstacles.append((obj,local,direction))
    hits = 0
    count_x,count_z = 15,28
    for i in range(count_x):
        for j in range(count_z):
            xx = (x+w*.91*((i+.5)/count_x-.5))/1000
            zz = (z+h*(.12+.32*((j+.5)/count_z-.5)))/1000
            start = Vector((xx,(back-4)/1000,zz))
            if any(obj.ray_cast(local @ start,direction,distance=.019)[0]
                   for obj,local,direction in obstacles):
                hits += 1
    return 1-hits/(count_x*count_z)


def main():
    report = []
    failed = []
    def check(title,passed,note, advisory=False):
        status = "PASS" if passed else "REVIEW" if advisory else "FAIL"
        report.append((status,title,note))
        if not passed and not advisory:
            failed.append(title)

    scene = bpy.data.scenes["00 Editable assembly"]
    bpy.context.window.scene = scene
    saved = json.loads(bpy.data.texts["Packaging data.json"].as_string())
    assets = saved["assets"]
    voids = saved["clearances"]
    structure = saved["frame_and_separators"]
    W,D,H = CONFIG["outer_xyz"]
    frame = CONFIG["frame_profile"]
    bpy.context.window.view_layer = scene.view_layers["Closed enclosure"]
    bpy.context.view_layer.update()
    outer = collection_bounds(["01_Enclosure"])
    open_view = scene.view_layers["Open enclosure"]
    bpy.context.window.view_layer = open_view
    bpy.context.view_layer.update()
    observed = [b-a for a,b in outer]
    check("Closed exterior geometry",all(abs(x-y)<.15 for x,y in zip(observed,(W,D,H))),
          f"Measured mesh bounds including feet, excluding factory cord: {observed[0]:.1f} × {observed[1]:.1f} × {observed[2]:.1f} mm (W × D × H).")
    check("Scene and units",scene.unit_settings.scale_length==1 and scene.unit_settings.system=="METRIC",
          f"{len(bpy.data.scenes)} scenes, metric, one Blender unit per meter.")
    cameras = [s for s in bpy.data.scenes if s!=scene and s.camera is not None]
    check("Camera scene count",len(cameras)==9,", ".join(s.name for s in sorted(cameras,key=lambda s:s.name)))
    systems = list(CATALOG["hardware"])
    check("Original system envelopes",all(s in assets for s in systems),", ".join(systems))

    geometry_types = {"MESH","CURVE","FONT"}
    original_parts = {part for part in scene.objects if part.type in geometry_types}
    repeat_parts, foreign_parts = [], []
    for view in cameras:
        stage = view.collection.children[view.name+" geometry"]
        parts = Counter()
        for item in stage.objects:
            if item.instance_type == "COLLECTION":
                parts.update(part for part in item.instance_collection.all_objects if part.type in geometry_types)
            elif item.type in geometry_types:
                parts[item] += 1
        repeat_parts.extend(f"{view.name}/{part.name}" for part,n in parts.items() if n > 1)
        foreign_parts.extend(f"{view.name}/{part.name}" for part in parts if part not in original_parts)
    check("Presentation part identity",not repeat_parts and not foreign_parts,
          ", ".join(repeat_parts+foreign_parts) or
          "Each camera places each original part at most once using the installed object or a collection instance.")

    portable_names = ("PSP","Vita","PSTV")
    handheld_view = scene.view_layers["PSP, PS Vita and PS TV"]
    handhelds = [bpy.data.objects.get(name+" simplified original logic board") for name in portable_names]
    check("Handheld access in the editable scene",
          all(part is not None and
              part.visible_get(view_layer=open_view) and part.visible_get(view_layer=handheld_view)
              for part in handhelds),
          "The Open enclosure view exposes the board cassettes. PSP, PS Vita and PS TV also have an isolated view layer.")

    colliding = [(a,b) for a,b in combinations(assets,2) if intersects(assets[a],assets[b])]
    check("Installed envelope overlap",not colliding,str(colliding) if colliding else
          f"{len(assets)} independent console and auxiliary boxes are pairwise disjoint.")
    protruding = []
    for name,p in assets.items():
        lo,hi = limits(p)
        if any(a<-TOL or b>edge+TOL for a,b,edge in zip(lo,hi,(W,D,H))):
            protruding.append(name)
    check("Hardware stays inside enclosure",not protruding,", ".join(protruding) or "All package boxes fit.")
    contact = [(name,bracket) for name,package in assets.items() for bracket,solid in structure.items()
               if intersects(package,solid)]
    check("Frame and divider intersections",not contact,str(contact) if contact else
          "No independent package intersects a modeled crossmember, upright or thermal partition.")

    for kind in ("inlet","outlet","rf","connector","cable","tray"):
        checks = [data for data in voids.values() if isinstance(data,dict) and data.get("kind")==kind]
        overlaps = [(title,b) for title,entry in voids.items()
                    if isinstance(entry,dict) and entry.get("kind")==kind
                    for b in entry["blockers"] if intersects((entry["center"],entry["size"]),assets[b])]
        check(f"{kind.capitalize()} reserved-volume intersections",not overlaps,
              str(overlaps) if overlaps else f"{len(checks)} volumes with declared package obstruction sets.")

    for name in ("PS3","PS4","PS5"):
        opening = rear_open_fraction(name,assets)
        check(name+" modeled rear opening",opening>=.55,
              f"{opening:.0%} of sampled rays at the simplified stock outlet plane reach the collar unobstructed. A geometry check with no flow estimate.")

    for passage in ("PS5 cord and button harness", "Right front control and USB",
                    "Rear signal and power looms", "Enclosed adapter pigtails"):
        a,b = voids[passage+" net passage"]
        check(passage+" panel passage",max(a,b)>=24 and min(a,b)>=20,
              f"{a:g} × {b:g} mm modeled clear throat inside the split edge protection; check real molded connector dimensions.")

    rf_panels = voids["PS5 RF panel openings"]
    for window,volume,axes in [
        ("upper","PS5 upper cable retained radiator A RF sight volume",(0,1)),
        ("front","PS5 leading radiator B RF sight volume",(0,2)),
    ]:
        volume = voids[volume]
        margin = fits(rf_panels[window],(volume["center"],volume["size"]),axes)
        check(f"PS5 {window} window alignment",margin>=0,
              f"{margin:g} mm minimum projected margin from provisional RF sight volume to insert edge.")

    clearance = CONFIG["clearance_mm"]
    inward = clearance["ps5_right_intake"]
    x5,y5,z5 = assets["PS5"][0]
    w5,d5,h5 = assets["PS5"][1]
    wallgap = CONFIG["divider_x"]-1-(x5+w5/2)
    leftgap = x5-w5/2-7
    check("PS5 two-sided inlet gap",wallgap>=inward>=clearance["minimum_ps5_right"] and leftgap>=35,
          f"{leftgap:g} mm from left filter plane to retail envelope; {wallgap:g} mm to divider on right. Right reserve {inward:g} mm.")
    ps5_tail = D-y5-d5/2
    check("PS5 direct plug/rear route",ps5_tail>=clearance["major_connector_depth"] and
          voids["Rear service space for direct HDMI and unplugging"]["size"][1]>=clearance["minimum_cable_outer_space"],
          f"{ps5_tail:g} mm native port to panel; 86 mm exterior service volume. Cable-specific curvature requires a real plug.")
    fan_gap = W-34-max(limits(assets["PS3"])[1][0],limits(assets["PS4"])[1][0])
    check("Right auxiliary discharge depth",fan_gap>=16,f"{fan_gap:g} mm worst case from fan body to console envelope.")

    aps = voids["side openings"]
    for name in systems:
        package = assets[name]
        direction = CONFIG["modules"][name]["remove"]
        if direction == "-Y":
            aperture,axis,axes,end = aps["portable forward extraction"],1,(0,2),-25
        else:
            positive = direction == "+X"
            aperture = aps["right console extraction" if positive else "PS5 side extraction"]
            axis,axes,end = 0,(1,2),W+120 if positive else -127
            c,s = package
            # Sled footprint and the few attachment details crossing its extraction plane.
            package = ((c[0],c[1],c[2]-4),(s[0]+12,s[1]+(12 if name in ("PS3","PS4") else 8),s[2]+8))
        aperture_margin = fits(aperture,package,axes)
        travel = swept(package,axis,end)
        prerequisites = {"PS4":{"PS3"}}.get(name,set())
        obstacles = [a for a in systems if a!=name and a not in prerequisites and intersects(travel,assets[a])]
        check(name+" geometric withdrawal",aperture_margin>=-TOL and not obstacles,
              f"Aperture edge margin {aperture_margin:.1f} mm, other package blockers {obstacles}."
              + (" Remove PS3 first." if prerequisites else " Disconnect cables and remove the applicable service parts."))
    p,c = voids["PDU brackets and cradle"]
    pdu_center,pdu_size = assets["strip"]
    seated = voids["Schuko seated plugs"]
    plug_top = max(limits((plug["center"],plug["size"]))[1][2] for plug in seated)
    tray_base = p[2]-c[2]/2
    lift = 17
    pdu_limit = (pdu_center[0],pdu_center[1],(tray_base+plug_top)/2+lift), (c[0],c[1],plug_top-tray_base)
    clearance_margin = fits(aps["power strip side extraction"],pdu_limit,(1,2))
    check("PDU tray lifts over lower 2020 extrusion",clearance_margin>=0 and tray_base+lift>=CONFIG["body_bottom"]+frame+3,
          f"{lift:g} mm lift; {clearance_margin:.1f} mm aperture margin with modeled seated low-profile plugs. Cord service slack required.")

    headroom = CONFIG["tech_roof_z"]-1.15-plug_top
    plug_dims = CATALOG["auxiliary"]["plug"]["xyz"]
    sockets = voids["Schuko socket positions"]
    all_ten = [((a,b,100),plug_dims) for a,b in sockets]
    spacing_min = min(-gap(a,b) for a,b in combinations(all_ten,2))
    check("Ten corded Schuko plug bodies",spacing_min>=0 and headroom>=17,
          f"{spacing_min:g} mm minimum conservative horizontal body separation; {headroom:.1f} mm vertical clearance over seated grips.")
    adapters = voids["Inline adapter bodies"]
    clashing_adapters = [(name,plug["outlet"]) for name,adapter in adapters.items() for plug in seated
                         if intersects(adapter,(plug["center"],plug["size"]))]
    adapter_lateral = min(limits(adapter)[0][0]-max(limits(plug)[1][0] for plug in all_ten)
                          for adapter in adapters.values())
    check("Inline adapter carriers clear seated plugs",not clashing_adapters and adapter_lateral>=0,
          f"{len(adapters)} preliminary inline brick spaces; {adapter_lateral:g} mm minimum lateral separation from the plug field.")
    sample = CATALOG["auxiliary"]["plug"]["oversize_wall_wart_xyz"]
    wall_wart_blocks = [i+1 for i,pkg in enumerate(all_ten) if i!=0 and intersects(
        ((sockets[0][0],sockets[0][1],100),sample), pkg)]
    check("Oversize mains adapter beside populated sockets",not wall_wart_blocks,
          f"Example {sample[0]} × {sample[1]} × {sample[2]} mm wall wart overlaps the plug at socket(s) {wall_wart_blocks}. Design relies on corded plugs and inline bricks.",True)
    check("Power strip length procurement",False,
          "Modeled at manufacturer-listed 420 × 100 × 60 mm. Other listings disagree. Confirm hard body length, lug locations and cord exit orientation before purchasing.",True)
    check("Physical and operating validation",False,
          "Confirm standoff holes and intake/antenna coordinates, port tooling, cable strain and radii, temperatures, filter restriction, RF performance, simultaneous accidental activation, bonding and electrical integration.",True)

    lines = ["# Mechanical validation","","PASS means the stated modeled check passed. REVIEW identifies a procurement or physical test. "
             "Envelope checks use conservative axis-aligned boxes and explicit obstruction sets. "
             "Tray supports, housings, connectors and mating materials may contact intentionally.","",
             "| Result | Check | Finding |","|---|---|---|"]
    lines += [f"| {status} | {title} | {note} |" for status,title,note in report]
    lines += ["","## Packaging studies","",
              "Minimum H × W × D for this orientation and allowances is approximately "
              + " × ".join(str(a) for a in CONFIG["min_geometry_hwd"])+" mm.","",
              "| Candidate | H × W × D (mm) | Volume | Geometric screen |",
              "|---|---:|---:|---|"]
    for name,dims in {**CONFIG["variants_hwd"],"Selected": [H,W,D]}.items():
        deficit = [f"{label} short by {need-have} mm" for label,need,have in
                   zip(("height","width","depth"),CONFIG["min_geometry_hwd"],dims) if have<need]
        vol = dims[0]*dims[1]*dims[2]/1e6
        lines.append(f"| {name} | {' × '.join(str(d) for d in dims)} | {vol:.2f} L | {'; '.join(deficit) if deficit else 'Passes preliminary gross screen'} |")
    output = ROOT/"docs/geometry_validation.md"
    output.write_text("\n".join(lines)+"\n")
    for result in report:
        print(*result,sep=" | ")
    if failed and "--report-only" not in sys.argv:
        raise RuntimeError(f"{len(failed)} modeled checks failed. See {output}")


if __name__ == "__main__":
    main()
