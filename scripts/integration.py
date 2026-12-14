"""Connector bodies, detachable cable runs and service allowances for the enclosure."""
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.geometry import interpolate_bezier

import route_clearance as clearance

ROOT = Path(__file__).resolve().parents[1]
REFERENCE = json.loads((ROOT / "data/connector_dimensions.json").read_text())
COLORS = {
    "AC power": (.075,.061,.048), "DC power": (.19,.09,.04), "HDMI": (.13,.07,.19),
    "Analog video": (.22,.12,.05), "Ethernet": (.028,.15,.25), "USB": (.025,.19,.15),
    "USB power": (.12,.11,.08), "Controller": (.20,.10,.043), "Control": (.050,.13,.23),
    "Temperature": (.24,.14,.026), "Fan": (.14,.11,.22), "Antenna": (.21,.17,.085),
    "FFC": (.56,.36,.15),
}


def corner_fits(points, target, jacket):
    tangents,trims = [0.0]*len(points),[0.0]*len(points)
    for i,(a,b,c) in enumerate(zip(points,points[1:],points[2:]),1):
        angle = math.acos(max(-1,min(1,(b-a).normalized().dot((c-b).normalized()))))
        if angle >= .035:
            tangents[i] = math.tan(min(angle,math.radians(175))/2)
            trims[i] = tangents[i]*max(target,jacket)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        room = (b-a).length*.96
        need = trims[i]+trims[i+1]
        if need>room:
            scale = room/need
            trims[i] *= scale
            trims[i+1] *= scale
    return tangents,trims


def simplify_bends(route, obstacles, target, jacket):
    """Remove redundant corners where a straight span preserves the obstruction margin."""
    points = [Vector(p) for p in route]
    points = [p for i,p in enumerate(points) if not i or (points[i-1]-p).length>.05]
    if len(points)<3:
        return points
    blockers = list(obstacles.values())
    margin = jacket/2+.75
    while len(points)>2:
        tan,trim = corner_fits(points,target,jacket)
        failures = [(trim[i]/t,i) for i,t in enumerate(tan) if t and trim[i]/t<target-.05]
        removed = False
        for radius,i in sorted(failures):
            a,p,b = points[i-1:i+2]
            chord = b-a
            if chord.length<2:
                continue
            along = max(0,min(1,(p-a).dot(chord)/chord.length_squared))
            if (p-a-chord*along).length>min(32,max(9,target*1.35)):
                continue
            if any(clearance.segment_hit(a,b,o,margin) for o in blockers):
                continue
            trial = points[:i]+points[i+1:]
            ts,ds = corner_fits(trial,target,jacket)
            old_cost=sum((target-value)**2 for value,_ in failures)
            new_cost=sum(max(0,target-d/t)**2 for t,d in zip(ts,ds) if t)
            if new_cost+.04<old_cost:
                points=trial
                removed=True
                break
        if not removed:
            break
    return points


def rounded_path(points, target, cable_diameter):
    """Build cubic circular fillets, retaining the actual fitted radius at each turn."""
    points = [Vector(p) for p in points]
    points = [p for i,p in enumerate(points) if not i or (points[i-1]-p).length > .05]
    knots = [(points[0],points[0],points[0])]
    radii = []
    tangents,trims = corner_fits(points,target,cable_diameter)
    for i,(a,b,c) in enumerate(zip(points,points[1:],points[2:]),1):
        u,v = (b-a).normalized(),(c-b).normalized()
        trim,tangent = trims[i],tangents[i]
        if not tangent:
            continue
        radius = trim/tangent
        start,end = b-u*trim,b+v*trim
        handle = 4/3*math.tan(math.atan(tangent)/2)*radius
        radii.append(radius)
        knots.extend(((start,start,start+u*handle),(end,end-v*handle,end)))
    knots.append((points[-1],points[-1],points[-1]))
    samples = [knots[0][0]]
    for (a,_,right),(b,left,_) in zip(knots,knots[1:]):
        count = max(4,math.ceil((b-a).length/2.5)+1)
        samples.extend(interpolate_bezier(a,right,left,b,count)[1:])
    return knots,samples,min(radii,default=None)


def separation_candidates(points, at, radius):
    """Offer local parallel shifts without moving either connector."""
    axes = tuple(Vector(axis) for axis in ((1,0,0),(0,1,0),(0,0,1)))
    i=min(range(1,len(points)-1),key=lambda j:(at-points[j]).length_squared)
    before,corner,after=points[i-1:i+2]
    direction=(after-before).normalized()
    directions=sorted(axes,key=lambda axis:abs(direction.dot(axis)))[:2]
    if (at-corner).length < max(24,radius*1.6):
        for axis in directions:
            for delta in (4,-4,7,-7):
                candidate=list(points)
                candidate[i]=corner+axis*delta
                yield candidate

    # A crossing far from an existing turn can be bypassed with two shallow
    # returns along the same span. Retain the original connector tangent.
    closest=None
    for j,(a,b) in enumerate(zip(points,points[1:])):
        span=b-a
        if span.length<max(39,radius*2.7):
            continue
        along=(at-a).dot(span.normalized())
        half=max(15,radius*1.13)
        if not half+4<along<span.length-half-4:
            continue
        center=a+span.normalized()*along
        distance=(at-center).length
        if distance<10 and (closest is None or distance<closest[0]):
            closest=(distance,j,center,span.normalized(),half)
    if closest is not None:
        _,j,p,tangent,half=closest
        other=sorted(axes,key=lambda axis:abs(tangent.dot(axis)))[:2]
        for axis in other:
            for delta in (4,-4,7,-7):
                offset=(axis-tangent*axis.dot(tangent)).normalized()*delta
                additions=[p-tangent*half,p+offset,p+tangent*half]
                yield points[:j+1]+additions+points[j+1:]


class Harness:
    def __init__(self, model):
        self.m = model
        self.ports = {}
        self.records = []
        self.uses = Counter()
        self.dressing = defaultdict(list)
        self.obstacles = clearance.blocking_geometry(model)
        for family,color in COLORS.items():
            model.material(f"Cable · {family}",color,.03,.53)
        model.material("Cable · warm gray",(.073,.073,.080),.03,.54)

    def port(self, key, label, kind, point, direction, group, face=True, plug=True, grip=None):
        """Keep provisional mating positions separate from connector family dimensions."""
        if key in self.ports:
            raise ValueError(f"Duplicate mating position: {key}")
        spec = REFERENCE["types"][kind]
        p,u = Vector(point),Vector(direction).normalized()
        rotation = u.to_track_quat("Y","Z")
        source = self.ports[key] = {"point":list(p),"axis":list(u),"type":kind,"label":label}
        if kind == "Schuko":
            source["tail"] = list(p + Vector(grip))
            return source
        width,height,depth = spec["shell"]
        if face:
            metal = self.m.box(label+" · mating face",p-u*.8,(width+2.3,1.6,height+2),group,"Steel",.28)
            metal.rotation_mode,metal.rotation_quaternion = "QUATERNION",rotation
            core = self.m.box(label+" · keyed aperture",p+u*.06,(width,.35,height),group,"Black",.24)
            core.rotation_mode,core.rotation_quaternion = "QUATERNION",rotation
            metal["Installation confidence"] = "Provisional location; verify actual donor or purchased device"
        bw,bh,length = spec["body"]
        source["tail"] = list(p+u*(length+2)) if plug else list(p)
        if plug:
            shell = self.m.box(label+" · detachable plug shell",p-u*min(depth/2,1.4),
                               (width,3,height),group,"Steel",.21)
            shell.rotation_mode,shell.rotation_quaternion = "QUATERNION",rotation
            body = self.m.box(label+" · molded plug grip",p+u*length/2,
                              (bw,length,bh),group,"Rib",min(bh/4,1.5))
            body.rotation_mode,body.rotation_quaternion = "QUATERNION",rotation
            boot = self.m.box(label+" · strain relief",p+u*(length+1.6),
                              (bw*.65,5,bh*.65),group,"Black",.85)
            boot.rotation_mode,boot.rotation_quaternion = "QUATERNION",rotation
        clearance = spec["release"]
        extents = [max(bw,bh)+3]*3
        axis = max(range(3),key=lambda i: abs(u[i]))
        extents[axis] = clearance+(length if plug else 0)
        self.m.void(label+" · withdrawal and grip",p+u*extents[axis]/2,extents,
                    "connector service")
        source["release"] = spec["release"]
        source["plug_aabb"] = [list(p+u*length/2),[length if i==axis else (
            bw if i==0 or (axis==0 and i==1) else bh) for i in range(3)]] if plug else None
        return source

    def anchor(self,key,label,p):
        self.ports[key] = {"point":list(p),"tail":list(p),"label":label,"type":"harness breakout"}

    def tail(self,key):
        return self.ports[key]["tail"]

    def run(self,key,a,b,family,points=(),status="Required",note="",stretch=0):
        self.uses.update((a,b))
        diameter,bend = REFERENCE["cables"][family]
        start,end = self.tail(a),self.tail(b)
        owners = set()
        for endpoint in (a,b):
            owner = endpoint.split(".")[0]
            if owner == "aux" or endpoint == "Auxiliary.brick":
                owners.add("aux_supply")
            elif endpoint.startswith("rf"):
                owners.add(self.ports[endpoint]["label"].split()[0])
            elif endpoint.endswith((".brick",".DC")) and owner in self.m.SHAPES["Inline adapter bodies"]:
                owners.add(owner+" adapter")
            else:
                owners.add(owner)
        fields = self.obstacles
        obstacles = clearance.selected_boxes(fields,owners,start,end,family)
        proposed = [start,*points,end]
        limits = (self.m.W,self.m.D,self.m.H)
        route,repairs = clearance.route_clear(proposed,obstacles,diameter/2,limits)
        route=[Vector(p) for p in route]

        def collisions(samples):
            margin=diameter/2
            window=[(min(v)-margin,max(v)+margin) for v in zip(*samples)]
            hits = [label for label,obstacle in obstacles.items()
                    if all(a<hi and b>lo for (a,b),lo,hi in zip(window,*obstacle))
                    and any(clearance.segment_hit(p,q,obstacle,margin) for p,q in zip(samples,samples[1:]))]
            if any(lo<0 or hi>limit for (lo,hi),limit in zip(window,limits)):
                hits.append("Closed shell boundary")
            return hits

        def draw(path,radius_target):
            k,s,r=rounded_path(path,radius_target,diameter)
            return k,s,r,collisions(s)

        simple = simplify_bends(route,obstacles,bend,diameter)
        knots,samples,radius,hits = draw(simple,bend)
        if hits:
            choices = [(simple,(knots,samples,radius,hits)),(route,draw(route,bend)),
                       (simple,draw(simple,bend*.70)),(route,draw(route,bend*.70))]
            simple,(knots,samples,radius,hits) = min(choices,key=lambda o:(len(o[1][3]),-(o[1][2] or bend)))

        def occupied(path):
            contacts = {}
            for p in path[5:-5:2]:
                cell = tuple(math.floor(v/6) for v in p)
                for dx,dy,dz in ((0,0,0),(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)):
                    for earlier,prior_d,pid,prior_family in self.dressing.get((cell[0]+dx,cell[1]+dy,cell[2]+dz),()):
                        if family==prior_family=="Analog video":
                            continue
                        overlap=(diameter+prior_d)*.41-(earlier-p).length
                        if overlap>contacts.get(pid,(0,None))[0]:
                            contacts[pid]=(overlap,p)
            return contacts

        crossings=occupied(samples)
        # Keep hard clearances and avoid making a bend tighter when dressing a loom.
        def consider(test):
            nonlocal knots,samples,radius,hits,crossings,simple
            k,s,r=rounded_path(test,bend,diameter)
            if r is not None and r<min(radius or bend,bend)-.08:
                return
            candidate=occupied(s)
            if len(candidate)<len(crossings) and not collisions(s):
                knots,samples,radius,hits,crossings,simple=k,s,r,[],candidate,test

        if crossings and not hits and len(simple)>2:
            for delta in ((3.4,2.4,0),(-3.4,-2.4,0),(3.4,0,2.4),(-3.4,0,-2.4),(0,3.8,2.8),
                          (0,-5,3),(5,0,-3),(-5,0,3),(0,5,-3)):
                consider([point+Vector(delta) if 0<i<len(simple)-1 else point for i,point in enumerate(simple)])
                if not crossings:
                    break
            for _ in range(2):
                previous=len(crossings)
                for peer,(_,at) in sorted(crossings.items(),key=lambda item:-item[1][0])[:2]:
                    if peer not in crossings:
                        continue
                    for candidate in separation_candidates(simple,at,bend):
                        consider(candidate)
                        if peer not in crossings:
                            break
                if len(crossings)==previous:
                    break
        for p in samples[5:-5:2]:
            self.dressing[tuple(math.floor(v/6) for v in p)].append((p,diameter,key,family))
        name = f"{key} | {self.ports[a]['label']} → {self.ports[b]['label']}"
        collection_key = f"18_Cables/{family}"
        data = bpy.data.curves.new(name,"CURVE")
        data.dimensions = "3D"
        data.resolution_u = 7
        data.bevel_resolution = 2
        data.use_fill_caps = True
        data.bevel_depth = diameter/2000
        if family == "FFC":
            if bpy.data.objects.get("FFC profile") is None:
                profile = bpy.data.curves.new("FFC ribbon section","CURVE")
                profile.dimensions = "2D"
                spline = profile.splines.new("POLY")
                spline.points.add(3)
                for node,(u,v) in zip(spline.points,[(-4.3,-.15),(4.3,-.15),(4.3,.15),(-4.3,.15)]):
                    node.co = (u/1000,v/1000,0,1)
                spline.use_cyclic_u = True
                bpy.data.objects.new("FFC profile",profile)
            data.bevel_mode = "OBJECT"
            data.bevel_object = bpy.data.objects["FFC profile"]
        segment = data.splines.new("BEZIER")
        segment.bezier_points.add(len(knots)-1)
        for node,(co,left,right) in zip(segment.bezier_points,knots):
            node.handle_left_type = node.handle_right_type = "FREE"
            node.co,node.handle_left,node.handle_right = map(self.m.meters,(co,left,right))
        obj = self.m.use(bpy.data.objects.new(name,data),collection_key,f"Cable · {family}")
        length = sum((x-y).length for x,y in zip(samples,samples[1:]))+stretch
        labels = (self.ports[a]["label"],self.ports[b]["label"])
        for attr,value in {
            "Cable ID":key,"From":labels[0],"To":labels[1],"Interface":family,
            "Centerline length mm":round(length),"Jacket diameter mm":diameter,
            "Target static bend radius mm":bend,"Smallest modeled fillet mm":round(radius or 0,1),
            "Fit status":status,"Route note":note,"Obstacle check":", ".join(hits) or "No sampled keep-out intersection",
        }.items():
            obj[attr] = value
        self.records.append({"id":key,"from":a,"to":b,"endpoints":labels,"interface":family,
            "diameter":diameter,"bend_target":bend,"bend_measured":round(radius,2) if radius is not None else None,
            "length":round(length),"status":status,"note":note,"detoured_spans":repairs,"route_review":hits,"near_other_looms":sorted(crossings),
            "samples":[[round(float(v),3) for v in sample] for sample in samples]})
        return obj

    def finish(self):
        schedule = ROOT / "docs/cable_schedule.csv"
        schedule.parent.mkdir(exist_ok=True)
        with schedule.open("w",newline="") as stream:
            out = csv.writer(stream,lineterminator="\n")
            out.writerow(["ID","From","To","Interface","Centerline mm","Service allowance estimate mm",
                          "Jacket OD mm","Target radius mm","Modeled minimum radius mm","Status","Notes","Geometric review","Nearby cable runs"])
            for c in self.records:
                out.writerow([c["id"],*c["endpoints"],c["interface"],c["length"],
                    math.ceil((c["length"]+40)/50)*50,c["diameter"],c["bend_target"],
                    c["bend_measured"],c["status"],c["note"],", ".join(c["route_review"]),", ".join(c["near_other_looms"])])
        self.m.SHAPES["Detailed cable routes"] = self.records
        self.m.SHAPES["Detailed connector positions"] = self.ports
        self.m.SHAPES["Detailed connector usage"] = dict(self.uses)


def connector_layout(h):
    m = h.m
    # All console positions are connector envelope placeholders. Axes face away from the modules.
    for name in ("PS3","PS4","PS5"):
        (x,y,z),(w,d,height) = m.ASSET_BOUNDS[name]
        yrear,bottom = y+d/2,z-height/2
        group = m.MODULE_COLLECTIONS[name]
        if name == "PS5":
            for label,kind,zz in [("AC","C7",32),("native HDMI","HDMI",45),
                                  ("LAN","RJ45",58),("USB","USB A",71)]:
                h.port(f"{name}.{label}",f"{name} {label}",kind,(x+1,yrear+1.5,bottom+zz),
                       (0,1,0),group,plug=label!="native HDMI")
            h.port("PS5.USB-C","PS5 front USB-C","USB C",(x+22,y-d/2-1,bottom+110),(0,-1,0),group)
        else:
            for label,kind,zz in [("HDMI","HDMI",22),("LAN","RJ45",46),("AC","C7",68)]:
                h.port(f"{name}.{label}",f"{name} provisional rear {label}",kind,
                       (x+3,yrear+1,bottom+zz),(0,1,0),group)
            h.port(f"{name}.USB",f"{name} front USB host","USB A",
                   (x+3,y-d/2-1,bottom+45),(0,-1,0),group)
        h.port(f"{name}.button",f"{name} original button board","JST PH",
               (x+w*.21,y-d/2+12,bottom+83),(0,-1,0),group)
    for name in ("PS1","PS2"):
        (x,y,z),(w,d,height) = m.ASSET_BOUNDS[name]
        group = m.MODULE_COLLECTIONS[name]
        rear,front = y+d/2+1,y-d/2-1
        h.port(name+".AV",name+" AV Multi", "Sony AV",(x-18,rear,z+1),(0,1,0),group)
        h.port(name+".power",name+" power entry","C7" if name=="PS1" else "Barrel",
               (x+45,rear,z+1),(0,1,0),group)
        h.port(name+".button",name+" original switch interface","JST PH",(x+48,front,z+1),(0,-1,0),group)
        for i,offset in enumerate((-28,4),1):
            h.port(name+f".controller{i}",f"{name} original controller {i}","Controller",
                   (x+offset,front,z+1),(0,-1,0),group)
        if name=="PS2":
            h.port("PS2.LAN","PS2 onboard Ethernet","RJ45",(x+19,rear,z+1),(0,1,0),group)
            for i,offset in enumerate((25,45),1):
                h.port(f"PS2.USB{i}",f"PS2 USB host {i}","USB A",(x+offset,front,z-7),(0,-1,0),group)
    for name in ("PSP","Vita","PSTV"):
        (x,y,z),(w,d,height) = m.ASSET_BOUNDS[name]
        group = m.MODULE_COLLECTIONS[name]
        bottom = z-height/2
        h.port(name+".power",name+" original DC / charging inlet","Micro USB" if name=="Vita" else "Barrel",
               (x-14,y+d/2,bottom+13),(0,1,0),group)
        h.port(name+".button",name+" original switch flex adapter","FFC",
               (x+w*.23,y-d/2-1,bottom+height*.61),(0,-1,0),group)
        if name=="PSP":
            h.port("PSP.AV","PSP supported TV output","Sony AV",(x+15,y+d/2,bottom+25),(0,1,0),group)
        if name=="PSTV":
            h.port("PSTV.HDMI","PS TV HDMI","HDMI",(x+7,y+d/2,bottom+17),(0,1,0),group)
            h.port("PSTV.LAN","PS TV LAN","RJ45",(x+21,y+d/2,bottom+35),(0,1,0),group)
    h.port("HDMI.OUT1","Rear HDMI OUT 1","HDMI",(282+m.DX,m.D-5,91),(0,-1,0),
           "01_Enclosure/Rear I-O plate",face=False)
    h.port("LAN.uplink","Rear uplink coupler","RJ45",(316+m.DX,m.D-5,91),(0,-1,0),
           "01_Enclosure/Rear I-O plate",face=False)
    h.port("USB.service","Rear downstream USB service","USB A",(349+m.DX,m.D-5,91),(0,-1,0),
           "01_Enclosure/Rear I-O plate",face=False)
    for i,x in enumerate((250,276,302),1):
        h.port(f"Front.USB{i}",f"Front USB {i}","USB A",
               (x+m.DX,15,91),(0,1,0),"14_USB/Front port plate",face=False)
    m.box("Optional PS5 front USB-C active interface envelope",(333+m.DX,25,100),
          (27,20,10),"14_USB/Front port plate","Rib",.55)
    h.port("Front.USB4","Optional PS5 active front USB-C upstream","USB C",
           (333+m.DX,26,105),(0,0,1),"14_USB/Front port plate")
    h.port("Front.charge","Front charging-only USB","USB A",(360+m.DX,15,91),(0,1,0),
           "14_USB/Front port plate",face=False)
    for key,label,p in [
        ("Panel.display","Display carrier",(328,18,402)),("Panel.IR","Front IR receiver",(367,17,386)),
        ("Panel.button","Front select switch",(367,17,425))]:
        h.port(key,label,"JST PH",p,(0,1,0),"01_Enclosure/Front controls")


def device_ports(h):
    m = h.m
    def port(asset,id,kind,side,offset,label=None,plug=True):
        (x,y,z),(w,d,height) = m.ASSET_BOUNDS[asset]
        if side in ("left","right"):
            sign = 1 if side=="right" else -1
            point,axis = (x+sign*w/2,y+offset,z),(sign,0,0)
        else:
            sign = 1 if side=="rear" else -1
            point,axis = (x+offset,y+sign*d/2,z),(0,sign,0)
        h.port(f"{asset}.{id}",label or f"{asset.replace('_',' ')} {id}",kind,point,axis,m.DEVICE_GROUPS[asset],plug=plug)

    for i,x in enumerate((-48,-29,-10,9,28)):
        port("router",str(i),"RJ45","right",x,"Router WAN" if i==0 else f"Router LAN {i}")
    port("router","DC","Barrel","front",20)
    for i,x in enumerate((-34,-17,0,17,34),1):
        port("network_switch",str(i),"RJ45","front",x,plug=i<4)
    port("network_switch","DC","Barrel","left",18)
    for i,x in enumerate((-33,-11,11,33),1):
        port("usb_switch",f"host{i}","USB B","rear",x)
        port("usb_switch",f"device{i}","USB A","front",x)
    port("usb_switch","5V","Micro USB","right",19)
    port("usb_switch","select","JST PH","right",0)
    for i,ofs in enumerate((-48,-26,-4,18,40),1):
        port("hdmi_switch",f"in{i}","HDMI","rear",ofs)
    port("hdmi_switch","out","HDMI","right",-16)
    port("hdmi_switch","5V","Barrel","left",12)
    port("hdmi_switch","select","JST PH","left",-12)
    for i,x in enumerate((-37,-23,-9,5,19),1):
        port("upscaler",f"in{i}","RCA","front",x)
    port("upscaler","HDMI","HDMI","right",22)
    port("upscaler","5V","Micro USB","left",-17)
    port("video_adapters","RGB","SCART","right",0)
    for i,x in enumerate((-28,-14,0,14,28),1):
        port("video_adapters",f"out{i}","RCA","rear",x)
    port("video_adapters","5V","Micro USB","rear",44)
    for bank,side,offset in [(1,"rear",-54),(2,"front",-54),(3,"front",17),(4,"rear",17)]:
        for i in range(5):
            port("analog_switch",f"bank{bank}.{i+1}","RCA",side,offset+12*i)
    port("analog_switch","select","JST PH","right",0)
    port("vita_host","HDMI","Mini HDMI","rear",23)
    port("vita_host","USB","Micro USB","right",3)
    port("vita_host","5V","Micro USB","right",14)
    port("permanent_storage","USB","USB A","rear",0)
    for i,role in enumerate(("5V","display","IR","button","selector","isolator","fans","temperature")):
        port("esp32",role,"JST PH","rear" if i<5 else "front",(-21,-10,1,12,23,-15,0,15)[i])
    port("esp32","status","JST PH","front",-26)
    port("isolated_io","source","JST PH","front",0)
    for i,name in enumerate(("PS1","PS2","PS3","PS4","PS5","PSP","Vita","PSTV")):
        port("isolated_io",name,"JST PH","rear",-26+7.5*i)
    for i,role in enumerate(("5V","input","fan1","fan2","sensor1","sensor2","sensor3","telemetry")):
        port("fan_control",role,"Fan PWM" if role.startswith("fan") else "JST PH",
             "front" if i<4 else "rear",(-17,-5,7,19,-18,-6,6,18)[i])
    for i in range(10):
        (x,y,z),(w,d,ht) = m.ASSET_BOUNDS["aux_supply"]
        h.port(f"aux.{i+1}",f"Auxiliary 5 V output {i+1}","USB A",
               (x,y-47+i*10.4,z+ht/2),(0,0,1),m.DEVICE_GROUPS["aux_supply"],plug=i<9)


def power(h):
    m = h.m
    # Commercial strip and socket positions come from the installed model.
    plugs = m.SHAPES["Schuko seated plugs"]
    order = ("PS1.power","PS2.brick","PSP.brick","Vita.brick","PSTV.brick",
             "PS3.AC","PS4.AC","PS5.AC","Router.brick","Auxiliary.brick")
    ship = {"PS2":"PS2.power","PSP":"PSP.power","Vita":"Vita.power","PSTV":"PSTV.power","Router":"router.DC"}
    strip_group = "11_Power_Distribution"
    for label,definition in m.SHAPES["Inline adapter bodies"].items():
        (x,y,z),(w,d,height) = definition
        port_group = strip_group+"/Inline adapter carriers"
        direction = -1 if label in {"PS2","Vita"} else 1
        h.port(label+".brick",label+" adapter AC cord","C7",(x,y+direction*d/2,z),(0,direction,0),port_group)
        if label in {"PS2","PSP"}:
            h.port(label+".DC",label+" top pigtail exit","Barrel",(x,y-d*.27,z+height/2),(0,0,1),port_group)
        else:
            h.port(label+".DC",label+" adapter DC cord","Barrel",
                   (x,y-direction*d/2,z),(0,-direction,0),port_group)
    (x,y,z),(w,d,height) = m.ASSET_BOUNDS["aux_supply"]
    h.port("Auxiliary.brick","Commercial auxiliary supply AC","C7",(x,y-d/2,z),(0,-1,0),m.DEVICE_GROUPS["aux_supply"])
    for i,(plug,target) in enumerate(zip(plugs,order),1):
        x,y,z = plug["center"]
        # Alternate outlet tail directions, keeping each boot outside the neighboring socket.
        s = 1 if y<m.D-110 else -1
        h.port(f"PDU.{i}",f"Schuko outlet {i:02}","Schuko",(x,y,z),(0,0,1),
               strip_group,grip=(0,s*21,-4))
        rail = 28+(i-1)*1.6 if i<=5 else 137+(i-6)*1.55
        yturn = y+s*34
        tail = h.tail(target)
        route = [(x,yturn,z-4),(rail,yturn,z-5)]
        if target == "PS2.brick":
            route = [(x,y+43,z+7),(29,y+43,111),(29,54,112),(34,31,112),
                     (131,25,109),(158,20,91),(161,13,61)]
        elif target == "Auxiliary.brick":
            route += [(rail,322,128),(144,295,113),(tail[0],283,tail[2])]
        elif target == "Vita.brick":
            route += [(rail,338,122),(149,237,126),(tail[0],218,103),(tail[0],216,tail[2])]
        elif target.endswith(".brick"):
            route += [(rail,min(m.D-13,tail[1]+13),117 if i>=9 else max(97,z-5)),
                      (tail[0],min(m.D-9,tail[1]+13),tail[2])]
        elif target=="PS5.AC":
            route += [(149,m.D-63,125),(153,m.D-61,153),(142,m.D-59,178),(121,m.D-62,tail[2])]
        else:
            lane = 365 if i==1 else 397
            yy = m.D-36-(i//6)*6
            route += [(rail,yy,119),(177,yy,126),(205,yy,126),(lane,yy,126),
                      (lane,yy,154),(lane,yy,tail[2]-14),(tail[0],yy,tail[2])]
        h.run(f"AC-{i:02}",f"PDU.{i}",target,"AC power",route,
              note="Intact commercial or donor cordset. Verify donor inlet, repeatable release and cable exit against purchased cord.")
    for i,(load,target) in enumerate(ship.items(),1):
        p,q = h.tail(load+".DC"),h.tail(target)
        near_front = load in {"PSP","Vita","PSTV"}
        if near_front:
            points = [(p[0],p[1]-13,p[2]),(174,65,123),(166,71,159),(166,75,q[2]),(q[0],76,q[2])]
        elif load=="Router":
            points = [(178,190,126),(181,72,126),(206,72,126),(215,141,128),
                      (216,312,124),(q[0],308,q[2])]
        else:
            points = [(174,73,125),(192,73,125),(382,74,127),(391,111,128),
                      (391,382,126),(391,426,149),(391,420,q[2]),(q[0],391,q[2])]
        h.run(f"DC-{i:02}",load+".DC",target,"DC power",points,
              note="Original console/router adapter retained; measure barrel, shell, polarity and donor cable length.")
    loads = [
        ("upscaler.5V",2.0),("hdmi_switch.5V",.8),("usb_switch.5V",2.0),
        ("esp32.5V",.9),("fan_control.5V",.8),("network_switch.DC",.75),
        ("video_adapters.5V",1.0),("vita_host.5V",2.3),("Front.charge",1.0)]
    m.SHAPES["Auxiliary 5 V rated allocation A"] = {name: amps for name,amps in loads}
    for i,(load,amps) in enumerate(loads,1):
        p,q = h.tail(f"aux.{i}"),h.tail(load)
        if i in (3,4,5,9):
            points = [(p[0]-5,p[1],131),(175,p[1],130),(176,70,128),(201,70,128),
                      (205,90,116),(203,q[1],q[2]+6)]
        else:
            points = [(p[0]-5,p[1],131),(175,p[1],130),(175,m.D-42,129),
                      (206,m.D-42,129),(217,404,120),(216,q[1],q[2]+6)]
        h.run(f"5V-{i:02}",f"aux.{i}",load,"USB power",points,
              status="Conditional" if i in (3,8,9) else "Required",
              note=f"5 V engineering allocation {amps:.2f} A, confirm supplied device, plug and polarity."
                   +(" Substitute a ≤2.3 A host or revise the supply budget; Pi Zero 2 W official supply is 2.5 A." if i==8 else ""))


def video_and_network(h):
    m = h.m
    # Shared component format, including stereo. Each group of five is one cable loom.
    h.run("AV-01","PS1.AV","video_adapters.RGB","Analog video",
          [(273,371,172),(382,381,172),(386,422,146),(383,423,110),(369,380,97)],
          note="Native RGB SCART to RGB2COMP-format transcoder. Use donor-compatible sync and analog audio.")
    h.anchor("av.PS2","PS2 YPbPr/stereo branch",(220,143,118))
    h.anchor("av.PSP","PSP YPbPr/stereo branch",(223,131,116))
    h.run("AV-02","PS2.AV","av.PS2","Analog video",
          [(275,355,218),(383,355,220),(389,422,161),(383,425,125),(221,424,128),(210,160,119)])
    h.run("AV-03","PSP.AV","av.PSP","Analog video",
          [(95,83,180),(155,77,160),(167,73,128),(203,72,128),(210,117,119)],
          status="Conditional",note="PSP revision and external control TBD. PSP-1000 has no native TV output.")
    for i in range(1,6):
        label = ("Y","Pb","Pr","L audio","R audio")[i-1]
        h.run(f"AV-1{i}",f"video_adapters.out{i}",f"analog_switch.bank1.{i}","Analog video",
              [(222+i*3,418,126),(207+i*3,395,124),(205+i*3,143,122)],
              note=f"PS1 transcoded {label}. Same five-way loom.")
        h.run(f"AV-2{i}","av.PS2",f"analog_switch.bank2.{i}","Analog video",
              [(221+i*2,117,120),(210+i*2,29,116),(h.tail(f'analog_switch.bank2.{i}')[0],20,101)],
              note=f"PS2 {label}. Same breakout loom.")
        h.run(f"AV-3{i}","av.PSP",f"analog_switch.bank3.{i}","Analog video",
              [(228+i*3,115,126),(230+i*5,25,123),(h.tail(f'analog_switch.bank3.{i}')[0],19,102)],
              status="Conditional",note=f"PSP {label}. Same breakout loom.")
        h.run(f"AV-4{i}",f"analog_switch.bank4.{i}",f"upscaler.in{i}","Analog video",
              [(h.tail(f'analog_switch.bank4.{i}')[0],127,109),
               (h.tail(f'upscaler.in{i}')[0],125,108)],note=f"Selected {label}.")
    for i,(source,points) in enumerate([
        ("upscaler.HDMI",[(395,205,109),(392,247,118),(391,327,117),(337,338,108)]),
        ("PS3.HDMI",[(323,432,276),(387,432,263),(388,425,150),(389,391,125),(321,338,111)]),
        ("PS4.HDMI",[(249,440,291),(385,439,279),(389,431,167),(394,419,121),(307,332,108)]),
        ("PSTV.HDMI",[(159,94,347),(174,79,325),(173,73,150),(170,72,126),
                     (207,71,126),(213,347,130),(242,360,122),(324,350,112)]),
        ("vita_host.HDMI",[(394,211,57),(398,225,77),(391,236,117),(384,330,116),(350,339,110)]),
    ],1):
        h.run(f"HD-{i:02}",source,f"hdmi_switch.in{i}","HDMI",points,
              status="Conditional" if i==5 else "Required")
    h.run("HD-06","hdmi_switch.out","HDMI.OUT1","HDMI",[(396,263,112),(398,299,124),
          (396,m.D-38,122),(337,m.D-28,121),(302,m.D-33,107)],
          note="Shared output. The PS5 HDMI port is accessible directly with an external cable.")
    h.run("NET-01","LAN.uplink","router.0","Ethernet",[(316,411,91),(375,398,91),(390,366,75),(392,334,50)])
    h.run("NET-02","router.1","PS2.LAN","Ethernet",[(276,284,64),(395,293,72),(396,378,113),
          (384,423,146),(385,398,220),(320,377,222)])
    h.run("NET-03","router.2","PS3.LAN","Ethernet",[(292,274,65),(402,284,71),(402,354,128),
          (395,417,143),(396,443,258),(380,443,293)])
    h.run("NET-04","router.3","PS4.LAN","Ethernet",[(305,283,64),(398,289,61),(399,361,111),
          (391,418,154),(391,444,270),(364,446,314),(248,446,310)])
    h.run("NET-05","router.4","network_switch.1","Ethernet",[(343,300,67),(345,218,66),(218,219,57)])
    h.run("NET-06","network_switch.2","PS5.LAN","Ethernet",[(237,218,62),(204,223,66),(203,416,129),
          (375,423,130),(378,425,154),(372,425,231),(227,426,231),(166,426,228),(111,426,216)])
    h.run("NET-07","network_switch.3","PSTV.LAN","Ethernet",[(250,226,66),(204,226,76),
          (201,70,127),(174,68,127),(178,65,164),(181,71,350),(173,79,370)])


def usb(h):
    for i,source in enumerate(("PS2.USB1","PS3.USB","PS4.USB","PS5.USB"),1):
        p,q = h.tail(source),h.tail(f"usb_switch.host{i}")
        if i==4:
            pts = [(125,83,268),(158,70,233),(170,70,155),(170,71,127),
                   (216,72,126),(386,77,128),(393,148,126),(387,164,72),(q[0],160,49)]
        else:
            high = (p[2]+35) if i==1 else p[2]
            pts = [(p[0],p[1]-17,high),(382+i*3,58+i*3,high),(382+i*3,52+i*2,151),
                   (381+i*3,53+i*2,125),(389+i,82,117),(390,155+i*5,57),(q[0],162+i*3,47)]
        h.run(f"USB-{i:02}",source,f"usb_switch.host{i}","USB",pts,
              note="One switched upstream host per selected position. Each console uses its dedicated upstream lead.")
    for i in range(1,4):
        h.run(f"USB-1{i}",f"usb_switch.device{i}",f"Front.USB{i}","USB",
              [(h.tail(f"usb_switch.device{i}")[0],20,46),(h.tail(f"Front.USB{i}")[0],22,63)])
    h.run("USB-14","usb_switch.device4","USB.service","USB",[(371,15,51),(395,28,58),
          (399,55,80),(398,393,77),(387,432,88)],note="Rear socket is fourth downstream port.")
    h.run("USB-15","PS5.USB-C","Front.USB4","USB",[(124,80,265),(159,70,256),
          (171,68,152),(173,70,125),(203,69,125),(335,44,114)],
          status="Conditional",note="Reserve an approved bus-powered active interface with an upstream and downstream port; verify USB link and module fit.")
    h.run("USB-16","PS2.USB2","permanent_storage.USB","USB",[(341,25,212),(373,31,194),
          (372,48,150),(371,48,111),(374,51,70),(375,145,67),
          (230,145,65),(211,131,47)],
          status="Conditional",note="Permanent PS2 storage / optional OPL medium. Uses the inboard edge of the front grommet and lower deck service lane.")
    h.anchor("Vita.capture_park","Vita capture lead parked beside charge jack",(100,68,366))
    h.run("USB-17","Vita.capture_park","vita_host.USB","USB",[(92,84,360),(174,73,337),
          (173,69,149),(175,69,124),(201,66,125),(390,67,124),(395,200,91),(388,226,43)],
          status="Conditional",note="Same Vita Micro USB jack is repatched here. Verify UVC host, OTG role and simultaneous power before selection.")


def controls(h):
    m = h.m
    for i,(name,local_y) in enumerate((("PS1",47),("PS2",47)),1):
        (x,y,z),_ = m.ASSET_BOUNDS[name]
        key = m.MODULE_COLLECTIONS[name]+"/Controller service"
        m.box(f"{name} dual-port controller carrier",(x,local_y-14,z-7),(91,24,2.4),key,"Tray",.55)
        m.box(f"{name} BlueRetro-style dual-interface PCB",(x-2,local_y-14,z+1),(50,20,1.6),key,"PCB",.6)
        m.box(f"{name} radio module shield",(x-12,local_y-14,z+3.1),(19,14,2),key,"Steel",.45)
        for dx in (-20,20):
            m.disk(f"{name} insulated controller standoff",(x+dx,local_y-14,z-2.6),5,6,2,key,"ABS",14)
        for j,dx in enumerate((-27,6),1):
            h.port(f"{name}.blue{j}",f"{name} BlueRetro output {j}","JST PH",
                   (x+dx,local_y-4,z+3),(0,1,0),key)
            h.run(f"PAD-{i}{j}",f"{name}.blue{j}",f"{name}.controller{j}","Controller",
                  [(x+dx,local_y+14,z+8)],note="One adapter per console with one separate harness per controller port.")
        for j,dx in enumerate((25,37),1):
            m.box(f"{name} memory card {j} service mouth",(x+dx,local_y-18,z+5),(10,9,3),key,"Rib",.55)
        m.void(f"{name} card and controller service grasp",(x,local_y-26,z+6),(96,40,22),
               "connector service")
        m.text(f"{name} controller carrier legend",f"{name}  P1/P2",(x-39,local_y-24,z+4),5,key)
    m.void("PSP revision-specific external controller reserve",(124,56,267),(22,18,42),
           "connector service")
    ctrl = "15_ESP32_Control"
    m.box("Replaceable IR and selector actuator carrier",(219,130,43),(30,24,10),ctrl,"PCB blue",.6)
    for i,role in enumerate(("bus","analog","hdmi","usb")):
        h.port("bridge."+role,"Selector interface "+role,"JST PH",
               (207+i*8,118,44),(0,-1,0),ctrl)
    h.run("CTL-01","esp32.isolator","isolated_io.source","Control",[(239,120,56),(317,127,51)])
    h.run("CTL-02","esp32.selector","bridge.bus","Control",[(214,185,35),(205,133,43)])
    for i,(role,sink) in enumerate((("analog","analog_switch.select"),("hdmi","hdmi_switch.select"),
                                    ("usb","usb_switch.select")),3):
        q = h.tail(sink)
        h.run(f"CTL-0{i}",f"bridge.{role}",sink,"Control",[(205,74,55),(203,102,108),
              (395 if i in (3,5) else 207,q[1],108)],status="Conditional",
              note="Local device controller, dry-contact, IR emitter or physical actuator interface depends on selected selector.")
    for i,name in enumerate(("PS1","PS2","PS3","PS4","PS5","PSP","Vita","PSTV"),1):
        q = h.tail(name+".button")
        if i<=4:
            z,y = q[2],q[1]
            way = [(390,204,62),(391,92,118),(385,52,134),(385,54,z),(q[0],y-14,z)]
        elif i >= 6:
            way = [(372,205,61),(390,106,119),(369,69,125),(205,68,128),
                   (171,67,125),(168,61,154),(173,21,184),(173,20,q[2]),(q[0],15,q[2])]
        else:
            way = [(373,205,65),(385,107,117),(368,69,126),(205,67,126),
                   (169,68,124),(168,70,153),(170,74,q[2]),(q[0],79,q[2])]
        h.run(f"KEY-{i:02}",f"isolated_io.{name}",name+".button","Control",way,
              note="Isolated dry-contact or revision-specific interface. Original daughterboard or FFC connector not yet measured.")
    for i,(role,target) in enumerate((("display","Panel.display"),("IR","Panel.IR"),("button","Panel.button")),1):
        q = h.tail(target)
        h.run(f"UI-{i}",f"esp32.{role}",target,"Control",[(201,188,57),(210,99,62),
              (380,61,83),(380-i*3,52,139),(380-i*3,51,q[2]-16),(q[0],31,q[2])])
    h.run("FAN-00","esp32.fans","fan_control.input","Control",[(213,135,53),(217,173,54)])
    h.run("TMP-00","esp32.temperature","fan_control.telemetry","Temperature",[(249,125,49),(252,245,52)])
    for i,(y,z) in enumerate(m.CONFIG["fans_yz"],1):
        p = (m.W-8,y-64,z+54)
        h.port(f"fan{i}.tail",f"Auxiliary fan {i} detachable lead","Fan PWM",p,(0,-1,0),
               "16_Cooling/Auxiliary fans")
        turns=[(397,46,z+78),(401,31,z+61),(402,34,z+54)] if i==1 else [
            (397,49,z+65),(399,y-91,z+59),(402,y-91,z+52)]
        h.run(f"FAN-0{i}",f"fan_control.fan{i}",f"fan{i}.tail","Fan",
              [(213,192,60),(379,75,118),(390,53,143),*turns],
              note="5 V PWM fan reserved. Use a controller confirmed for this voltage and fan family.")
    for i,(name,p,way) in enumerate([
        ("Left cold-air frame",(14,101,427),[(184,67,125),(162,71,157),(14,71,247),(14,71,416)]),
        ("Right inlet frame",(396,88,399),[(380,60,118),(388,53,154),(388,53,390)]),
        ("Technical bay outlet",(202,412,62),[(204,241,50),(202,388,61)]),
    ],1):
        m.box(name+" sensor tip",p,(7,3,4),ctrl,"Gold",.5)
        h.anchor(f"sensor{i}",name+" sensor tip",p)
        h.run(f"TMP-0{i}",f"fan_control.sensor{i}",f"sensor{i}","Temperature",way)
    h.anchor("status.optional","Optional isolated status input harness park",(303,197,58))
    h.run("STAT-01","esp32.status","status.optional","Control",[(208,92,53),(208,155,57),(288,211,57)],
          status="Conditional",note="Service coupon only until a revision-specific status sensing interface is chosen.")


def coax(h):
    m = h.m
    descriptors = [
        ("PS5 upper cable retained radiator A","PS5",(78,182,527),[(74,120,523),(73,119,535)]),
        ("PS5 leading radiator B","PS5",(135,167,490),[(136,121,491),(132,121,501)]),
        ("PS4 front strip","PS4",(250,135,515),[(248,113,519)]),
        ("PS3 upper outer radiator","PS3",(351,190,513),[(354,170,521)]),
        ("PSP original Wi-Fi edge","PSP",(52,30,289),[(51,28,299)]),
        ("Vita shoulder Wi-Fi antenna","Vita",(55,31,479),[(55,28,500)]),
        ("PS TV antenna reserve","PSTV",(163,27,408),[(164,26,418)]),
        ("Router internal RF region","router",(351,410,62),[(352,418,64)]),
        ("PS1 adapter edge antenna","PS1",(282,30,177),[(288,26,179),(295,24,185)]),
        ("PS2 adapter edge antenna","PS2",(282,30,226),[(288,26,229),(295,24,234)]),
    ]
    for i,(antenna,host,start,points) in enumerate(descriptors,1):
        obj = bpy.data.objects[antenna]
        end = tuple(v*1000 for v in obj.location)
        g = "17_Antennas/"+host
        h.port(f"rf{i}.start",host+f" radio service jack {i}","MHF",start,(0,0,1),g)
        h.anchor(f"rf{i}.end",antenna,end)
        h.run(f"RF-{i:02}",f"rf{i}.start",f"rf{i}.end","Antenna",points,
              status="Provisional",note="Reference RF path and micro-coax envelope; match donor connector and factory assembly.")


def build(model):
    h = Harness(model)
    connector_layout(h)
    device_ports(h)
    power(h)
    video_and_network(h)
    usb(h)
    controls(h)
    coax(h)
    h.finish()
