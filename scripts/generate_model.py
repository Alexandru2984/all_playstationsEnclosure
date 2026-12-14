"""Generate the editable model and its presentation scenes with Blender."""
import json
import math
import sys
from itertools import product
from pathlib import Path

import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads((ROOT / "data/enclosure_config.json").read_text())
CATALOG = json.loads((ROOT / "data/hardware_dimensions.json").read_text())
W, D, H = CONFIG["outer_xyz"]
B = CONFIG["body_bottom"]
P = CONFIG["frame_profile"]
T = CONFIG["panel_thickness"]
DIV = CONFIG["divider_x"]
ROOF = CONFIG["tech_roof_z"]
DX, DY, DZ = W - 410, D - 435, H - 570
MATERIALS = {}
COLLECTIONS = {}
ASSET_BOUNDS = {}
SHAPES = {}
COLLISION_PROXIES = {}
FACES = {
    "front": (0, 0, (0, 2, 1)), "rear": (1, D, (0, 2, 1)),
    "left": (0, 0, (1, 2, 0)), "right": (1, W, (1, 2, 0)),
    "top": (1, H, (0, 1, 2)), "bottom": (0, B, (0, 1, 2)),
    "technical roof": (0, ROOF, (0, 1, 2)),
    "power division": (0, DIV, (1, 2, 0)),
}
MODULE_COLLECTIONS = {
    "PS1": "03_PS1", "PS2": "04_PS2", "PS3": "05_PS3", "PS4": "06_PS4",
    "PS5": "07_PS5", "PSP": "08_PSP", "Vita": "09_PS_Vita", "PSTV": "10_PS_TV",
}


def meters(xyz):
    return Vector(tuple(x / 1000 for x in xyz))


def material(name, color, metallic=0, roughness=.5, glow=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = roughness
    if glow:
        shader.inputs["Emission Color"].default_value = (*color, 1)
        shader.inputs["Emission Strength"].default_value = glow
    MATERIALS[name] = mat


def palette():
    material("Graphite", (.024, .028, .035), .32, .43)
    material("Rib", (.015, .018, .024), .42, .39)
    material("Black", (.012, .017, .024), .15, .55)
    material("Vent", (.042, .051, .067), .40, .49)
    material("Frame", (.108, .134, .160), .67, .37)
    material("Tray", (.153, .193, .230), .61, .44)
    material("Steel", (.34, .41, .47), .66, .32)
    material("Fin", (.40, .49, .56), .54, .38)
    material("Copper", (.42, .20, .083), .7, .30)
    material("ABS", (.064, .084, .112), .04, .47)
    material("Gasket", (.024, .031, .046), 0, .87)
    material("PCB", (.032, .139, .102), .10, .45)
    material("PCB blue", (.038, .109, .171), .11, .38)
    material("Gold", (.56, .34, .105), .55, .38)
    material("Rail blue", (.048, .205, .414), .44, .36)
    material("Glass", (.009, .029, .054), .21, .22)
    material("Blue LED", (.068, .39, 1), .05, .26, 2)
    material("Screen ink", (.33, .71, .98), 0, .54, .7)
    material("Ink", (.64, .75, .85), .02, .50, .32)
    material("Dim ink", (.27, .39, .50), .03, .55, .27)
    material("Warm", (.94, .16, .057), 0, .48, .67)
    material("Cold", (.037, .51, .93), 0, .48, .58)
    material("Ground", (.038, .049, .066), .06, .62)
    material("Title", (.76, .86, 1), 0, .55, 1.25)
    material("Caption", (.38, .56, .74), 0, .55, 1.05)


def collection(key):
    if key not in COLLECTIONS:
        if "/" in key:
            parent, name = key.split("/", 1)
            coll = bpy.data.collections.new(name)
            collection(parent).children.link(coll)
        else:
            coll = bpy.data.collections.new(key)
        COLLECTIONS[key] = coll
    return COLLECTIONS[key]


def use(obj, key, mat):
    collection(key).objects.link(obj)
    if mat:
        obj.data.materials.append(MATERIALS[mat])
    return obj


def mesh(name, verts, faces, key, mat, origin=(0, 0, 0)):
    data = bpy.data.meshes.new(name)
    data.from_pydata([meters(v) for v in verts], [], faces)
    data.update()
    obj = use(bpy.data.objects.new(name, data), key, mat)
    obj.location = meters(origin)
    return obj


def bevel(obj, radius):
    if radius:
        mod = obj.modifiers.new("Edge radius", "BEVEL")
        mod.width = radius / 1000
        mod.segments = 2
        normals = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        normals.keep_sharp = True
    return obj


def box_vertices(center, size):
    return [tuple(c + s * n / 2 for c, s, n in zip(center, size, corner))
            for corner in [(-1,-1,-1), (1,-1,-1), (1,1,-1), (-1,1,-1),
                           (-1,-1,1), (1,-1,1), (1,1,1), (-1,1,1)]]


BOX_FACES = [(0,3,2,1), (4,5,6,7), (0,1,5,4), (1,2,6,5), (2,3,7,6), (3,0,4,7)]


def box(name, center, size, key, mat, radius=0, proxy=False):
    obj = bevel(mesh(name, box_vertices((0, 0, 0), size), BOX_FACES, key, mat, center), radius)
    if proxy:
        COLLISION_PROXIES[obj.name] = (center, size)
    return obj


def boxes(name, elements, key, mat, radius=0):
    """Make repeated slats editable as a single mesh with disconnected islands."""
    verts, faces = [], []
    origin = elements[0][0]
    for center, size in elements:
        faces.extend(tuple(i + len(verts) for i in face) for face in BOX_FACES)
        verts.extend(box_vertices([x - y for x, y in zip(center, origin)], size))
    return bevel(mesh(name, verts, faces, key, mat, origin), radius)


def oriented(u, v, t, axes):
    point = [0, 0, 0]
    for i, val in zip(axes, (u, v, t)):
        point[i] = val
    return tuple(point)


def prism(name, outline, depths, axes, key, mat, center=(0, 0, 0), radius=0):
    length = len(outline)
    verts = [oriented(u, v, t, axes) for t in depths for u, v in outline]
    faces = [tuple(reversed(range(length))), tuple(range(length, 2 * length))]
    faces += [(i, (i+1) % length, (i+1) % length + length, i+length) for i in range(length)]
    if axes in [(0, 2, 1), (2, 1, 0), (1, 0, 2)]:
        faces = [face[::-1] for face in faces]
    return bevel(mesh(name, verts, faces, key, mat, center), radius)


def disk(name, center, diameter, length, axis, key, mat, sides=32):
    axes = [(1, 2, 0), (2, 0, 1), (0, 1, 2)][axis]
    outline = [(diameter / 2 * math.cos(2 * math.pi * i / sides),
                diameter / 2 * math.sin(2 * math.pi * i / sides)) for i in range(sides)]
    return prism(name, outline, [-length/2, length/2], axes, key, mat, center, .3)


def ring(name, center, outside, inside, depth, axis, key, mat, square=False):
    axes = [(1, 2, 0), (2, 0, 1), (0, 1, 2)][axis]
    n = 48
    verts = []
    for z, dia, outer in [(-depth/2, outside, True), (-depth/2, inside, False),
                           (depth/2, outside, True), (depth/2, inside, False)]:
        for i in range(n):
            angle = 2 * math.pi * i / n
            c, s = math.cos(angle), math.sin(angle)
            r = dia / 2 / (max(abs(c), abs(s)) if square and outer else 1)
            verts.append(oriented(r*c, r*s, z, axes))
    faces = []
    for i in range(n):
        j = (i+1) % n
        faces.extend([(j,i,n+i,n+j), (i,j,2*n+j,2*n+i),
                      (2*n+i,2*n+j,3*n+j,3*n+i), (n+i,3*n+i,3*n+j,n+j)])
    return bevel(mesh(name, verts, faces, key, mat, center), .35)


def cable(name, points, radius, key, mat, smooth=True):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.bevel_depth = radius / 1000
    data.bevel_resolution = 2
    data.resolution_u = 8
    data.use_fill_caps = True
    if smooth:
        segment = data.splines.new("BEZIER")
        segment.bezier_points.add(len(points)-1)
        for node, position in zip(segment.bezier_points, points):
            node.co = meters(position)
            node.handle_left_type = node.handle_right_type = "AUTO"
    else:
        segment = data.splines.new("POLY")
        segment.points.add(len(points)-1)
        for node, position in zip(segment.points, points):
            node.co = (*meters(position), 1)
    return use(bpy.data.objects.new(name, data), key, mat)


def text(name, value, point, size, key, mat="Ink", facing="front", align="LEFT"):
    data = bpy.data.curves.new(name, "FONT")
    data.body = value
    data.size = size / 1000
    data.align_x = align
    data.space_line = 1.16
    obj = use(bpy.data.objects.new(name, data), key, mat)
    obj.location = meters(point)
    if facing == "front":
        obj.rotation_euler = (math.pi/2, 0, 0)
    elif facing == "rear":
        obj.rotation_euler = (math.pi/2, 0, math.pi)
    elif facing == "right":
        obj.rotation_euler = (math.pi/2, 0, math.pi/2)
    elif facing == "left":
        obj.rotation_euler = (math.pi/2, 0, -math.pi/2)
    return obj


def surface(face, u, v, inset=0):
    side, plane, axes = FACES[face]
    return oriented(u, v, plane + inset * (1 if side == 0 else -1), axes)


def plate_box(name, face, rect, inset, thickness, key, mat, radius=0):
    a, b, c, d = rect
    size = oriented(b-a, d-c, thickness, FACES[face][2])
    return box(name, surface(face, (a+b)/2, (c+d)/2, inset), size, key, mat, radius)


def sheet(name, face, rect, holes, key, mat="Graphite", inset=None):
    """Construct a sheet with watertight rectangular apertures and independent origin."""
    a, b, c, d = rect
    us = sorted({a, b, *(max(a, min(b, x)) for h in holes for x in h[:2])})
    vs = sorted({c, d, *(max(c, min(d, z)) for h in holes for z in h[2:])})
    cells = set()
    for i in range(len(us)-1):
        for j in range(len(vs)-1):
            u, v = (us[i]+us[i+1])/2, (vs[j]+vs[j+1])/2
            if not any(x1 < u < x2 and z1 < v < z2 for x1,x2,z1,z2 in holes):
                cells.add((i, j))
    inset = T/2 if inset is None else inset
    skin = [inset-T/2, inset+T/2]
    axes = FACES[face][2]
    reverse = (axes == (0, 2, 1)) != bool(FACES[face][0])
    verts, faces, indices = [], [], {}
    origin = surface(face, (a+b)/2, (c+d)/2, inset)

    def index(node):
        if node not in indices:
            i, j, k = node
            indices[node] = len(verts)
            verts.append(tuple(x-y for x, y in zip(surface(face, us[i], vs[j], skin[k]), origin)))
        return indices[node]

    for i, j in sorted(cells):
        quad = [(i,j), (i+1,j), (i+1,j+1), (i,j+1)]
        polygons = [[(*v, 0) for v in reversed(quad)], [(*v, 1) for v in quad]]
        for k, neighbor in enumerate([(i,j-1),(i+1,j),(i,j+1),(i-1,j)]):
            if neighbor not in cells:
                v, w = quad[k], quad[(k+1)%4]
                polygons.append([(*v,0), (*w,0), (*w,1), (*v,1)])
        faces.extend(tuple(index(v) for v in (poly[::-1] if reverse else poly)) for poly in polygons)
    return bevel(mesh(name, verts, faces, key, mat, origin), .4)


def grille(name, face, rect, key, pitch=9, filtered=False, vertical=False, inset=3):
    a,b,c,d = rect
    ribs = []
    axes = FACES[face][2]
    if vertical:
        for u in range(math.ceil(a+pitch), math.floor(b), pitch):
            ribs.append((surface(face,u,(c+d)/2,inset), oriented(2.1,d-c,3.8,axes)))
    else:
        for v in range(math.ceil(c+pitch), math.floor(d), pitch):
            ribs.append((surface(face,(a+b)/2,v,inset), oriented(b-a,2.1,3.8,axes)))
    if ribs:
        boxes(name + " · punched louver grille", ribs, key, "Vent", .55)
    if filtered:
        filter_depth = inset + 4
        fine = [(surface(face,u,(c+d)/2,filter_depth), oriented(.45,d-c,1.3,axes))
                for u in range(math.ceil(a+3), math.floor(b), 4)]
        fine += [(surface(face,(a+b)/2,v,filter_depth), oriented(b-a,.45,1.3,axes))
                 for v in range(math.ceil(c+3), math.floor(d), 4)]
        boxes(name + " · replaceable filter media", fine, key, "Vent")
    for i, rim in enumerate([(a-2,a,c-2,d+2),(b,b+2,c-2,d+2),(a,b,c-2,c),(a,b,d,d+2)],1):
        plate_box(f"{name} · cassette rim {i}", face, rim, inset, 3, key, "Rib", .3)


def screws(side, points, key):
    axis = FACES[side][2][-1]
    for i,(u,v) in enumerate(points,1):
        disk(f"{side} captive screw {i}", surface(side,u,v,.58), 5, 1.1, axis, key, "Steel", 12)


def extrusion(name, center, axis, length):
    """Simplified four-slot profile for fabrication layout."""
    h = P / 2
    corner = [(h,-h), (h,-2.5), (h-2.0,-2.5), (h-2.0,-4), (h-5,-4),
              (h-5,4), (h-2,4), (h-2,2.5), (h,2.5)]
    outline = []
    for _ in range(4):
        outline.extend(corner)
        corner = [(-y, x) for x,y in corner]
    obj = prism(name, outline, [-length/2,length/2], [(1,2,0),(2,0,1),(0,1,2)][axis],
                "02_Structural_Frame/Extrusions", "Frame", center, .22)
    outer = [P,P,P]
    outer[axis] = length
    COLLISION_PROXIES[obj.name] = (center, outer)


def frame():
    side = P/2+3
    xs, ys, zs = (side,W-side), (side,D-side), (B+side,H-side)
    for x,y in product(xs,ys):
        extrusion("2020 vertical upright", (x,y,(zs[0]+zs[1])/2), 2, zs[1]-zs[0]-P)
    for y,z in product(ys,zs):
        extrusion("2020 front or rear crossmember", (W/2,y,z), 0, W-2*side)
    for x,z in product(xs,zs):
        extrusion("2020 side rail", (x,D/2,z), 1, D-2*side-P)
    for x,y in product((30,W-30),(33,D-33)):
        disk("Vibration isolating foot", (x,y,B/2), 48, B, 2, "01_Enclosure/Bottom and feet", "Black")
    for x,y,z in product((30,W-30),(32,D-32),(B+24,H-24)):
        box("Gusset foot angle", (x,y,z), (15,18,3), "02_Structural_Frame/Fasteners", "Steel", .6)
        box("Gusset vertical leg", (x-6,y,z+6), (3,18,13), "02_Structural_Frame/Fasteners", "Steel", .5)
        disk("M5 socket screw", (x+2,y,z+2), 6.5, 2, 2, "02_Structural_Frame/Fasteners", "Black", 12)


def shell():
    group = "01_Enclosure/"
    left, right = group+"Left service skin", group+"Right service skin"
    front, rear = group+"Front fascia", group+"Rear panels"
    end = W-4
    left_intake = (78, 273, 153, 525+DZ)
    left_rf = (29, 73, 351, 548+DZ)
    left_tech = (22, D-22, 24, ROOF-3)
    sheet("Left removable intake panel", "left", (4,D-4,24,H-4), [left_intake,left_rf,left_tech], left)
    grille("PS5 full-height intake", "left", left_intake, left, filtered=True)
    grille("Power bay side service grille", "left", left_tech, left, pitch=10)
    plate_box("PS5 left RF strip · unbacked ABS", "left", left_rf, 1, 2, left, "ABS", .5)
    screws("left", [(13,48),(D-13,48),(13,H-14),(D-13,H-14),(D-13,278)], left)

    right_inputs = [(52, 330, 263, 514+DZ), (53,335,151,239)]
    right_rf = (35, 327, 520+DZ, H-25)
    router_rf = (285+DY, D-27, 38, 81)
    right_tech = (48,268+DY,36,116)
    sheet("Right removable service panel", "right", (4,D-4,38,H-4),
          [*right_inputs,right_rf,router_rf,right_tech], right)
    for i,r in enumerate(right_inputs,1):
        grille(f"Right cool-air intake {i}", "right", r, right, filtered=True)
    grille("Low-voltage bay inlet", "right", right_tech, right, pitch=10)
    plate_box("Right upper RF strip · unbacked ABS", "right", right_rf, 1, 2, right, "ABS", .5)
    plate_box("Router RF insert · unbacked PC", "right", router_rf, 1, 2, right, "ABS", .5)
    screws("right", [(13,48),(D-13,48),(13,H-14),(D-13,H-14),(D-13,278)], right)
    for side in ["left","right"]:
        plate_box(side.title()+" base band", side, (4,D-4,B,24 if side=="left" else 37), 1, 2, group+"Bottom and feet", "Rib", .6)

    # The upper fascia uses a polymer radio window in front of the handheld cassettes.
    front_rf = (22,188,148,535+DZ)
    front_vents = [(211+DX,end-22,z,z+20) for z in (163,200,263,301,338,465,497)]
    ps4_rf = (212+DX,267+DX,519,547+DZ)
    controls = (217+DX,397+DX,371,455)
    usb_bay = (228+DX,380+DX,76,108)
    power_hatch = (26,176,32,118)
    sheet("Front fascia sheet with windows", "front", (4,end,B,H-4),
          [front_rf, ps4_rf, controls, usb_bay, power_hatch, *front_vents], front, inset=3.55)
    door = group+"Front RF and handheld service door"
    plate_box("Removable front polymer cassette door", "front", front_rf, 4, 2, door, "ABS", .75)
    plate_box("PS4 front RF insert · unbacked ABS", "front", ps4_rf, 4, 2, front, "ABS", .5)
    for r in front_vents:
        grille("Right make-up air", "front", r, front, pitch=9, inset=7)
    for i,z in enumerate(range(151,int(H)-35,19),1):
        a,b = (23,185) if z < 531 else (14,W-14)
        plate_box(f"Continuous horizontal rib {i:02}", "front", (a,b,z,z+3.4), 1.15, 2, door, "Rib", .65)
        if z < 530 and not any(l-3<z<u+2 for _,_,l,u in [controls,ps4_rf,*front_vents]):
            plate_box(f"Right fascia rib {i:02}", "front", (196+DX,W-13,z,z+3.4), 1.15, 2, front, "Rib", .65)
    for u in (11, 19, 184, 197):
        plate_box("Vertical fascia edge rib", "front", (u,u+3.1,140,H-44), 1.25, 2.4, front, "Rib", .65)
    plate_box("Vertical blue status light pipe", "front", (191,192.65,144,H-46), .75, 1.4, front, "Blue LED", .42)
    plate_box("Power access hatch / intended finger access", "front", power_hatch, 4, 2.8,
              group+"Power access hatch", "Rib", .8)
    text("Power hatch engraving", "POWER BAY", (101,2.45,62), 6, group+"Power access hatch", "Dim ink", align="CENTER")

    ps5_exhaust = (43,160,262,537+DZ)
    ps5_io = (44,160,163,254)
    ps4_exhaust = (213+DX,264+DX,280,530+DZ)
    ps3_exhaust = (285+DX,369+DX,276,539+DZ)
    tech_vent = (142,181,35,111)
    aux_vent = (193+DX,251+DX,37,106)
    io_cut = (264+DX,385+DX,47,123)
    cord_cut = (46,127,39,69)
    legacy_vent = (215+DX,362+DX,150,233)
    sheet("Rear removable bulkhead", "rear", (4,end,B,H-4),
          [ps5_exhaust,ps5_io,ps4_exhaust,ps3_exhaust,tech_vent,aux_vent,io_cut,cord_cut,legacy_vent], rear)
    for label, rect, pitch in [("PS5 straight exhaust", ps5_exhaust, 10), ("PS4 exhaust", ps4_exhaust, 8),
                               ("PS3 exhaust", ps3_exhaust, 8), ("Power bay outlet", tech_vent, 9),
                               ("Low-voltage outlet", aux_vent, 9), ("Legacy outlet",legacy_vent,11)]:
        grille(label, "rear", rect, rear, pitch=pitch, vertical=label=="Legacy outlet")
    p5plate = (43,161,162,255)
    sheet("PS5 open connector tunnel trim", "rear", p5plate, [(53,151,170,237)], rear, mat="Rib")
    ext_y = D+.20
    text("Dedicated output engraving", "HDMI OUT 2  /  PS5", (154,ext_y,243), 7, rear, facing="rear")
    text("PS5 exhaust engraving", "PS5 EXHAUST", (156,ext_y,545+DZ), 7, rear, facing="rear")
    text("PS3 rear label", "PS3", (364+DX,ext_y,547+DZ), 6.5, rear, facing="rear")
    text("PS4 rear label", "PS4", (261+DX,ext_y,547+DZ), 6.5, rear, facing="rear")
    sheet("Split factory-cord gland plate", "rear", (44,130,38,70), [(68,91,46,61)], rear, mat="Rib")
    for z in (45,62):
        plate_box("Split cord gland rubber", "rear", (67,92,z-2,z+2), 1.55, 3, rear, "Gasket", .5)
    text("Cord exit engraving", "AC CORD", (118,ext_y,78), 7, rear, facing="rear")
    screws("rear",[(13,28),(W-13,28),(13,H-15),(W-13,H-15),(173,153),(376+DX,153)], rear)

    roof, base = group+"Top cover", group+"Bottom and feet"
    top_vent = (234+DX,W-30,44,166)
    ps5_center, ps5_size = ASSET_BOUNDS["PS5"]
    ps5_front = ps5_center[1]-ps5_size[1]/2
    top_rf = (47,150,32,max(102,ps5_front+37))
    sheet("Top panel", "top", (0,W,0,D), [top_vent,top_rf], roof)
    grille("PS3 and PS4 top make-up opening", "top", top_vent, roof, pitch=10, filtered=True)
    plate_box("PS5 upper ABS window", "top", top_rf, 1, 2, roof, "ABS", .5)
    SHAPES["PS5 RF panel openings"] = {"upper": top_rf, "front": front_rf}
    for z in (20, 33, 190, 202):
        plate_box("Top pressed bead", "top", (14,W-14,z,z+2), .6, 1.2, roof, "Rib", .4)
    sheet("Bottom plate", "bottom", (0,W,0,D), [], base)

    front_electronics(controls, usb_bay)
    rear_electronics(io_cut)
    SHAPES["side openings"] = {
        "PS5 side extraction": [4+P, D-4-P,B+P,H-P],
        "right console extraction": [4+P,D-4-P,B+P,H-P],
        "portable forward extraction": list(front_rf),
        "power strip side extraction": list(left_tech),
    }


def port(name, face, u, z, width, height, key, inset=.7):
    u0,u1,v0,v1 = u-width/2,u+width/2,z-height/2,z+height/2
    border = 1.15
    for part, rect in [
        ("upper shell", (u0,u1,v1-border,v1)),
        ("lower shell", (u0,u1,v0,v0+border)),
        ("left shell", (u0,u0+border,v0+border,v1-border)),
        ("right shell", (u1-border,u1,v0+border,v1-border)),
    ]:
        plate_box(f"{name} · {part}",face,rect,inset+.2,1.35,key,"Steel",.22)
    plate_box(name+" · recessed insulator",face,
              (u0+border,u1-border,v0+border,v1-border),inset+1.6,.7,key,"Black",.15)
    if "USB" in name:
        plate_box(name+" · tongue",face,(u0+2.6,u1-2.6,z-.45,z+.45),inset+.8,.55,key,"Rail blue",.12)



def front_electronics(rect, usb):
    front = "01_Enclosure/Front controls"
    a,b,c,d = rect
    face = "front"
    x = DX
    plate_box("Status panel aluminum bezel",face,rect,3.8,3,front,"Rib",1.3)
    plate_box("Status display enclosure",face,(a+5,a+122,c+10,d-10),9,12,front,"Black",2.0)
    plate_box("TFT protective smoked glass",face,(a+7,a+120,c+12,d-12),.9,1.4,front,"Glass",1.1)
    text("Display name", "SYSTEM STATUS", (a+14,.12,d-25), 6.5, front, "Screen ink")
    text("Display sample states", "PS1  --    PS2  --\nPS3  --    PS4  --\nPS5  54 C  PSP  --\nVITA --    PSTV --", (a+14,.12,d-37), 5.1, front, "Screen ink")
    text("Display mock readout marker","DEMO", (a+94,.12,c+17), 4.1, front, "Dim ink")
    button_u = b-28
    disk("Main control button", (button_u,1.75,d-25), 24, 3, 1, front, "Frame", 48)
    ring("Main control status ring", (button_u,.25,d-25),17,14, .45,1,front,"Blue LED")
    text("Control marking", "SELECT", (button_u,.22,d-45), 5.3, front, align="CENTER")
    plate_box("IR receiver lens",face,(button_u-8,button_u+8,c+12,c+19),1.2,2,front,"Glass",.6)
    box("IR receiver body",(button_u,7,c+15),(13,8,7),front,"Black",1)
    text("IR marking", "IR", (button_u,.22,c+3), 4.9, front, align="CENTER")

    a,b,c,d = usb
    bay = "14_USB/Front port plate"
    plate_box("Recessed USB compartment",face,usb,13,3,bay,"Black",1.2)
    for i,u in enumerate([a+22,a+48,a+74],1):
        port(f"Front USB A {i}",face,u,c+15,14,6,bay,inset=10)
    port("Optional PS5 USB C extension",face,a+105,c+15,10,4,bay,inset=10)
    port("Independent USB charging port",face,a+132,c+15,14,6,bay,inset=10)
    flap = "01_Enclosure/USB flap"
    plate_box("USB service flap",face,usb,4,2.5,flap,"Rib",.9)
    text("USB flap engraving","USB ACCESS",((a+b)/2,2.55,c+11),6.5,flap,"Ink",align="CENTER")
    for offset in (17, b-a-17):
        disk("USB flap hinge barrel",(a+offset,4,c+2), 4, 15,0,flap,"Frame",16)
    text("Enclosure wordmark","PLAYSTATION", (21,2.35,H-24), 11, "01_Enclosure/Front fascia")
    text("Enclosure subtitle","ALL-IN-ONE", (22,2.35,H-37), 5.6, "01_Enclosure/Front fascia","Dim ink")


def rear_electronics(rect):
    a,b,c,d = rect
    key = "01_Enclosure/Rear I-O plate"
    holes = [(a+7,a+29,83,98),(a+42,a+62,83,99),(a+76,a+94,82,99)]
    sheet("Replaceable low voltage rear I-O plate", "rear", rect, holes, key, "Rib")
    for name,u,w,h in [("HDMI OUT 1",a+18,17,7),("RJ45 uplink",a+52,17,15),("USB service",a+85,14,7)]:
        port(name,"rear",u,91,w,h,key)
        engraving = {"HDMI OUT 1":"HDMI 1", "RJ45 uplink":"UPLINK", "USB service":"USB"}
        text(name+" engraving",engraving[name],(u,D+.20,107),6,key,facing="rear",align="CENTER")
    text("Rear I-O faceplate subtext","SHARED OUTPUT", (b-15,D+.20,65), 6.1, key,"Dim ink",facing="rear")
    screws("rear",[(a+4,c+7),(b-4,c+7),(a+4,d-7),(b-4,d-7)],key)


def selected_hardware():
    for name, rec in CATALOG["hardware"].items():
        mount = CONFIG["modules"][name]
        revision = mount.get("revision", rec["baseline"])
        alternate = rec["alternatives"][revision]
        size = mount.get("layout_xyz", alternate.get("layout_xyz", rec["layout_xyz"]))
        x,y = mount["center_xy"]
        if name in {"PS1","PS2","PS3","PS4"}:
            x += DX
        if name in {"PS3","PS4","PS5"}:
            y += DY
        z = mount["bottom_z"] + size[2]/2
        ASSET_BOUNDS[name] = ((x,y,z), size)
        group = MODULE_COLLECTIONS[name]
        coll = collection(group)
        coll["Revision"] = revision
        coll["Envelope XYZ mm"] = size
        coll["Envelope classification"] = mount.get("confidence",
            alternate.get("layout_confidence",rec["confidence"]))
        coll["Dimensions method"] = rec["method"]
        coll["First reference"] = rec["sources"][0]


def inside(name, label, relative, fraction, key, mat, radius=0):
    center, size = ASSET_BOUNDS[name]
    return box(label, [x + a*d for x,a,d in zip(center,relative,size)],
               [a*d for a,d in zip(fraction,size)], key,mat,radius)


def fan(name, center, size, thickness, axis, key, square=False):
    inner = size * (.91 if square else .95)
    ring(name+" · housing", center, size, inner, thickness, axis, key, "Rib", square)
    disk(name+" · rotor hub", center, size*.34, thickness*.66, axis, key, "Frame", 36)
    axes = [(1,2,0),(2,0,1),(0,1,2)][axis]
    for i in range(13 if not square else 7):
        a = i * 2 * math.pi / (13 if not square else 7)
        outline = []
        for ratio, offset in [(.15,-.24),(.40,-.36),(.44,-.16),(.38,.01),(.17,.18)]:
            outline.append((size*ratio*math.cos(a+offset), size*ratio*math.sin(a+offset)))
        prism(name+" · rotor blade", outline, [-thickness*.25,thickness*.25], axes, key, "Vent", center, .3)
    if square:
        for u,v in product((-52.5,52.5),repeat=2):
            pos = [a+b for a,b in zip(center, oriented(u,v,-thickness/2, axes))]
            disk(name+" · mounting screw",pos,5,2,axis,key,"Steel",12)


def fin_stack(name, center, dim, n, key, axis=2):
    elements = []
    step = dim[axis]/n
    for i in range(n):
        pos, size = list(center), list(dim)
        pos[axis] += (i+.5-n/2)*step
        size[axis] = .52 * step
        elements.append((pos,size))
    boxes(name,elements,key,"Fin",.24)


def optical_drive(name, relative, scale, key):
    inside(name, name+" original optical drive shell",relative,scale,key,"Frame",2.0)
    inside(name, name+" drive stamped motor dome",
           [relative[0]+scale[0]*.5,relative[1],relative[2]],
           [.025,scale[1]*.70,scale[2]*.74],key,"Steel",1)


def ps5():
    name = "PS5"
    key = MODULE_COLLECTIONS[name]
    center, size = ASSET_BOUNDS[name]
    x,y,z = center
    wx,dp,ht = size
    front, rear, bottom, top = y-dp/2,y+dp/2,z-ht/2,z+ht/2
    fan_params = CATALOG["hardware"][name]["fan"]
    mount = CONFIG["modules"][name]
    fy, fz = mount.get("fan_from_front_bottom",fan_params["center_from_front_and_bottom"])
    f = (x,front+fy,bottom+min(fz,ht-72))
    fan_diameter, fan_depth = mount.get("fan_size", [fan_params["diameter"],fan_params["thickness"]])
    # The silhouette steps around the forward fan, lower PSU and drive bulge.
    outline = [(-.42*dp,-.47*ht),(.43*dp,-.47*ht),(.49*dp,-.34*ht),
               (.49*dp,.46*ht),(.29*dp,.49*ht),(.06*dp,.37*ht),
               (.015*dp,.075*ht),(-.39*dp,.078*ht),(-.48*dp,-.06*ht)]
    inside(name,"PS5 lower stamped chassis",(.24,-.05,-.27),(.40,.81,.41),key,"Tray",2)
    prism("PS5 original EMI carrier · simplified",outline,[-2.2,0],(1,2,0),key,
          "Steel",(x+wx*.11,y,z),.5)
    prism("PS5 motherboard outline",[(u*.94,v*.93) for u,v in outline],
          [0,2.4],(1,2,0),key,"PCB", (x+wx*.12,y,z),.4)
    fan("PS5 original dual-sided centrifugal fan", f, fan_diameter, fan_depth, 0, key)
    inside(name,"PS5 top plenum trim",(.02,.07,.456),(.66,.38,.032),key,"Frame",1.3)
    for side in (-1,1):
        inside(name,"PS5 rear guide side rail",(side*.415,.47,.14),(.067,.044,.66),key,"Frame",.65)
    for position in (-.22,.47):
        inside(name,"PS5 rear guide cross brace",(0,.47,position),(.86,.053,.019),key,"Frame",.65)
    inside(name,"PS5 leading original intake guide",(.015,-.447,.05),(.58,.065,.30),key,"Frame",1.0)
    inside(name,"PS5 sealed liquid metal interface indicator",(-.185,.08,-.06),(.052,.13,.106),key,"Copper",1)
    fin_stack("PS5 upper rear heatsink fin bank",(x-wx*.24,y+dp*.29,z+ht*.215),(wx*.35,dp*.31,ht*.27),27,key)
    fin_stack("PS5 central heatsink fin bank",(x-wx*.25,y+dp*.07,z-ht*.037),(wx*.38,dp*.56,ht*.19),22,key)
    for i in range(5):
        cable(f"PS5 original heatsink heat pipe {i+1}",
              [(x-wx*.43,y-dp*.20,z-ht*.11+i*5),
               (x-wx*.44,y+dp*.07,z-ht*.14+i*6),
               (x-wx*.40,y+dp*.32,z-ht*.045+i*7),
               (x-wx*.37,y+dp*.35,z+ht*.26+i*4)],2.3,key,"Copper")
    boot = [(-.24*dp,-.46*ht),(.44*dp,-.46*ht),(.45*dp,-.205*ht),
            (.20*dp,-.205*ht),(.12*dp,-.315*ht),(-.24*dp,-.32*ht)]
    prism("PS5 original enclosed boot-profile PSU",boot,[-wx*.42,-wx*.11],(1,2,0),key,"Black",center,2)
    inside(name,"PS5 internal PSU ventilation channel",(-.30,.359,-.24),(.31,.185,.049),key,"Vent",.65)
    if "digital" not in collection(key)["Revision"].lower() and "as shipped" not in collection(key)["Revision"]:
        optical_drive(name,(.32,-.22,-.28),(.23,.48,.28),key)
    # Native connectors sit at the inside face of the un-switched rear service aperture.
    io_base = bottom + 32
    for i,(label,w,h) in enumerate([("AC",20,10),("HDMI 2.1",14,5),("LAN",16,13),("USB 3",14,6)]):
        pos_z = io_base + i*13
        box("PS5 native "+label+" shell",(x+1,rear-.5,pos_z),(w,2.8,h),key,"Steel",.55)
        box("PS5 native "+label+" opening",(x+1,rear+1,pos_z),(w-2,.65,h-1.6),key,"Black",.35)
    box("PS5 original button board allowance",(x+wx*.22,front+4,bottom+69),(20,5,33),key,"PCB",.6)
    for y0 in (front+20,rear-19):
        for x0 in (x-wx*.32,x+wx*.32):
            box("PS5 saddle · isolated bearing pad",(x0,y0,bottom-3),(23,19,6),
                key+"/Side-load cradle","Gasket",1.1)
    for y0 in (front+20,rear-19):
        box("PS5 lifting rail",(x,y0,bottom-7),(wx+21,24,3),key+"/Side-load cradle","Rail blue",.6)
    box("PS5 latch bracket",(x+wx/2+6,front+20,bottom+4),(9,20,20),key+"/Side-load cradle","Tray",.8)
    text("PS5 module marking","PS5  /  ORIGINAL COOLING",(x-wx*.46,front+12,bottom+81),9,key,"Ink",facing="left")

    cold = CONFIG["clearance_mm"]
    for side, sign, width in [("left",-1,cold["ps5_left_intake"]),("right",1,cold["ps5_right_intake"])]:
        void(f"PS5 {side} fan intake",(x+sign*(wx+width)/2,f[1],f[2]),
             (width,fan_diameter,fan_diameter),"inlet", blockers=["PSP","Vita","PSTV","PS3","PS4"])
    void("PS5 wraparound cold plenum",(x,(53+front)/2,z+ht*.24),(wx+65,front-53,ht*.36),
         "inlet",blockers=["PSP","Vita","PSTV"])
    void("PS5 rear straight exhaust",(x,(rear+D-3)/2,(262+min(537+DZ,top))/2),
         (min(103,wx),D-3-rear,min(537+DZ,top)-262),"outlet",blockers=["PS1","PS2","PS3","PS4","router"])
    void("PS5 direct HDMI body and grip",(x+1,(D+rear)/2,io_base+13),
         (32,D-rear,17),"connector",blockers=["PS3","PS4","router"])
    void("PS5 rear original AC plug body",(x+1,(D+rear)/2,io_base),
         (34,D-rear,12),"connector",blockers=["PS3","PS4","router"])
    void("PS5 native Ethernet and USB reach",(x+1,(D+rear)/2,io_base+32),
         (29,D-rear,23),"connector",blockers=["PS3","PS4","router"])


def big_console(name):
    key = MODULE_COLLECTIONS[name]
    center, (w,d,h) = ASSET_BOUNDS[name]
    x,y,z = center
    front,rear,bottom,top = y-d/2,y+d/2,z-h/2,z+h/2
    is_ps3 = name == "PS3"
    inside(name,name+" original tray and shield plane",(-.25,.04,0),(.14,.92,.95),key,"Steel",1.25)
    inside(name,name+" motherboard envelope",(-.14,.04,-.015),(.04,.86,.88),key,"PCB",.65)
    for side in (-1,1):
        inside(name,name+" stamped rear carrier side rail",(side*.415,.462,.02),(.095,.071,.91),key,"Tray",.72)
        inside(name,name+" original air guide flange",(.205,.035,.445*side),(.49,.81,.046),key,"Frame",.85)
    for level in (-.39,.462):
        inside(name,name+" rear guide transverse lip",(0,.47,level),(.90,.057,.032),key,"Frame",.64)
    inside(name,name+" original fan-to-heatsink baffle",(.17,.065,.037),(.51,.68,.054),key,"Black",.8)
    outside = x+w/2
    dim = 86 if is_ps3 else 82
    fan(name+" internal centrifugal blower, position estimated",
        (outside-9,y-d*.19,z+h*.22),dim,14,0,key)
    fin_stack(name+" original heatsink envelope",
              (outside-5,y+d*.26,z+h*.216),(9,d*.28,h*.26),19,key)
    inside(name,name+" complete original PSU enclosure",(.29,.25,-.252),(.45,.44,.37),key,"Black",1.45)
    optical_drive(name,(.32,-.235,-.19),(.30,.39,.39),key)
    inside(name,name+" original power button board",(.30,-.46,-.24),(.44,.050,.15),key,"PCB",.5)
    inside(name,name+" rear connector access strip",(.17,.48,-.27),(.48,.047,.31),key,"Black",.6)
    for i,pname in enumerate(["HDMI","Ethernet","AC"]):
        box(name+" "+pname+" native plug face",(x+.15*w,rear-1,bottom+28+17*i),(15,2,8),key,"Steel",.4)
    if is_ps3:
        inside(name,"PS3 optical logic retention envelope",(.355,-.22,-.39),(.19,.21,.08),key,"PCB blue",.55)
    tray = key+"/Upright removable sled"
    box(name+" upright lower attachment rail",(x,y,bottom-4),(w+16,d+12,3),tray,"Rail blue",.62)
    for yy in (front+14,rear-14):
        box(name+" captured side angle",(x-w/2-3,yy,bottom+12),(5,30,30),tray,"Tray",.5)
        disk(name+" sled screw",(x-w/2-3,yy,bottom+17),5,5,0,tray,"Steel",12)
    text(name+" tray marking",name+"  /  UPRIGHT",(x+w/2+.1,front+38,bottom+13),9,key,"Ink",facing="right")
    void(name+" cold-side delivery",(outside+10,(front+rear)/2,bottom+h*.66),(20,d*.65,h*.60),
         "inlet",blockers=[other for other in ("PS3","PS4") if other != name])
    void(name+" exhaust transfer",(x,(rear+D-3)/2,bottom+h*.65),
         (w,D-3-rear,h*.61),"outlet",blockers=["PS5", "router"])
    void(name+" rear connectors and turn",(x,(rear+D-4)/2,bottom+46),
         (w,D-4-rear,54),"connector",blockers=["PS5","PS1","PS2","router"])


def board(name, width, depth, components, key):
    center,(w,d,h) = ASSET_BOUNDS[name]
    x,y,z = center
    bottom = z-h/2
    zpcb = bottom+7
    box(name+" removable aluminum board tray",(x,y,bottom-1.5),(w+7,d+8,2),key,"Tray",.6)
    for u,v in product((x-width/2+8,x+width/2-8),(y-depth/2+10,y+depth/2-10)):
        disk(name+" insulating standoff",(u,v,bottom+2.6),7,8,2,key,"ABS",14)
        disk(name+" provisional fastener",(u,v,zpcb+1.6),4.4,2,2,key,"Steel",12)
    box(name+" simplified motherboard",(x,y,zpcb),(width,depth,1.8),key,"PCB",1)
    for label,dx,dy,sx,sy,sz,mat in components:
        box(name+" "+label,(x+dx,y+dy,zpcb+1+sz/2),(sx,sy,sz),key,mat,.55)
    for yy in (y-d/2+9,y+d/2-10):
        box(name+" tray finger engagement",(x+w/2-1,yy,bottom+4),(8,19,8),key,"Rail blue",.64)
    text(name+" board tray marking",name,(x+w/2+3,y-24,bottom+6),9,key,"Ink",facing="right")
    void(name+" underside isolation",(x,y,bottom+2.5),(width-15,depth-15,5),"tray",
         blockers=[other for other in ("PS1","PS2","PS3","PS4") if other != name])
    void(name+" board edge harness",(x,y+d/2+20,z),(w-25,40,h-5),"connector",
         blockers=[other for other in ("PS1","PS2","PS3","PS4") if other != name])


def legacy():
    key = MODULE_COLLECTIONS["PS1"]
    w,d,_ = ASSET_BOUNDS["PS1"][1]
    board("PS1",w-15,d-24,[
        ("major IC", -19,0,26,22,3,"Black"), ("GPU envelope",22,26,29,25,4,"Black"),
        ("shielded original supply allowance",-31,75,63,52,19,"Frame"),
        ("optional ODE and microSD slot",28,-62,43,44,7,"PCB blue"),
        ("controller and card board",0,-103,102,12,12,"Black"),
        ("BlueRetro adapter reserve",-46,-46,35,30,13,"ABS"),
        ("AV Multi and power access",32,99,51,13,9,"Steel"),
    ],key)
    key = MODULE_COLLECTIONS["PS2"]
    w,d,_ = ASSET_BOUNDS["PS2"][1]
    board("PS2",w-14,d-19,[
        ("original heat spreader",20,1,58,65,6,"Fin"),
        ("fan plenum",-32,28,44,55,10,"Frame"),
        ("controller card assembly",7,-94,112,14,13,"Black"),
        ("BlueRetro adapter and storage reserve",-37,-49,48,38,10,"PCB blue"),
        ("AV and network jack envelope",8,96,115,13,13,"Steel"),
        ("internal LV power input",49,35,21,29,6,"Black"),
    ],key)
    (x,y,z),(_,_,h) = ASSET_BOUNDS["PS2"]
    fan("PS2 stock cooling fan allowance",(x-33,y+25,z-h/2+22),42,11,2,key)


def portable(name):
    key = MODULE_COLLECTIONS[name]
    (x,y,z),(w,d,h) = ASSET_BOUNDS[name]
    board_y = y-2
    box(name+" keyed polymer removable cassette",(x,y+d/2-2,z),(w,d*.17,h),key,"ABS",1.15)
    box(name+" simplified original logic board",(x,board_y,z),(w-11,1.7,h-14),key,
        "PCB blue" if name == "Vita" else "PCB",1.2)
    for u,v in product((x-w/2+9,x+w/2-9),(z-h/2+11,z+h/2-11)):
        disk(name+" insulating cassette mount",(u,y+2.6,v),5.2,8,1,key,"Gasket",12)
    for i,zz in enumerate((z-h*.23,z+h*.15,z+h*.29),1):
        box(name+f" major IC envelope {i}",(x+(-1)**i*w*.14,board_y-2.1,zz),
            (w*.27,3,h*.13),key,"Black",.65)
    box(name+" original power and button interface",(x-w*.25,board_y-3,z+h*.38),(w*.23,5,10),key,"Steel",.45)
    box(name+" video / USB / port edge",(x+w*.06,board_y-3,z-h*.395),(w*.64,7,10),key,"Steel",.55)
    title = {"PSTV": "PS TV", "Vita": "PS VITA", "PSP": "PSP"}[name]
    label_y = y-d/2+3
    label_z = z+h/2-9
    box(title+" cassette label rail",(x,label_y,label_z),(w-8,2,14),key,"Black",.6)
    text(title+" cassette label",title,(x,label_y-1.1,label_z-3.5),10,key,"Title",align="CENTER")
    void(name+" front disconnect loop",(x,15,z-h*.31),(w-17,20,24),"connector",blockers=[])


def void(name, center, size, kind, blockers=()):
    obj = box(name,center,size,"19_Clearance_Volumes/"+kind.title(),"Cold" if kind in {"inlet","rf","tray"} else "Warm")
    obj.display_type = "WIRE"
    obj.show_in_front = True
    obj.hide_render = True
    obj["Check kind"] = kind
    obj["Clearance XYZ mm"] = size
    obj["Check against"] = ",".join(blockers)
    obj["Classification"] = "Preliminary designed clearance volume"
    SHAPES[name] = {"center": center, "size": size, "kind": kind, "blockers": blockers}
    return obj


def antennas():
    group = "17_Antennas/"
    x,y,z = ASSET_BOUNDS["PS5"][0]
    _, d,h = ASSET_BOUNDS["PS5"][1]
    front = y-d/2
    antenna_z = z+h/2-7
    parts = [
        ("PS5 upper cable retained radiator A",(x-28,front+3,antenna_z),(29,4,9), "PS5",
         (x-28,front+3,(antenna_z+H)/2),(33,22,H-antenna_z)),
        ("PS5 leading radiator B",(x+29,front-1,z+h*.37),(26,4,13), "PS5",
         (x+29,(front+5)/2,z+h*.37),(32,front-5,15)),
        ("PS4 front strip",(239+DX,70+DY,528),(24,3,7), "PS4", (240+DX,35+DY/2,530),(32,70+DY,15)),
        ("PS3 upper outer radiator",(356+DX,119+DY,531),(3,26,10), "PS3", ((359+W)/2+DX/2,119+DY,533),(W-359-DX,30,15)),
        ("PSP original Wi-Fi edge",(51,32,309),(19,3,12), "PSP", (51,16,309),(25,32,18)),
        ("Vita shoulder Wi-Fi antenna",(56,32,511),(20,2,9), "Vita", (56,16,511),(24,32,16)),
        ("PS TV antenna reserve",(163,30,424),(25,3,8), "PSTV", (163,15,424),(29,30,16)),
        ("Router internal RF region",(363+DX,326+DY,60),(4,24,9), "router", ((368+DX+W)/2,326+DY,60),(W-368-DX,35,17)),
        ("PS1 adapter edge antenna",(358+DX,141,175),(16,7,3), "PS1", (385+DX,141,176),(38,19,12)),
        ("PS2 adapter edge antenna",(355+DX,145,223),(16,7,3), "PS2", (383+DX,145,223),(37,19,12))
    ]
    for label,c,dim,parent,clear_c,clear_size in parts:
        key = group+parent
        box(label,c,dim,key,"Gold",.55)
        blockers = [name for name in ("PS1","PS2","PS3","PS4","PS5","PSP","Vita","PSTV","router") if name != parent]
        void(label+" RF sight volume",clear_c,clear_size,"rf",blockers)


def cooling():
    key = "16_Cooling/"
    zhi = H-22
    # Fixed continuous barrier between the Sony cooling systems.
    box("Sealed PS5 divider · removable sheet",(DIV,(D+16)/2,(ROOF+zhi)/2),
        (2,D-24,zhi-ROOF),key+"Thermal partitions","Tray",.45,proxy=True)
    tech_key = key+"Thermal partitions"
    grommet_key = key+"Cable passage frames"
    roof_rect = (8.5,W-8.5,10.5,D-10.5)
    roof_passages = [
        ("PS5 cord and button harness",(141,172,D-81,D-43)),
        ("Right front control and USB",(366+DX,395+DX,38,64)),
        ("Rear signal and power looms",(353+DX,391+DX,D-62,D-25)),
    ]
    divider_rect = (9,D-9,B,ROOF)
    divider_passages = [("Enclosed adapter pigtails",(99,129,74,99))]
    for label,face,rect,passages in [
        ("Technical bay roof / thermal divider","technical roof",roof_rect,roof_passages),
        ("Power and low-voltage partition","power division",divider_rect,divider_passages),
    ]:
        body = sheet(label,face,rect,[hole for _,hole in passages],tech_key,"Tray",inset=0)
        a,b,c,d = rect
        axes = FACES[face][2]
        COLLISION_PROXIES[body.name] = (surface(face,(a+b)/2,(c+d)/2),oriented(b-a,d-c,T,axes))
        for description,(a,b,c,d) in passages:
            lip = 2
            for i,r in enumerate([(a-2,a+lip,c-2,d+2),(b-lip,b+2,c-2,d+2),
                                  (a+lip,b-lip,c-2,c+lip),(a+lip,b-lip,d-lip,d+2)],1):
                plate_box(description+f" split grommet edge {i}",face,r,0,4,grommet_key,"Gasket",.35)
            SHAPES[description+" net passage"] = [b-a-2*lip,d-c-2*lip]
    for z in (ROOF-1,zhi):
        box("PS5 divider closed-cell perimeter seal",(DIV,D/2,z),(6,D-26,3.8),
            key+"Thermal partitions","Gasket",.35)
    # The hot sides are shaped as short, straight perimeter collars.
    for name,limits in [("PS5",(43,160,262,537+DZ)),("PS4",(204+DX,271+DX,275,533+DZ)),
                        ("PS3",(280+DX,374+DX,270,542+DZ))]:
        (x,y,z),(w,d,h) = ASSET_BOUNDS[name]
        rear = y+d/2
        left,right,lo,hi = limits
        for u in (left,right):
            box(name+" rear collar side",(u,(rear+D-4)/2,(lo+hi)/2),
                (2,D-4-rear,hi-lo),key+"Straight exhaust collars","Frame",.6)
        for v in (lo,hi):
            box(name+" rear collar crosspiece",((left+right)/2,(rear+D-4)/2,v),
                (right-left,D-4-rear,2),key+"Straight exhaust collars","Frame",.6)
    box("PS5 isolated I-O tunnel upper wall",(102,(ASSET_BOUNDS["PS5"][0][1]+130+D-5)/2,256),
        (116,D-5-(ASSET_BOUNDS["PS5"][0][1]+130),2),key+"Straight exhaust collars","Frame",.5)
    fanref = CATALOG["auxiliary"]["aux_fan"]["xyz"]
    for i,(y,z) in enumerate(CONFIG["fans_yz"],1):
        key2 = key+"Auxiliary fans"
        sz = CONFIG.get("fan_size",fanref[0])
        depth = fanref[2]
        fan(f"Right intake fan {i}, size {sz}",(W-9-depth/2,y,z),sz,depth,0,key2,square=True)
        for yy in (y-sz/2-3,y+sz/2+3):
            box("Fan cassette rail",(W-13,yy,z),(7,5,sz+6),key2,"Rail blue",.5)
        void(f"Right fan {i} discharge gap",(W-42.5,y,z),(17,sz-10,sz-10),"inlet",blockers=["PS3","PS4","PS2"])
    void("PS5 outside filter extraction",(-17,164,338),(34,176,348),"service")
    void("Rear wall stand-off / potential recirculation", (W/2,D+51,401),(W-60,101,197),"external")
    void("Rear service space for direct HDMI and unplugging",(109,D+43,213),(108,86,79),"external")


def auxiliary_assets():
    for name,c in CONFIG["auxiliary_centers"].items():
        x,y,z = c
        off_x = 0 if name == "strip" else DX
        off_y = DY/2 if name == "strip" else (DY if name == "router" else 0)
        if name == "strip":
            off_y = 0
        ASSET_BOUNDS[name] = ((x+off_x,y+off_y,z),CATALOG["auxiliary"][name]["xyz"])

    key = "11_Power_Distribution"
    (x,y,z),(w,d,h) = ASSET_BOUNDS["strip"]
    top = z+h/2
    bottom = z-h/2
    box("Enclosed 10-outlet power strip · encapsulated case",(x,y,z-4),(w,d,h-8),key,"Black",4)
    for i, xx in enumerate((x-25,x+25)):
        box(f"Power strip row {i+1} recessed deck",(xx,y,z+h/2-5.5),(45,d-6,9),key,"Frame",2.4)
    plugs = []
    ys = [y-150+75*j for j in range(5)]
    for i,(xx,yy) in enumerate(product((x-25,x+25),ys),1):
        ring(f"Schuko socket {i:02} rim",(xx,yy,top-1.6),40,32,4,2,key,"Gasket")
        disk(f"Schuko socket {i:02} recess",(xx,yy,top-2),31,1,2,key,"Black",24)
        for t in (1,-1):
            disk(f"Socket {i:02} pin aperture",(xx+6.7*t,yy+6.7*t,top-1.4),4.8,1,2,key,"Vent",14)
        if i not in (2,4,6,9):
            zz = top+CATALOG["auxiliary"]["plug"]["xyz"][2]/2
            size = CATALOG["auxiliary"]["plug"]["xyz"]
            box(f"Occupied Schuko cord plug {i:02}",(xx,yy,zz),size,key,"Rib",3.9)
            cable(f"Factory cord tail {i:02}",
                  [(xx,yy+18,top+15),(xx,yy+31,top+15),
                   (xx+(14 if i>5 else -14),yy+35,top+13)],2.3,key,"Black")
            plugs.append({"outlet": i,"center": (xx,yy,zz),"size": size})
    for i,xx in enumerate((x-24,x+24),1):
        box(f"Strip original group switch {i}",(xx,y-d/2+13,top-1),(22,18,4),key,"Rail blue",1.3)
    box("Power strip pull-out base / insulated restraint plate",(x,y,bottom-2),(w+5,d+1,3),key,"Tray",.8)
    for yy in (y-127,y+114):
        for xx in (x-w/2-2,x+w/2+2):
            box("Strip mounting tab",(xx,yy,bottom+1),(9,17,4),key,"Frame",.4)
    adapter_size = CATALOG["auxiliary"]["inline_adapter"]["xyz"]
    adapter_pockets = [
        ("PS2",85,48), ("PSP",177,48), ("Vita",278,48), ("PS TV",363,48),
        ("Router",129,102), ("Auxiliary logic",308,102),
    ]
    SHAPES["Inline adapter bodies"] = {}
    for load,yy,zz in adapter_pockets:
        pos = (160,yy,zz)
        group = key+"/Inline adapter carriers"
        box(load+" original enclosed inline adapter allowance",pos,adapter_size,group,"Black",2)
        box(load+" reusable adapter strap",(pos[0],yy,zz+18),(adapter_size[0]+1,8,2),group,"Rail blue",.4)
        if zz>80:
            box(load+" upper adapter shelf",(pos[0],yy,zz-17),(adapter_size[0]+2,adapter_size[1]+4,2),
                group,"Tray",.45)
        SHAPES["Inline adapter bodies"][load] = (pos,adapter_size)
    cable("Power strip intact factory mains lead",
          [(x,y+d/2-3,56),(x-2,y+d/2+8,54),(x-7,D+1,53),(x-10,D+49,51),
           (x-7,D+80,42),(x+18,D+115,27)],4,key,"Black")
    box("Factory mains plug body",(x+25,D+121,25),(40,30,23),key,"Rib",3.5)
    void("PDU plug vertical release space",(x,y,top+44),(w,d-25,20),"service")
    void("PDU bulky wall wart example",(x-25,ys[0],top+25.5),
         CATALOG["auxiliary"]["plug"]["oversize_wall_wart_xyz"],"optional")
    SHAPES["Schuko seated plugs"] = plugs
    SHAPES["Schuko socket positions"] = [(xx,yy) for xx,yy in product((x-25,x+25),ys)]
    SHAPES["PDU brackets and cradle"] = [(x,y,bottom-2),(w+5,d+1,3)]

    for tier,height,ranges in [
        ("Low-voltage lower removable deck",30, (27,D-30)),
        ("Video removable intermediate deck",82, (26,383)),
    ]:
        a,b = ranges
        box(tier,(290+DX,(a+b)/2,height),(173,b-a,2.2),"12_Video_Distribution/Service decks","Tray",.68)
        for xx in (207+DX,374+DX):
            box(tier+" edge runner",(xx,(a+b)/2,height-3),(7,b-a,4),
                "12_Video_Distribution/Service decks","Rail blue",.42)

    devices = [
        ("analog_switch","Legacy analog A/V switch","12_Video_Distribution","RAIL / AV SELECT",5),
        ("upscaler","Shared retro upscaler","12_Video_Distribution","RETRO UPSCALER",4),
        ("hdmi_switch","Five to eight input HDMI switch","12_Video_Distribution","HDMI SELECT",7),
        ("video_adapters","Analog conversion allowance","12_Video_Distribution","AV ADAPTERS",3),
        ("router","Router / four LAN + uplink","13_Networking","ROUTER",5),
        ("usb_switch","USB one host sharing switch","14_USB","USB SELECT",5),
        ("vita_host","Optional Vita USB video host","12_Video_Distribution/Optional Vita host","VITA USB HOST",3),
        ("esp32","ESP32 development board","15_ESP32_Control","ESP32",2),
        ("isolated_io","Isolated power-button interface","15_ESP32_Control","ISOLATED I/O",5),
        ("fan_control","Fan and temperature terminals","15_ESP32_Control","FANS / SENSORS",4),
    ]
    for asset,label,group,mark,count in devices:
        (x,y,z),(w,d,h) = ASSET_BOUNDS[asset]
        board = group == "15_ESP32_Control"
        box(label,(x,y,z),(w,d,h),"12_Video_Distribution" if asset=="video_adapters" else group,
            "PCB blue" if board else "Rib", .75 if board else 2.2)
        if board:
            box(label+" component bay",(x-6,y,z+h/2-1),(w*.50,d*.67,4),group,"Black",.6)
            for x0,y0 in product((x-w/2+4,x+w/2-4),(y-d/2+4,y+d/2-4)):
                disk(label+" insulating mount",(x0,y0,32),4.5,3.8,2,group,"ABS",12)
        else:
            for i in range(4):
                box(label+" molded top vent",(x+w*.31,y-(i-1.5)*5,z+h/2+.1),(12,1.3,.4),group,"Vent",.17)
        text(label+" ID",mark,(x-w/2+7,y-4,z+h/2+.25),5.5,group)
        for i in range(count):
            u = x + w*((i+1)/(count+1)-.5)
            box(label+f" terminal {i+1}",(u,y+d/2-.5,z+h*.11),(min(12,w/(count+1)-1),3,min(7,h*.46)),
                group,"Gold" if board else "Steel",.48)
        if asset in {"router","usb_switch","hdmi_switch","upscaler","analog_switch"}:
            depth = {"router":31,"usb_switch":18,"hdmi_switch":43,"upscaler":50,"analog_switch":31}[asset]
            void(label+" plug pocket",(x,y+d/2+depth/2,z+.5),(w-14,depth,h-5),
                 "connector",blockers=[a for a,*_ in devices if a!=asset])


def harnesses():
    key = "18_Cables/"
    # Curves represent representative detachable harness runs; install routing is revision dependent.
    rear = ASSET_BOUNDS["PS5"][0][1] + ASSET_BOUNDS["PS5"][1][1]/2
    cable("PS5 original AC cord representative service route",[(103,rear+2,187),(109,D-63,185),
          (145,D-62,168),(156,D-60,ROOF),(157,D-63,ROOF-13),(139,D-67,116),(116,D-80,102)],
          2.8,key+"Power","Black")
    cable("Shared HDMI to replaceable rear plate",[(268+DX,287,100),(250+DX,318,102),
          (261+DX,D-62,105),(282+DX,D-22,97),(282+DX,D-4,91)],2.35,key+"Video","Black")
    cable("Router Ethernet uplink jumper",[(322+DX,390+DY,55),(324+DX,D-25,68),
          (317+DX,D-19,87),(316+DX,D-4,91)],2.2,key+"Network","Rail blue")
    cable("Analog selector to shared upscaler",[(238+DX,93,105),(221+DX,104,108),
          (218+DX,119,108),(231+DX,133,106)],2.1,key+"Video","Rib")
    cable("Upscaler HDMI to shared selector",[(270+DX,195,103),(251+DX,213,101),
          (250+DX,231,103),(268+DX,241,104)],2.05,key+"Video","Rail blue")
    cable("Recessed front USB harness",[(297+DX,14,92),(299+DX,26,81),(312+DX,27,64),
          (313+DX,40,52),(313+DX,63,51)],2.3,key+"USB","Frame")
    cable("Detachable ESP32 display harness",[(342+DX,14,404),(377+DX,44,393),(382+DX,51,282),
          (381+DX,53,132),(377+DX,64,62),(343+DX,96,44),(256+DX,121,42)],1.65,key+"Control","Rail blue")
    cable("PS5 retained coax allowance",[(131,93,497),(141,103,483),(144,95,442),
          (139,90,423),(131,100,402)],.92,key+"Control","Gold")
    cable("PS4 temperature lead allowance",[(245+DX,225+DY,318),(245+DX,186,308),
          (265+DX,96,305),(271+DX,59,255),(272+DX,52,124),(299+DX,109,48)],1.3,key+"Control","Rail blue")
    cable("PS3 rear HDMI, service loop allowance",[(336+DX,360+DY,290),(336+DX,394+DY,289),
          (358+DX,405+DY,254),(372+DX,400+DY,201),(373+DX,395+DY,122),
          (373+DX,359+DY,102),(340+DX,296,104),(335+DX,285,103)],2.2,key+"Video","Rib")
    for z in (164,242,320,398):
        box("Low-voltage removable cable saddle",(382+DX,54,z),(11,12,8),key+"Control","Gasket",.6)
    void("Front control wiring channel",(383+DX,49,270),(18,26,292),"cable",blockers=["PS3","PS4","PS2"])
    void("Rear right low-voltage riser",(373+DX,D-47,181),(19,35,131),"cable",blockers=["PS3","PS4","PS2"])
    void("Rear shared HDMI and Ethernet plug access",(304+DX,D-26,98),(85,48,31),"connector",
         blockers=["router","hdmi_switch","video_adapters"])
    void("Closed-bay AC/low-voltage feed-through layout reserve",(DIV,112,86),(13,24,16),"cable",
         blockers=["strip","analog_switch","esp32"])


def arrow(name, points, mat, radius=2.2):
    key = "20_Airflow_Visualization/Flow paths"
    end, last = Vector(points[-1]), Vector(points[-2])
    delta = (end-last).normalized()
    tip_start = end - delta*18
    cable(name,[*points[:-1],tuple(tip_start)],radius,key,mat)
    outline = [(radius*3.1*math.cos(2*math.pi*i/16),radius*3.1*math.sin(2*math.pi*i/16)) for i in range(16)]
    outline2 = [(x*.06,y*.06) for x,y in outline]
    verts = [(x,y,z) for z,coords in [(-9,outline),(9,outline2)] for x,y in coords]
    faces = [tuple(reversed(range(16))),tuple(range(16,32))]
    faces += [(i,(i+1)%16,(i+1)%16+16,i+16) for i in range(16)]
    tip = mesh(name+" arrowhead",verts,faces,key,mat,tuple(end-delta*9))
    tip.rotation_euler = delta.to_track_quat("Z","Y").to_euler()


def airflow():
    guides = "20_Airflow_Visualization/Zone markers"
    edge = [(DIV,42,ROOF+2),(DIV,42,H-30),(DIV,D-35,H-30),
            (DIV,D-35,ROOF+2),(DIV,42,ROOF+2)]
    cable("PS5 sealed separator boundary",edge,1.05,guides,"Screen ink",smooth=False)
    arrow("Upper right make-up intake",[(W-101,119,H+40),(W-101,119,H+6),
          (W-97,121,H-32),(W-86,136,H-58)],"Cold",2)
    for z in (427,471):
        arrow("PS5 filtered side intake", [(-82,141+DY,z),(-27,141+DY,z),(6,141+DY,z),(50,141+DY,z)],"Cold")
    arrow("PS5 second face via front wraparound",
          [(-77,111+DY,367),(8,86+DY,376),(76,66+DY,405),(164,70+DY,434),(173,101+DY,458),(153,143+DY,463)],"Cold",2)
    for z in (301,367,446):
        arrow("PS5 isolated rear exhaust",[(91,D-104,z),(91,D-47,z),(92,D+14,z),(105,D+80,z+6)],"Warm")
    for i,(y,z) in enumerate(CONFIG["fans_yz"]):
        arrow(f"Right cool intake through 120 mm fan {i+1}",[(W+58,y,z),(W+16,y,z),(W-10,y,z),(W-48,y,z)],"Cold")
    arrow("PS4 fresh air from front and top",[(246+DX,-78,475),(246+DX,25,477),(236+DX,54,477),(227+DX,97,469)],"Cold")
    for x,z,label in [(239+DX,387,"PS4"),(329+DX,459,"PS3")]:
        arrow(label+" separate rear exhaust",[(x,D-100,z),(x,D-52,z),(x,D+15,z),(x,D+72,z+5)],"Warm")
    arrow("Legacy passive inlet",[(W+68,165,204),(W-18,165,204),(W-64,165,204)],"Cold",1.7)
    arrow("Technical bay passive inlet",[(-63,256,61),(3,256,61),(39,256,61)],"Cold",1.7)
    arrow("Technical bay passive outlet",[(158,D-54,67),(159,D+10,67),(163,D+53,72)],"Warm",1.7)


def dimension(face, name, p1, p2, label, extension=13):
    key = "21_Dimensions/"+face.title()
    a,b = Vector(p1),Vector(p2)
    d = (b-a).normalized()
    normal = Vector((-d[1],d[0]))
    project = lambda v: surface(face, v[0], v[1], -3)
    cable(name+" rule",[project(a),project(b)],.57,key,"Ink",smooth=False)
    for point in (a,b):
        cable(name+" extension",[project(point-normal*extension),project(point+normal*extension)],
              .46,key,"Dim ink",smooth=False)
        cable(name+" terminator",[project(point-3*d-3*normal),project(point+3*d+3*normal)],.83,key,"Ink",smooth=False)
    middle = (a+b)/2
    # Keep the height value horizontal for easy reading.
    horizontal = abs(d[0]) > .8
    offset = (0, 8) if horizontal else (-25, -5)
    p = project((middle[0]+offset[0],middle[1]+offset[1]))
    text(name+" value",label,p,10,key,"Ink",facing=face,align="CENTER")


def dimensions():
    dimension("front","Overall closed width",(0,H+25),(W,H+25),f"{W:g} mm")
    dimension("front","Overall height incl. feet",(-45,0),(-45,H),f"{H:g} mm",8)
    dimension("left","Overall closed depth",(0,H+25),(D,H+25),f"{D:g} mm")
    dimension("right","Overall closed depth",(0,H+25),(D,H+25),f"{D:g} mm")
    key = "21_Dimensions/Left"
    text("PS5 air intake side label","PS5 FILTER CASSETTE",( -.9,266,134),8,key,"Ink",facing="left")
    key = "21_Dimensions/Right"
    text("Right service side label","REMOVABLE FAN / TRAY PANEL",(W+.9,60,243),7.4,key,"Ink",facing="right")


def scene_preferences(scene):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 12
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 2
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 5
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 20
    scene.view_settings.view_transform = "AgX"


def setup_lighting(scene, stage, floor=True):
    world = bpy.data.worlds.get("Studio ambient")
    if world is None:
        world = bpy.data.worlds.new("Studio ambient")
        world.use_nodes = True
        nodes = world.node_tree.nodes
        lighting = nodes["Background"]
        lighting.inputs[0].default_value = (.32,.39,.51,1)
        lighting.inputs[1].default_value = .21
        backdrop = nodes.new("ShaderNodeBackground")
        backdrop.inputs[0].default_value = (.025,.035,.054,1)
        backdrop.inputs[1].default_value = .85
        mix = nodes.new("ShaderNodeMixShader")
        path = nodes.new("ShaderNodeLightPath")
        links = world.node_tree.links
        links.new(path.outputs["Is Camera Ray"],mix.inputs[0])
        links.new(lighting.outputs[0],mix.inputs[1])
        links.new(backdrop.outputs[0],mix.inputs[2])
        links.new(mix.outputs[0],nodes["World Output"].inputs[0])
    scene.world = world
    for name,power,color,loc,size,target in [
        ("Key softbox",42,(.88,.94,1),(-640,-640,1010),720,(150,160,270)),
        ("Right fill",27,(.81,.89,1),(1070,-360,820),540,(250,220,265)),
        ("Rear edge softbox",43,(.93,.96,1),(340,1050,943),690,(200,220,230)),
        ("Overhead softbox",18,(1,.91,.80),(-120,234,1165),530,(205,195,265)),
    ]:
        light = bpy.data.lights.get(name)
        obj = bpy.data.objects.get(name)
        if light is None:
            light = bpy.data.lights.new(name, "AREA")
            light.shape = "DISK"
            light.energy = power
            light.color = color
            light.size = size/1000
            obj = bpy.data.objects.new(name,light)
            obj.location = meters(loc)
            obj.rotation_euler = (meters(target)-obj.location).to_track_quat("-Z","Y").to_euler()
        stage.objects.link(obj)
    if floor:
        obj = bpy.data.objects.get("Studio ground disc")
        if obj is None:
            obj = box("Studio ground disc",(W/2,D/2,-13),(20000,20000,24),"22_Render_Setup/Studio","Ground")
        stage.objects.link(obj)


VIEWS = [
    ("01_hero", "Exterior", "Closed chassis / open front USB flap", (-730,-1040,759), (W/2,222,279), 0, (1920,1280)),
    ("02_front", "Front elevation", "Controls, access panels and overall envelope", (W/2,-1620,315), (W/2,0,315), 1460, (1920,1080)),
    ("03_rear", "Rear elevation", "Two HDMI paths and independent hot outlets", (W/2,D+1540,275), (W/2,D,275), 1470, (1920,1080)),
    ("04_left", "Left elevation", "PS5 intake and power-bay service access", (-1500,D/2,318), (0,D/2,318), 1480, (1920,1080)),
    ("05_right", "Right elevation", "Filtered console air and independent service panel", (W+1500,D/2,318), (W,D/2,318), 1480, (1920,1080)),
    ("06_internal_cutaway", "Internal cutaway", "Front cassettes and technical decks pulled out", (-470,-1450,897), (W/2-28,152,273), 1170, (1920,1370)),
    ("07_airflow", "Airflow concept", "Illustrative flow paths / no simulation results", (-645,1510,970), (W/2,D/2,285), 1190, (1920,1280)),
    ("08_exploded", "Exploded assembly", "Major service modules and panel interfaces", (1310,-1750,1290), (W/2,193,317), 1690, (1920,1280)),
    ("09_top_internal", "Top plan", "Upper packaging clearances / auxiliary layout alongside", (W/2+142,D/2,1460), (W/2+142,D/2,0), 1160, (1920,1280)),
]


def overlays(scene, camera, label, subtitle, scale, size, number):
    if not scale:
        return
    key = "22_Render_Setup/"+scene.name+" annotations"
    stage = collection(key)
    scene.collection.children.link(stage)
    ratio = size[1]/size[0]
    half_y = scale*ratio/2
    def add(name,value,loc,font,mat="Title"):
        obj = text(name,value,(0,0,0),font,key,mat,facing="top")
        obj.parent = camera
        obj.location = meters((*loc,-315))
        return obj
    left = -scale*.455
    add("View title",label,(left,half_y-49),scale*.019)
    add("View description",subtitle,(left,half_y-73),scale*.0105,"Caption")
    if number in (2,3,4,5):
        body_labels = {
            2: "STATUS DISPLAY / SELECT / IR\n\nUSB ACCESS FLAP\n\nPOWER BAY HATCH",
            3: "HDMI OUT 1    SHARED SELECTOR\nHDMI OUT 2    PS5 NATIVE SOCKET\n\nRJ45 UPLINK / SERVICE USB\nINTACT POWER STRIP CORD",
            4: "PS5 FILTERED SIDE INTAKE\n\nABS ANTENNA WINDOW\n\nPOWER STRIP SERVICE GRILLE",
            5: "PS3 / PS4 COOL-AIR INTAKE\n\nPS1 / PS2 PASSIVE INLET\n\nREMOVABLE LOW-VOLTAGE PANEL",
        }
        add("Elevation callouts",body_labels[number],(scale*.224,half_y*.19),scale*.0102,"Title")
    if number == 6:
        add("Cutaway module key","PS5  /  DUAL-INLET FAN AND ORIGINAL HEATSINK\nPS4 + PS3  /  UPRIGHT SLEDS\nPS2 + PS1  /  INSULATED BOARD TRAYS\nPSP + VITA + PS TV  /  FRONT CASSETTES",
            (left,-half_y+68),scale*.0090)
        add("Cutaway auxiliary key","10-OUTLET STRIP  /  SHARED VIDEO STACK\nROUTER  /  USB SELECTOR  /  ESP32 I/O",
            (scale*.226,-half_y+45),scale*.0090)
    if number == 7:
        add("PS5 cooling zone","PS5  /  DUAL-INLET STOCK FAN",(scale*.196,half_y*.48),scale*.010)
        add("Primary legacy cooling zone","PS3 / PS4  REAR EXHAUSTS",(left,half_y*.04),scale*.010)
        add("Cold-air legend","FILTERED INTAKE / FRESH AIR", (left,-half_y+45),scale*.010,"Cold")
        add("Warm-air legend","SEPARATE REAR EXHAUSTS", (left,-half_y+24),scale*.010,"Warm")
    if number == 8:
        add("Exploded left group","PS5 CRADLE / FILTER CASSETTE",(left,-half_y+37),scale*.0098)
        add("Exploded right group","UPRIGHT SLEDS / LEGACY TRAYS / FAN CASSETTES",(scale*.115,-half_y+37),scale*.0098)
    if number == 9:
        add("Upper plan legend","UPPER CHASSIS / TOP REMOVED",(left,-half_y+36),scale*.010)
        add("Auxiliary plan legend","LOWER BAY / DECKS DISPLAYED SIDE BY SIDE",(scale*.025,-half_y+36),scale*.009)


def move_for(number,key):
    if key.startswith("17_Antennas/"):
        host = key.split("/",1)[1]
        key = MODULE_COLLECTIONS.get(host, "13_Networking" if host == "router" else key)
    if number == 6:
        if key.startswith(("08_","09_","10_")):
            return (-138,-114,-8)
        if key.startswith("11_"):
            return (-43,-94,-18)
        if key.startswith(("12_","13_","14_","15_")):
            if "Front port" in key:
                return None
            if key.startswith("12_") and "Optional Vita" not in key:
                return (56,-111,-11)
            return (123,-211,-21)
    if number == 8:
        translations = {
            "01_Enclosure/Left service skin":(-208,0,12),
            "01_Enclosure/Right service skin":(271,15,12),
            "01_Enclosure/Top cover":(0,0,209),
            "01_Enclosure/Bottom and feet":(0,0,-128),
            "01_Enclosure/Front fascia":(-35,-204,32),
            "01_Enclosure/Front controls":(-35,-204,32),
            "01_Enclosure/USB flap":(-35,-204,32),
            "01_Enclosure/Front RF and handheld service door":(-35,-204,32),
            "01_Enclosure/Power access hatch":(-35,-204,32),
            "01_Enclosure/Rear panels":(25,210,22),
            "01_Enclosure/Rear I-O plate":(25,210,22),
            "16_Cooling/Auxiliary fans":(206,0,25),
            "16_Cooling/Thermal partitions":(-3,4,61),
        }
        for start,offset in translations.items():
            if key.startswith(start):
                return offset
        categories = {
            "03_":(192,-16,-53), "04_":(182,29,-17), "05_":(160,21,32),
            "06_":(42,27,73), "07_":(-100,48,38), "08_":(-34,-92,2),
            "09_":(-8,-105,42), "10_":(29,-94,60), "11_":(-135,-72,-44),
            "12_":(69,-91,-26), "13_":(100,-139,-52), "14_":(100,-139,-52), "15_":(100,-139,-52),
        }
        if "Front port" in key:
            return (-35,-201,32)
        return next((offset for prefix,offset in categories.items() if key.startswith(prefix)),None)
    if number == 9:
        if key.startswith("11_"):
            return (423,0,0)
        if key.startswith(("13_","14_","15_")):
            return (298,0,0)
        if key.startswith("12_"):
            return (465 if "Optional Vita" not in key else 298,0,0)
    return None


def visible(number,key):
    if key.startswith(("19_","22_")):
        return False
    if key.startswith("20_"):
        return number == 7
    if key.startswith("21_"):
        return key.endswith({2:"Front",4:"Left",5:"Right"}.get(number,"/omit"))
    if number <= 5:
        return True
    if key.startswith("01_Enclosure"):
        if number == 8:
            return True
        if number == 6:
            return key.endswith(("Rear panels","Rear I-O plate","Bottom and feet"))
        if number == 7:
            return key.endswith(("Bottom and feet",))
        if number == 9:
            return key.endswith(("Rear panels","Left service skin","Right service skin","Bottom and feet"))
    if key.startswith("18_") and number == 8:
        return False
    if number in (6,7,9) and key.startswith("16_Cooling"):
        if number == 6:
            return not key.endswith(("Thermal partitions","Auxiliary fans"))
        if number in (7,9):
            return not key.endswith("Thermal partitions")
    if number == 9 and ("Front port" in key or "Service decks" in key):
        return False
    if number == 9 and key.startswith(("03_","04_","08_","09_","10_")):
        return True
    return True


def view_scene(number, spec):
    from mathutils import Matrix

    name,label,subtitle,pos,target,scale,res = spec
    scene = bpy.data.scenes.new(name)
    scene_preferences(scene)
    scene.render.resolution_x,scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene["Purpose"] = subtitle
    scene.render.filepath = "//../renders/"+name+".png"
    stage = bpy.data.collections.new(name+" geometry")
    scene.collection.children.link(stage)
    lighting = bpy.data.collections.new(name+" photo studio")
    scene.collection.children.link(lighting)
    setup_lighting(scene,lighting,floor=number in (1,6,7,9))
    cam_data = bpy.data.cameras.new(label+" camera")
    cam_data.clip_start = .016
    cam = bpy.data.objects.new(label+" camera",cam_data)
    collection("22_Render_Setup/Cameras").objects.link(cam)
    lighting.objects.link(cam)
    cam.location = meters(pos)
    delta = meters(target)-cam.location
    cam.rotation_euler = delta.to_track_quat("-Z","Y").to_euler()
    if scale:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = scale/1000
    else:
        cam_data.lens = 45
    scene.camera = cam

    for key,coll in list(COLLECTIONS.items()):
        if not coll.objects or not visible(number,key):
            continue
        offset = move_for(number,key)
        opening = number==1 and key.endswith("/USB flap")
        if not offset and not opening:
            for obj in coll.objects:
                stage.objects.link(obj)
            continue

        # Instance only this collection's direct members. Each child may have a
        # different pose, and the engineering objects stay in one place.
        pose_parts = bpy.data.collections.new(f"{name} source | {coll.name}")
        for obj in coll.objects:
            pose_parts.objects.link(obj)
        instance = bpy.data.objects.new(f"{coll.name} | presentation position",None)
        instance.instance_type = "COLLECTION"
        instance.instance_collection = pose_parts
        instance.empty_display_size = .012
        stage.objects.link(instance)
        if offset:
            instance.location = meters(offset)
        if opening:
            pivot = meters((0,4,78))
            rotation = Matrix.Rotation(math.radians(76),4,"X")
            instance.matrix_world = Matrix.Translation(pivot) @ rotation @ Matrix.Translation(-pivot)
    overlays(scene,cam,label,subtitle,scale,res,number)
    return scene


def masters():
    main = bpy.context.scene
    main.name = "00 Editable assembly"
    scene_preferences(main)
    for key,coll in COLLECTIONS.items():
        if "/" not in key:
            main.collection.children.link(coll)
    open_view = main.view_layers[0]
    open_view.name = "Open enclosure"
    closed_view = main.view_layers.new("Closed enclosure")
    handheld_view = main.view_layers.new("PSP, PS Vita and PS TV")
    shutters = {"Front fascia","Front controls","Front RF and handheld service door",
                "Power access hatch","USB flap","Left service skin","Right service skin","Top cover"}
    for view_layer in (open_view,closed_view):
        for item in view_layer.layer_collection.children:
            if item.name.startswith(("19_","20_","21_","22_")):
                item.exclude = True
        for item in view_layer.layer_collection.children["01_Enclosure"].children:
            if item.name in shutters:
                item.exclude = view_layer == open_view
    handheld_modules = {MODULE_COLLECTIONS[name] for name in ("PSP","Vita","PSTV")}
    for item in handheld_view.layer_collection.children:
        item.exclude = item.name not in handheld_modules | {"17_Antennas"}
    for item in handheld_view.layer_collection.children["17_Antennas"].children:
        item.exclude = item.name not in {"PSP","Vita","PSTV"}
    bpy.context.window.view_layer = open_view
    bpy.context.view_layer.update()
    for i, spec in enumerate(VIEWS,1):
        scene = view_scene(i,spec)
        if i == 1:
            main.camera = scene.camera
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                view = area.spaces.active.region_3d
                view.view_location = meters((W/2,D/2,H/2))
                view.view_distance = 1.19
                view.view_rotation = (meters((-145, -1180, 660))-view.view_location).to_track_quat("Z", "Y")
                view.view_perspective = "PERSP"
                area.spaces.active.clip_end = 25
                area.spaces.active.shading.color_type = "MATERIAL"
    return main


def generate():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    palette()
    for key in ["01_Enclosure","02_Structural_Frame", *MODULE_COLLECTIONS.values(),
                "11_Power_Distribution","12_Video_Distribution","13_Networking","14_USB","15_ESP32_Control",
                "16_Cooling","17_Antennas","18_Cables","19_Clearance_Volumes","20_Airflow_Visualization",
                "21_Dimensions","22_Render_Setup"]:
        collection(key)
    selected_hardware()
    frame()
    shell()
    ps5()
    big_console("PS4")
    big_console("PS3")
    legacy()
    for name in ("PSP","Vita","PSTV"):
        portable(name)
    auxiliary_assets()
    cooling()
    antennas()
    harnesses()
    airflow()
    dimensions()
    main = masters()
    bpy.context.view_layer.update()
    main["Outer XYZ mm"] = (W,D,H)
    main["Model status"] = "Preliminary dimensional concept, " + main.name
    main["Axis convention"] = "+X right, +Y rear, +Z up; geometry in meters; configuration in mm"
    main["Volume liters"] = W*D*H/1e6
    facts = bpy.data.texts.new("Packaging data.json")
    facts.write(json.dumps({"assets": ASSET_BOUNDS, "clearances": SHAPES,
                            "frame_and_separators": COLLISION_PROXIES},indent=2))
    brief = bpy.data.texts.new("Read me first")
    brief.write("PLAYSTATION ALL-IN-ONE\n\n"
                "Edit the part collections in 00 Editable assembly. It opens on Open enclosure.\n"
                "Use the view layer selector for Closed enclosure or PSP, PS Vita and PS TV.\n"
                "Enable collections 19–21 for check volumes, conceptual airflow and dimensions.\n"
                "Scenes 01–09 use the original parts and collection instances to show service positions.\n"
                "JSON files record dimensions and source confidence. Revision changes require port and thermal geometry checks.\n"
                "See README.md and docs/design_report.md alongside the model.\n")
    bpy.context.preferences.filepaths.save_version = 0
    out = ROOT/"models/playstation_all_in_one.blend"
    out.parent.mkdir(exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print(f"Saved editable Blender file with {len(bpy.data.scenes)} scenes and {len(main.objects)} engineering objects")


if __name__ == "__main__":
    generate()
