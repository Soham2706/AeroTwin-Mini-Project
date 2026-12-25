"""User-defined waypoint, convex-area survey and perimeter route profiles."""
import math
import numpy as np
from backend.coordinates import EARTH_RADIUS, local_to_geographic

PROFILES = {"waypoint": "Waypoint flight", "survey": "Area survey", "surveillance": "Perimeter observation"}


def _local(points):
    origin = points[0]
    lat0, lon0 = np.radians([origin["latitude"], origin["longitude"]])
    latitude = np.radians([p["latitude"] for p in points])
    longitude = np.radians([p["longitude"] for p in points])
    dx = ((longitude-lon0+np.pi)%(2*np.pi)-np.pi)*EARTH_RADIUS*np.cos(lat0)
    dy = (latitude-lat0)*EARTH_RADIUS
    return np.column_stack((dx,dy))


def build_profile(points, profile="waypoint", spacing=2.0):
    points = [dict(p) for p in points]
    if profile not in PROFILES:
        raise ValueError("Unknown mission profile")
    if profile == "waypoint":
        if len(points)<2: raise ValueError("Choose at least two waypoints.")
        return points
    if len(points)<3:
        raise ValueError("Choose at least three boundary points in order.")
    if _same(points[0],points[-1]):
        points=points[:-1]
    if len(points)<3:
        raise ValueError("Choose three distinct boundary points.")
    if profile=="surveillance":
        return [*points,dict(points[0])]
    if not math.isfinite(spacing) or spacing<.5:
        raise ValueError("Survey line spacing must be at least 0.5 m.")
    xy=_local(points)
    edges=np.roll(xy,-1,axis=0)-xy
    if np.any(np.linalg.norm(edges,axis=1)<=.1):
        raise ValueError("Survey boundary points must be distinct.")
    shifted=np.roll(edges,-1,axis=0)
    cross=edges[:,0]*shifted[:,1]-edges[:,1]*shifted[:,0]
    if not (np.all(cross>1e-5) or np.all(cross< -1e-5)):
        raise ValueError("Select a convex survey area, clicking its corners around the perimeter.")
    orientation = 1 if cross[0]>0 else -1
    for vertex, edge in zip(xy, edges):
        relative=xy-vertex
        sides=orientation*(edge[0]*relative[:,1]-edge[1]*relative[:,0])
        if np.any(sides < -1e-6):
            raise ValueError("Survey boundary must be a simple convex polygon.")
    lo,hi=float(xy[:,1].min()),float(xy[:,1].max())
    span=hi-lo
    if span<.5: raise ValueError("Survey area is too narrow.")
    strips=max(1,int(math.ceil(span/spacing)))
    if strips>100: raise ValueError("Survey is too large; increase spacing or choose a smaller boundary.")
    ys=np.linspace(lo+span/(2*strips),hi-span/(2*strips),strips)
    path=[]
    for i,y in enumerate(ys):
        xs=[]
        for a,b in zip(xy,np.roll(xy,-1,axis=0)):
            if min(a[1],b[1])<=y<max(a[1],b[1]):
                xs.append(float(a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1])))
        if len(xs)!=2 or max(xs)-min(xs)<=.1: continue
        ends=[[min(xs),y],[max(xs),y]]
        path.extend(ends if i%2==0 else ends[::-1])
    if len(path)<2: raise ValueError("Could not construct a survey path.")
    geo=local_to_geographic(path,points[0])
    z=float(points[0]["altitude"])
    return [{"latitude":float(lat),"longitude":float(lon),"altitude":z} for lat,lon in geo]


def _same(a,b):
    return all(abs(float(a[k])-float(b[k]))<1e-8 for k in ("latitude","longitude","altitude"))
