"""Orthogonal obstruction checks and local detours for installed cable centerlines."""
import heapq
import math
from itertools import product


def bounds(center, size):
    return tuple(tuple(c+s*d/2 for c,d in zip(center,size)) for s in (-1,1))


def contains(p, box, margin=0):
    lo,hi = box
    return all(a-margin<t<b+margin for t,a,b in zip(p,lo,hi))


def segment_hit(a,b,box,margin=0):
    near,far = 0.0,1.0
    for p,q,lo,hi in zip(a,b,*box):
        velocity = q-p
        if abs(velocity)<1e-8:
            if not lo-margin<p<hi+margin:
                return False
            continue
        r,s = (lo-margin-p)/velocity,(hi+margin-p)/velocity
        near,far = max(near,min(r,s)), min(far,max(r,s))
        if far<=near:
            return False
    return True


def partition_boxes(partition):
    a,b,c,d = partition["bounds"]
    openings = partition["openings"]
    us = sorted({a,b,*(t for r in openings for t in r[:2])})
    vs = sorted({c,d,*(t for r in openings for t in r[2:])})
    for l,r in zip(us,us[1:]):
        for a,b in zip(vs,vs[1:]):
            if any(x<(l+r)/2<y and z<(a+b)/2<w for x,y,z,w in openings):
                continue
            center,size = [0.0]*3,[0.0]*3
            for axis,p,q in zip(partition["axes"],((l+r)/2,(a+b)/2,partition["plane"]),(r-l,b-a,2.0)):
                center[axis],size[axis] = p,q
            yield bounds(center,size)


def blocking_geometry(model):
    boxes = dict(model.ASSET_BOUNDS)
    boxes.update({label+" adapter":package for label,package in model.SHAPES["Inline adapter bodies"].items()})
    clearance = {}
    for key,entry in model.SHAPES.items():
        if isinstance(entry,dict) and entry.get("kind") in {"inlet","outlet","rf"}:
            clearance[key] = (entry["center"],entry["size"])
    solids = {}
    for label,package in model.COLLISION_PROXIES.items():
        if label.startswith("2020"):
            solids[label] = bounds(*package)
    for label,partition in model.SHAPES["Route partitions"].items():
        for i,box in enumerate(partition_boxes(partition)):
            solids[f"{label} solid field {i+1}"] = box
    # Covers are omitted from this field. The model has physical pass-throughs
    # at the internal partitions and explicitly modeled panel-side mating faces.
    for i,(y,z) in enumerate(model.CONFIG["fans_yz"],1):
        solids[f"Auxiliary fan {i} rotor envelope"] = bounds((model.W-21.5,y,z),(25,109,109))
    for name in ("PS3","PS4"):
        (x,y,z),(w,d,h) = model.ASSET_BOUNDS[name]
        fan = 86 if name=="PS3" else 82
        solids[name+" original blower envelope"] = bounds((x+w/2-9,y-d*.19,z+h*.22),(14,fan,fan))
    (x,y,z),(w,d,h) = model.ASSET_BOUNDS["PS5"]
    p = model.CATALOG["hardware"]["PS5"]["fan"]
    fy,fz = model.CONFIG["modules"]["PS5"].get("fan_from_front_bottom",p["center_from_front_and_bottom"])
    diameter,thickness = model.CONFIG["modules"]["PS5"].get("fan_size",[p["diameter"],p["thickness"]])
    solids["PS5 original blower envelope"] = bounds((x,y-d/2+fy,z-h/2+min(fz,h-72)),(thickness,diameter,diameter))
    return {"package":{k:bounds(*v) for k,v in boxes.items()},
            "protected":{k:bounds(*v) for k,v in clearance.items()},"solid":solids}


def selected_boxes(field, owners, start, end, family):
    package = {k:v for k,v in field["package"].items() if k not in owners}
    protected = {k:v for k,v in field["protected"].items()
                 if not ((family=="Antenna" or family=="Temperature") and
                         (contains(start,v,2) or contains(end,v,2)))}
    return package | protected | field["solid"]


def _detour(a,b,boxes,margin,limits,padding):
    step = 5
    low = [max(5,math.floor((min(x,y)-padding)/step)*step) for x,y in zip(a,b)]
    high = [min(n-5,math.ceil((max(x,y)+padding)/step)*step) for x,y,n in zip(a,b,limits)]
    sz = [1+math.floor((hi-lo)/step) for lo,hi in zip(low,high)]
    sx,sy,sz_ = sz
    xy,total = sx*sy,math.prod(sz)
    if total<=0:
        return None
    blocked = bytearray(total)
    windows = []
    for lo,hi in boxes:
        rp = margin+step*.52
        imin = [max(0,math.ceil((l-rp-minimum)/step)) for l,minimum in zip(lo,low)]
        imax = [min(n-1,math.floor((r+rp-minimum)/step)) for r,minimum,n in zip(hi,low,sz)]
        if any(l>r for l,r in zip(imin,imax)):
            continue
        windows.append((lo,hi))
        width=imax[0]-imin[0]+1
        flags=b"\1"*width
        for z in range(imin[2],imax[2]+1):
            for y in range(imin[1],imax[1]+1):
                q=z*xy+y*sx+imin[0]
                blocked[q:q+width]=flags

    def coord(index):
        z,rem=divmod(index,xy)
        y,x=divmod(rem,sx)
        return x,y,z

    def point(index):
        return tuple(v+i*step for v,i in zip(low,coord(index)))

    def nodes_near(p):
        near=[round((v-l)/step) for v,l in zip(p,low)]
        options=[]
        for i,j,k in product(range(-2,3),repeat=3):
            x,y,z=near[0]+i,near[1]+j,near[2]+k
            if 0<=x<sx and 0<=y<sy and 0<=z<sz_:
                n=z*xy+y*sx+x
                if not blocked[n]:
                    options.append((math.dist(p,point(n)),n))
        return [n for _,n in sorted(options) if not any(segment_hit(p,point(n),o,margin*.42) for o in windows)][:8]

    starts,goals=nodes_near(a),set(nodes_near(b))
    if not starts or not goals:
        return None
    bgrid=tuple((v-l)/step for v,l in zip(b,low))
    def heuristic(i):
        return sum(abs(p-q) for p,q in zip(coord(i),bgrid))
    min_cost = {n:math.dist(a,point(n))/step for n in starts}
    prev = {n:-1 for n in starts}
    frontier = [(min_cost[n]+heuristic(n)*1.32,n) for n in starts]
    heapq.heapify(frontier)
    found=-1
    scanned=set()
    while frontier and len(scanned)<29000:
        _,i=heapq.heappop(frontier)
        if i in scanned:
            continue
        scanned.add(i)
        if i in goals:
            found=i
            break
        x,y,z=coord(i)
        for allowed,delta in ((x>0,-1),(x<sx-1,1),(y>0,-sx),(y<sy-1,sx),(z>0,-xy),(z<sz_-1,xy)):
            other=i+delta
            if not allowed or blocked[other] or other in scanned:
                continue
            cost=min_cost[i]+1+(.22 if prev[i]>=0 and i-prev[i]!=delta else 0)
            if cost<min_cost.get(other,1e9):
                min_cost[other]=cost
                prev[other]=i
                heapq.heappush(frontier,(cost+heuristic(other)*1.32,other))
    if found<0:
        return None
    vertices=[b]
    while found>=0:
        vertices.append(point(found))
        found=prev[found]
    vertices.append(a)
    vertices.reverse()
    simplified=[a]
    index=0
    # Prune grid stair steps only where the direct segment can retain clearance.
    while index<len(vertices)-1:
        target=len(vertices)-1
        while target>index+1 and any(segment_hit(vertices[index],vertices[target],o,margin)
                                     for o in windows):
            target-=1
        simplified.append(vertices[target])
        index=target
    return simplified


def route_clear(points, boxes, radius, limits):
    margin=radius+1.9
    obstacles=list(boxes.values())
    guide=[tuple(points[0])]
    for p in points[1:-1]:
        if all(5<v<l-5 for v,l in zip(p,limits)) and not any(contains(p,o,margin) for o in obstacles):
            guide.append(tuple(p))
    guide.append(tuple(points[-1]))
    revised=[guide[0]]
    needed=0
    for a,b in zip(guide,guide[1:]):
        if any(segment_hit(a,b,o,margin) for o in obstacles):
            needed+=1
            path=_detour(a,b,obstacles,margin,limits,35) or _detour(a,b,obstacles,margin,limits,80)
            if path:
                revised.extend(path[1:])
                continue
        revised.append(b)
    return revised,needed
