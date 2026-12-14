"""Conservative current-track widening and explicit GND copper pour for the review PCB."""
from shapely.geometry import Point,LineString,box,mapping
from shapely.ops import unary_union
from shapely.strtree import STRtree
import shapely
LAYERS=['F.Cu','In1.Cu','In2.Cu','B.Cu']
def shapes(d,r):
 a=[]
 for c in d.parts:
  for z in d.pads(c):
   net=z['net'] or f'NC:{c["ref"]}.{z["n"]}'
   for L in LAYERS if z['drill'] else ['F.Cu']:a.append((L,net,box(z['ax']-z['w']/2,z['ay']-z['h']/2,z['ax']+z['w']/2,z['ay']+z['h']/2)))
 for net,L,w,pts in r['wires']:
  if len(set(pts))>1:a.append((L,net,LineString(pts).buffer(w/2,quad_segs=12)))
 for net,x,y,sz in r['vias']:
  for L in LAYERS:a.append((L,net,Point(x,y).buffer(sz/2,quad_segs=16)))
 return a

def improve(d,r):
 stats={'widened_segments':0,'thermal_vias_added':{},'ground_fill_area_mm2':0}
 # Split only high-current paths into individually sized segments. Never reduce the router's original width.
 power={n for n in d.netmap() if n.startswith('LOCK') and not n.endswith('_ADC')}
 others=[];segments=[]
 for net,L,w,pts in r['wires']:
  if net in power:
   for a,b in zip(pts,pts[1:]):
    if a!=b:segments.append([net,L,w,[a,b]])
  else:others.append((net,L,w,pts))
 r['wires']=others+segments
 for net in sorted(power):
  obs=shapes(d,r);cache={}
  for L in LAYERS:
   geoms=[s for l,n,s in obs if l==L and n!=net];cache[L]=STRtree(geoms)
  for row in segments:
   if row[0]!=net:continue
   _,L,w,pts=row;tree=cache[L]
   for width in [1.2,1.0,.8,.65,.5]:
    if width<=w:break
    shape=LineString(pts).buffer(width/2,quad_segs=16);bounds=shape.bounds
    if min(bounds[0],bounds[1],d.w-bounds[2],d.h-bounds[3])<.2:continue
    if any(shape.distance(Point(x,y))<1.8 for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]):continue
    if any(shape.distance(tree.geometries[int(j)])<.152 for j in tree.query(shape.buffer(.153))):continue
    row[2]=width;stats['widened_segments']+=1;break
 # Add only thermal vias that geometrically fit on all layers; these require tenting/fill process review.
 if d.name.startswith('SB26_NODE'):
  obs=shapes(d,r)
  for c in d.parts:
   if c['fp']!='HTSSOP28_EP':continue
   count=0
   for dx in [-.65,.65]:
    for dy in [-1.2,0,1.2]:
     x=c['x']+dx;y=c['y']+dy;shape=Point(x,y).buffer(.3,quad_segs=16)
     if any(shape.distance(s)<.152 for L,n,s in obs if n!='GND'):continue
     if any(n=='GND' and ((x-xx)**2+(y-yy)**2)<.65**2 for n,xx,yy,sz in r['vias']):continue
     r['vias'].append(('GND',x,y,.6));count+=1
   stats['thermal_vias_added'][c['ref']]=count
 # Preserve a real connected inner GND pour. Remove foreign copper + clearance, drill keepouts and isolated islands.
 obs=shapes(d,r);foreign=[s.buffer(.16,quad_segs=8) for L,n,s in obs if L=='In1.Cu' and n!='GND'];holes=[Point(x,y).buffer(2,quad_segs=24) for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]]
 plane=box(.5,.5,d.w-.5,d.h-.5).difference(unary_union(foreign+holes))
 # Remove sub-0.2 mm copper slivers; repair preserves clearance and avoids unusable zero-width joins.
 plane=plane.buffer(-.1).buffer(.1)
 ground=unary_union([s for L,n,s in obs if L=='In1.Cu' and n=='GND'])
 polys=list(plane.geoms) if hasattr(plane,'geoms') else [plane];polys=[p for p in polys if p.area>1 and p.distance(ground)<.001]
 plane=unary_union(polys).simplify(.005,preserve_topology=True);r['ground_fill']=mapping(plane);stats['ground_fill_area_mm2']=round(plane.area,2)
 triangles=shapely.constrained_delaunay_triangles(plane);r['ground_triangles']=[list(t.exterior.coords)[:-1] for t in triangles.geoms if t.area>.000001];stats['ground_fill_triangles']=len(r['ground_triangles'])
 r['copper_improvement']=stats;return r
