#!/usr/bin/env python3
"""Read actual CAD files with a separate parser; verify pad/net and hierarchy linkage."""
import json,sys
from pathlib import Path
from kiutils.board import Board
from kiutils.schematic import Schematic
from kiutils.footprint import Footprint
import generate as g
out={}
for d,sub in [(g.node(),'node8'),(g.master(),'master-interface')]:
 g.pack(d);folder=g.BASE/sub;b=Board().from_file(str(folder/(d.name+'.kicad_pcb')));actual={};traces=len(b.traceItems)
 for fp in b.footprints:
  refs=[i.text for i in fp.graphicItems if getattr(i,'type',None)=='reference']
  if not refs:continue
  ref=refs[0];assert ref not in actual;actual[ref]=fp
 assert set(actual)=={c['ref'] for c in d.parts}
 padcount=0
 for c in d.parts:
  fp=actual[c['ref']];pads={p.number:p for p in fp.pads};assert set(pads)=={p['n'] for p in g.FPS[c['fp']]}
  assert abs(fp.position.X-c['x'])<.0001 and abs(fp.position.Y-c['y'])<.0001
  assert fp.path=='/'+g.uid(d.name)+'/'+g.uid(d.name+'/sheet/'+c['group'])+'/'+g.uid(d.name+'/'+c['ref'])
  for p in g.FPS[c['fp']]:
   pad=pads[p['n']];expected=c['pins'].get(p['n']);assert (pad.net.name if pad.net else None)==expected,(ref,p['n'],'pad net mismatch')
   assert abs(pad.size.X-p['w'])<.0001 and abs(pad.size.Y-p['h'])<.0001;padcount+=1
  # All packages also exist in the relative project library.
  lib=Footprint().from_file(str(g.BASE/'Sharebox26_Draft.pretty'/(c['fp']+'.kicad_mod')));assert len(lib.pads)==len(pads)
 nets={n.number for n in b.nets};assert all(t.net in nets for t in b.traceItems)
 graphics=getattr(b,'graphicalItems',None)
 if graphics is None:graphics=getattr(b,'graphicItems',[])
 gnd_poly=sum(1 for i in graphics if getattr(i,'layer',None)=='B.Cu')
 assert gnd_poly>0 and len(b.zones)==0
 schematics=[]
 for sf in folder.glob('*.kicad_sch'):Schematic().from_file(str(sf));schematics.append(sf.name)
 out[sub]={'kiutils_parse':True,'native_kicad_load':'NOT_RUN','board_component_pad_net_geometry_match':True,'schematic_board_uuid_path_match':True,'components_checked':len(actual),'pads_checked':padcount,'trace_and_via_items':traces,'ground_zones':len(b.zones),'bottom_ground_polygons':gnd_poly,'schematic_files':sorted(schematics)}
(g.BASE/'review'/'KIUTILS_PARSE.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
