#!/usr/bin/env python3
"""Import genuine FreeRouting SES copper, independently check and render review artifacts."""
import sys,json,math,collections,csv
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
import generate as g
BASE=g.BASE
LAYERS=['F.Cu','B.Cu']

def children(t,k):return [a for a in t[1:] if isinstance(a,list) and a and a[0]==k]
def one(t,k):return children(t,k)[0]
def import_ses(d,folder):
 t=g.sexpr((folder/(d.name+'.ses')).read_text());routes=one(t,'routes');scale=float(one(routes,'resolution')[2]);netout=one(routes,'network_out');r={'wires':[],'vias':[]}
 placement=one(t,'placement');seen={}
 for c in children(placement,'component'):
  pl=one(c,'place');seen[c[1]]=(float(pl[2])/scale,-float(pl[3])/scale)
 for c in d.parts:assert seen[c['ref']]==(c['x'],c['y']),('STALE SES',c['ref'])
 for n in children(netout,'net'):
  name=n[1]
  for w in children(n,'wire'):
   p=one(w,'path');vals=list(map(float,p[3:]));pts=[(vals[i]/scale,-vals[i+1]/scale) for i in range(0,len(vals),2)]
   r['wires'].append((name,p[1],float(p[2])/scale,pts))
  for v in children(n,'via'):r['vias'].append((name,float(v[2])/scale,-float(v[3])/scale,.6))
 from copper import improve
 r=improve(d,r)
 (folder/'ROUTED_COPPER.json').write_text(json.dumps({k:v for k,v in r.items() if k!='ground_triangles'},separators=(',',':')));g.make_board(d,folder,r);return r

def geom_check(d,r):
 from shapely.geometry import box,Point,LineString
 from shapely.strtree import STRtree
 # Geometric copper objects, including unused pads as obstacles. Excludes soldermask/silk/thermal/electrical simulation.
 objs=[]
 for c in d.parts:
  for z in d.pads(c):
   net=z['net'] or f'NC:{c["ref"]}.{z["n"]}';shape=box(z['ax']-z['w']/2,z['ay']-z['h']/2,z['ax']+z['w']/2,z['ay']+z['h']/2)
   for L in LAYERS if z['drill'] else ['F.Cu']:objs.append((L,net,shape,'pad',f'{c["ref"]}.{z["n"]}'))
 for j,(net,L,w,pts) in enumerate(r['wires']):
  for a,b in zip(pts,pts[1:]):
   if a==b:continue
   objs.append((L,net,LineString([a,b]).buffer(w/2,quad_segs=12),'track',str(j)))
 for j,(net,x,y,sz) in enumerate(r['vias']):
  for L in LAYERS:objs.append((L,net,Point(x,y).buffer(sz/2,quad_segs=16),'via',str(j)))
 if r.get('ground_fill'):
  from shapely.geometry import shape
  objs.append(('B.Cu','GND',shape(r['ground_fill']),'zone','GND'))
 parent=list(range(len(objs)))
 def find(i):
  while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
  return i
 def union(a,b):parent[find(a)]=find(b)
 links={};clear=[];edge=[];holes=[]
 for i,(L,net,shape,kind,key) in enumerate(objs):
  if kind in ['pad','via']:
   k=(kind,key)
   if k in links:union(i,links[k])
   else:links[k]=i
  minx,miny,maxx,maxy=shape.bounds
  if min(minx,miny,d.w-maxx,d.h-maxy)<.149:edge.append((L,net,kind,key))
  for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]:
   if shape.distance(Point(x,y))<1.6+.15-.002:holes.append((L,net,kind,key))
 for L in LAYERS:
  ix=[i for i,o in enumerate(objs) if o[0]==L];geoms=[objs[i][2] for i in ix];tree=STRtree(geoms)
  for a,i in enumerate(ix):
   oi=objs[i]
   for b in tree.query(oi[2].buffer(.151)):
    b=int(b)
    if b<=a:continue
    j=ix[b];oj=objs[j];dist=oi[2].distance(oj[2])
    if oi[1]==oj[1]:
     if dist<.002:union(i,j)
    elif dist<.148:
     clear.append(dict(layer=L,net1=oi[1],net2=oj[1],object1=oi[3]+':'+oi[4],object2=oj[3]+':'+oj[4],clearance_mm=round(dist,5)))
 netroots=collections.defaultdict(set)
 for i,o in enumerate(objs):
  if o[3]=='pad' and not o[1].startswith('NC:'):netroots[o[1]].add(find(i))
 unconnected={net:len(roots) for net,roots in netroots.items() if len(roots)>1}
 return dict(checker='Independent Shapely copper geometry; NOT KiCad ERC/DRC',clearance_threshold_mm=.15,comparison_tolerance_mm=.002,clearance_violations=clear,unconnected_nets=unconnected,edge_violations=edge,mounting_hole_violations=holes,copper_objects=len(objs))

def render_board(d,r,folder):
 from PIL import Image,ImageDraw,ImageFont
 S=14;pad=40;im=Image.new('RGB',(round(d.w*S)+2*pad,round(d.h*S)+100+pad),'#081d29');dr=ImageDraw.Draw(im);font=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',14);small=ImageFont.truetype('/System/Library/Fonts/Menlo.ttc',11)
 def xy(x,y):return (round(x*S+pad),round(y*S+pad))
 def rect(bb,fill,outline=None):dr.rectangle([xy(bb[0],bb[1]),xy(bb[2],bb[3])],fill=fill,outline=outline)
 rect((0,0,d.w,d.h),'#0f3e3d','#b4e2cf')
 if r.get('ground_fill'):
  from shapely.geometry import shape
  pp=shape(r['ground_fill']);polys=list(pp.geoms) if hasattr(pp,'geoms') else [pp]
  for poly in polys:
   dr.polygon([xy(x,y) for x,y in poly.exterior.coords],fill='#1b5147')
   for ring in poly.interiors:dr.polygon([xy(x,y) for x,y in ring.coords],fill='#0f3e3d')
 colors={'F.Cu':'#ee735a','In1.Cu':'#a779e9','In2.Cu':'#79b954','B.Cu':'#59b6e5'}
 for L in reversed(LAYERS):
  for net,l,w,pts in r['wires']:
   if l==L:dr.line([xy(x,y) for x,y in pts],fill=colors[L],width=max(1,round(w*S)))
 for net,x,y,sz in r['vias']:
  xx,yy=xy(x,y);rr=sz*S/2;dr.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill='#d2b55c');dr.ellipse((xx-2,yy-2,xx+2,yy+2),fill='#092b2c')
 for c in d.parts:
  bb=g.body(c);bb=(bb[0]+c['x'],bb[1]+c['y'],bb[2]+c['x'],bb[3]+c['y']);rect(bb,None,'#b7d5cc')
  for z in d.pads(c):
   rect((z['ax']-z['w']/2,z['ay']-z['h']/2,z['ax']+z['w']/2,z['ay']+z['h']/2),'#dbb861')
   if z['drill']:
    xx,yy=xy(z['ax'],z['ay']);rr=z['drill']*S/2;dr.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill='#081d29')
  dr.text(xy(c['x'],bb[1]-.3),c['ref'],font=small,fill='#f5f4d8',anchor='mb')
 for x,y in [(4,4),(d.w-4,4),(4,d.h-4),(d.w-4,d.h-4)]:
  xx,yy=xy(x,y);rr=1.6*S;dr.ellipse((xx-rr,yy-rr,xx+rr,yy+rr),fill='#081d29',outline='#efede0',width=2)
 dr.text((pad,im.height-48),f'{d.name} | {d.w} x {d.h} mm | 2 layers | v0.1 DRAFT',fill='#f0f1eb',font=font)
 dr.text((pad,im.height-27),'Copper preview generated from exact board model and imported SES. NOT a fabrication release.',fill='#a7c4c7',font=small)
 im.save(folder/'PCB_PREVIEW.png')
 # Layer SVGs preserve metric dimensions and distinct pads; directly shareable without KiCad installed.
 for L in LAYERS:
  s=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{d.w}mm" height="{d.h}mm" viewBox="0 0 {d.w} {d.h}"><rect width="100%" height="100%" fill="white"/><rect x="0" y="0" width="{d.w}" height="{d.h}" fill="none" stroke="black" stroke-width=".1"/>']
  if L=='B.Cu' and r.get('ground_fill'):
   from shapely.geometry import shape
   pp=shape(r['ground_fill']);polys=list(pp.geoms) if hasattr(pp,'geoms') else [pp]
   for poly in polys:
    path=''
    for ring in [poly.exterior]+list(poly.interiors):
     coords=list(ring.coords);path+='M '+' L '.join(f'{x},{y}' for x,y in coords)+' Z '
    s.append(f'<path d="{path}" fill="#bed6cc" fill-rule="evenodd"/>')
  for net,l,w,pts in r['wires']:
   if l==L:s.append(f'<polyline points="'+ ' '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{colors[L]}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')
  for c in d.parts:
   for z in d.pads(c):
    if L=='F.Cu' or z['drill']:s.append(f'<rect x="{z["ax"]-z["w"]/2}" y="{z["ay"]-z["h"]/2}" width="{z["w"]}" height="{z["h"]}" fill="#a9862c"/>')
  for net,x,y,sz in r['vias']:s.append(f'<circle cx="{x}" cy="{y}" r="{sz/2}" fill="#a9862c"/><circle cx="{x}" cy="{y}" r=".15" fill="white"/>')
  s.append('</svg>');(folder/(L+'.svg')).write_text(''.join(s))

def render_schematic(d,folder):
 from reportlab.pdfgen import canvas
 from reportlab.lib.units import mm
 pdf=canvas.Canvas(str(folder/'SCHEMATIC_REVIEW.pdf'),pagesize=(297*mm,420*mm));pdf.setTitle(d.name+' schematic review')
 def childtext(s,k):return one(s,k)[1]
 for sf in sorted(folder.glob('*.kicad_sch')):
  if sf.stem==d.name:continue
  t=g.sexpr(sf.read_text());title=sf.stem
  pdf.setFont('Helvetica-Bold',12);pdf.drawString(10*mm,408*mm,d.name+' / '+title)
  pdf.setFont('Helvetica',6);pdf.drawString(10*mm,400*mm,'v0.1 DRAFT | Physical pin numbers + global net labels | Verify in KiCad and electrical review before prototype manufacture.')
  libs={l[1]:l for l in one(t,'lib_symbols')[1:]}
  for sym in children(t,'symbol'):
   at=one(sym,'at');x=float(at[1]);y=float(at[2]);ref=next(p[2] for p in children(sym,'property') if p[1]=='Reference');value=next(p[2] for p in children(sym,'property') if p[1]=='Value');lib=libs[one(sym,'lib_id')[1]]
   sub=children(lib,'symbol');pinlist=[]
   for ss in sub:pinlist+=children(ss,'pin')
   h=max(math.ceil(len(pinlist)/2),1)*2.54+5.08
   pdf.setStrokeColorRGB(.12,.25,.29);pdf.setFillColorRGB(.96,.98,.98);pdf.rect((x-11.46)*mm,(420-y-h/2)*mm,22.92*mm,h*mm,fill=1,stroke=1)
   pdf.setFillColorRGB(.02,.12,.16);pdf.setFont('Helvetica-Bold',5);pdf.drawCentredString(x*mm,(420-y+h/2+1)*mm,ref);pdf.setFont('Helvetica',4);pdf.drawCentredString(x*mm,(420-y-h/2-3)*mm,value)
   for p in pinlist:
    px,py=map(float,one(p,'at')[1:3]);num=one(p,'number')[1];name=one(p,'name')[1];xx=x+px;yy=y-py;left=px<0
    pdf.line((x+(-11.46 if left else 11.46))*mm,(420-yy)*mm,xx*mm,(420-yy)*mm)
    pdf.setFont('Helvetica',3.3);pdf.drawString((xx+(.2 if left else -2))*mm,(420-yy+.3)*mm,num)
    pdf.setFont('Helvetica',3.3)
    (pdf.drawString if left else pdf.drawRightString)((x+(-11.1 if left else 11.1))*mm,(420-yy+.1)*mm,name)
  pdf.setStrokeColorRGB(0,.3,.2)
  for wire in children(t,'wire'):
   pts=one(wire,'pts');a=pts[1];b=pts[2];pdf.line(float(a[1])*mm,(420-float(a[2]))*mm,float(b[1])*mm,(420-float(b[2]))*mm)
  for label in children(t,'global_label'):
   x,y,angle=map(float,one(label,'at')[1:]);pdf.setFont('Helvetica',3.3);pdf.setFillColorRGB(.05,.35,.2)
   (pdf.drawRightString if angle==0 else pdf.drawString)(x*mm,(420-y+.25)*mm,label[1])
  from reportlab.pdfbase import pdfmetrics
  from reportlab.pdfbase.ttfonts import TTFont
  if 'Hei' not in pdfmetrics.getRegisteredFontNames():
   pdfmetrics.registerFont(TTFont('Hei','/System/Library/Fonts/STHeiti Medium.ttc',subfontIndex=0))
  pdf.setFont('Hei',3.2);pdf.setFillColorRGB(.15,.2,.35)
  for note in children(t,'text'):
   x,y=map(float,one(note,'at')[1:3]);justify='left'
   for part in one(note,'effects'):
    if isinstance(part,list) and part and part[0]=='justify': justify=part[1]
   (pdf.drawRightString if justify=='right' else pdf.drawString)(x*mm,(420-y+.2)*mm,note[1])
  pdf.showPage()
 pdf.save()

def check_schematic(d,folder):
 matched={};parts={c['ref']:c for c in d.parts}
 for sf in folder.glob('*.kicad_sch'):
  t=g.sexpr(sf.read_text());libcontainer=one(t,'lib_symbols');libs={l[1]:l for l in libcontainer[1:]};labels={};wires={}
  for ll in children(t,'global_label'):
   at=one(ll,'at');labels[(round(float(at[1]),3),round(float(at[2]),3))]=ll[1]
  for ww in children(t,'wire'):
   pts=one(ww,'pts');a=tuple(round(float(v),3) for v in pts[1][1:]);b=tuple(round(float(v),3) for v in pts[2][1:]);wires[a]=b;wires[b]=a
  for sym in children(t,'symbol'):
   ref=next(p[2] for p in children(sym,'property') if p[1]=='Reference');c=parts[ref];at=one(sym,'at');x=float(at[1]);y=float(at[2]);lib=libs[one(sym,'lib_id')[1]];actual={}
   for ss in children(lib,'symbol'):
    for pin in children(ss,'pin'):
     pa=one(pin,'at');pt=(round(x+float(pa[1]),3),round(y-float(pa[2]),3));num=one(pin,'number')[1]
     actual[num]=labels.get(wires.get(pt))
   assert actual=={z['n']:c['pins'].get(z['n']) for z in g.FPS[c['fp']]},(ref,'schematic mismatch',actual,c['pins'])
   assert ref not in matched;matched[ref]=True
 assert set(matched)==set(parts)
 return dict(schematic_components_checked=len(matched),pin_label_netlist_match=True,sexpression_parse=True,native_kicad_load='NOT_RUN',native_erc='NOT_RUN')

def main():
 result={}
 for d,sub in [(g.node(),'node8'),(g.master(),'master-interface')]:
  g.pack(d);folder=BASE/sub;r=import_ses(d,folder);s=check_schematic(d,folder);ge=geom_check(d,r);render_board(d,r,folder);render_schematic(d,folder)
  rr=dict(copper_improvement=r.get('copper_improvement'),components=len(d.parts),nets=len(d.netmap()),wire_paths=len(r['wires']),track_segments=sum(len(w[3])-1 for w in r['wires']),vias=len(r['vias']),**s,**ge)
  (folder/'CHECK_REPORT.json').write_text(json.dumps(rr,indent=2));result[sub]={k:v for k,v in rr.items() if k not in ['clearance_violations','unconnected_nets','edge_violations','mounting_hole_violations']};result[sub].update(clearance_violations=len(ge['clearance_violations']),unconnected_nets=ge['unconnected_nets'],edge_violations=len(ge['edge_violations']),mounting_hole_violations=len(ge['mounting_hole_violations']))
 (BASE/'review'/'CHECK_SUMMARY.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
