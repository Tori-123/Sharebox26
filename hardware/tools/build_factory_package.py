"""Build the final worker-facing package: one PDF and two 3D files.

Authoring, geometry inputs and visual-review files remain outside the package.
The factory directory has no indices, source tables, metadata or link lists.
"""

import hashlib
import json
import math
import shutil
import subprocess
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader

from factory_pdf import build_pdf

ROOT = Path(__file__).resolve().parents[2]
DATE = "2026-12-16"
WORK = ROOT / "tmp/pdfs/factory-final-work"
PACK = WORK
FACTORY = ROOT / "factory-package"
PDF_NAME = "Sharebox26_工厂加工资料.pdf"
PDF_OUTPUT = ROOT / "output/pdf" / PDF_NAME
ZIP_OUTPUT = ROOT / "output/Sharebox26-factory-final.zip"
managed = set()
WORK.mkdir(parents=True, exist_ok=True)


def source(rel):
    return (ROOT / rel).read_bytes()


def emit(rel, data):
    path = WORK / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)
    managed.add(rel)


tracked_before = [p for p in subprocess.check_output(
    ["git", "ls-files", "-z", "--", "factory-package"], cwd=ROOT).decode().split("\0") if p]
model = json.loads(source("hardware/deliverables/H01-layout/layout-model.json"))
scene_source = json.loads(source("hardware/deliverables/H07-assembly/3d-layout/scene.json"))
assert len(model["cells"]) == 26
assert Counter(c["clear"][2] for c in model["cells"]) == {320: 22, 500: 4}
assert model["clear_volume_litres"] == 232

allowed_groups = {"shell", "frame", "mounts", "structure", "doors", "clear", "wet"}
boxes = [b for b in scene_source["boxes"]
         if b["group"] in allowed_groups and "模块接口区-" not in b["name"]
         and b["name"] != "节点安装背板占位"]
scene = {
    "version": "SB26-factory-mechanical-v0.3", "date": DATE, "units": "mm",
    "scope": "Outer shell/frame, 26 cell bodies, 26 PC doors; no electronics or wiring",
    "status": "Mechanical review only; thickness, mounting, holes and seals remain provisional",
    "cabinet": [1000, 600, 2000], "depth": {"B01-B04": 500, "remaining_22": 320},
    "boxes": boxes, "labels": [l for l in scene_source["labels"] if l["kind"] == "cell"],
    "module_explode_y": scene_source["module_explode_y"],
}
emit("04-3d/scene.json", json.dumps(scene, ensure_ascii=False, indent=2)+"\n")
template = source("hardware/tools/factory_viewer_template.html").decode()
emit("04-3d/cabinet-3d.html", template.replace("__SCENE_JSON__", json.dumps(scene, ensure_ascii=False)))
scad = ["// Sharebox26 factory mechanical-only review model. mm.",
        "// Shell/frame + 26 independent cell bodies + 26 PC doors.",
        "// Thickness, mounting ears, positions and hole details are provisional.",
        "$fn=10; show_shell=false; show_doors=true; show_clear=false; explode_modules=false;"]
for b in boxes:
    color = [int(b["color"][i:i+2],16)/255 for i in (1,3,5)]+[b["opacity"]]
    cond = {"shell":"show_shell", "doors":"show_doors", "clear":"show_clear"}.get(b["group"], "true")
    offset = scene["module_explode_y"].get(b.get("module_id"), 0)
    scad.append("// "+b["name"]+": "+b["note"]+"\nif("+cond+") translate([0,explode_modules ? "+str(offset)+
                " : 0,0]) color("+str(color)+") translate("+str(b["origin"])+") cube("+str(b["size"])+");")
emit("04-3d/cabinet-layout.scad", "\n".join(scad)+"\n")

# Use a standard orthographic engineering renderer, with no photo editing.
font_path = "/System/Library/Fonts/STHeiti Medium.ttc"
faces_idx = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]


def project(p, exploded=False):
    x,y,z = p[0]-500,p[1]-300,p[2]-1000
    a,b,s = math.radians(25), math.radians(15), .49
    u,v = math.cos(a)*x-math.sin(a)*y,math.sin(a)*x+math.cos(a)*y
    return 565+s*u, 800-s*(math.cos(b)*z-math.sin(b)*v), math.cos(b)*v+math.sin(b)*z


def render(rel, exploded=False):
    img=Image.new("RGB",(1600,1600),"#f5f8fb")
    draw=ImageDraw.Draw(img,"RGBA")
    def text(x,y,s,size=22,color="#24495e"):
        draw.text((x,y),s,font=ImageFont.truetype(font_path,size),fill=color)
    text(60,40,"Sharebox26 · "+("机械模块分解" if exploded else "工厂机械组合图"),38)
    text(62,102,"仅外壳、26格柜体、26扇柜门及机械连接",26)
    text(62,145,"雨伞净深500 mm / 其余约320 mm · 外形1000×600×2000 mm暂估",22)
    faces=[]
    for box in boxes:
        if box["group"]=="clear":continue
        x,y,z=box["origin"];w,d,h=box["size"]
        if exploded and box.get("module_id"):y+=scene["module_explode_y"][box["module_id"]]
        vertices=[project([x+i*w,y+j*d,z+k*h]) for i,j,k in [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]
        for face in faces_idx:
            faces.append((sum(vertices[i][2] for i in face)/4,[(vertices[i][0],vertices[i][1]) for i in face],box))
    for _,pts,box in sorted(faces,key=lambda f:f[0],reverse=True):
        rgb=tuple(int(box["color"][i:i+2],16) for i in (1,3,5))
        draw.polygon(pts,fill=(*rgb,int(255*box["opacity"])),outline=(*rgb,min(180,int(255*box["opacity"])+50)))
    for label in scene["labels"]:
        point=list(label["point"])
        if exploded:point[1]+=scene["module_explode_y"][label["module_id"]]
        x,y,_=project(point)
        draw.text((x,y),label["text"],font=ImageFont.truetype(font_path,13),fill="#23485e",anchor="mm")
    for i,(color,label) in enumerate([("#4387bf","A：其他物品12格"),("#9560bf","T：用户商品6格"),
                                     ("#32956c","B：折叠伞4格"),("#d4a23b","C：纸本4格"),
                                     ("#667f91","整体承力外框（占位）"),("#cc9566","模块螺接位置（占位）")]):
        y=330+i*68
        draw.rectangle((1090,y,1110,y+20),fill=color)
        text(1125,y-2,label,20)
    text(60,1460,"工厂交付机械空件；锁、灯、内部电子器件与接线由团队后装。",23)
    text(60,1500,"板厚、框架、安装耳、螺接点及密封为示意，正式孔位/公差/展开图待确认。",22)
    text(60,1540,"分解位移只表达可拆关系，不是已确认的抽出净距。",22)
    path=PACK/rel;path.parent.mkdir(parents=True,exist_ok=True);img.save(path);managed.add(rel)


render("04-3d/cabinet-mechanical.png")
render("04-3d/modules-exploded.png", True)
clear_boxes=[b for b in boxes if b["group"]=="clear"]
conflicts=[]
for c in clear_boxes:
    for b in boxes:
        if b["group"]=="clear":continue
        if all(min(c["origin"][i]+c["size"][i],b["origin"][i]+b["size"][i])-max(c["origin"][i],b["origin"][i])>.01 for i in range(3)):
            conflicts.append([c["name"],b["name"]])
assert not conflicts, conflicts
emit("04-3d/MODEL_CHECK.json", json.dumps({
    "scope":"mechanical-only", "cells":26,"doors":26,"depths":{"500":4,"320":22},
    "clear_volume_litres":232,"electronics_included":False,"wire_routes_included":False,
    "placeholder_solids_intersecting_target_clear_space":conflicts,
    "status":"Digital checks only; physical parts, mounting, structure and waterproofing remain unverified"
},ensure_ascii=False,indent=2)+"\n")


# Render the engineering SVG with self-contained factory labels; source stays intact.
svg = source("hardware/deliverables/H01-layout/H01-layout.svg").decode()
svg = svg.replace("设备 / 检修底座", "底座空舱 / 检修预留")
svg = svg.replace("400 mm · 湿区与设备舱隔离待H02复核", "400 mm · 底座空舱须结构隔水")
svg = svg.replace("中层用户商品上移；下层B/C并列各2×2", "上A12 / 中T6 / 下层B4＋C4")
root_svg = ET.fromstring(svg)
diagram = Image.new("RGB", (1800,1420), "white")
pen = ImageDraw.Draw(diagram)
for element in root_svg:
    tag = element.tag.rsplit("}",1)[-1]
    a = element.attrib
    def num(key, default=0):
        value = a.get(key, str(default))
        return (1800 if key == "width" else 1420) if value == "100%" else float(value)
    if tag == "rect":
        x,y = num("x"),num("y")
        pen.rounded_rectangle((x,y,x+num("width"),y+num("height")), radius=num("rx"),
                              fill=a.get("fill","black"), outline=a.get("stroke"), width=max(1,round(num("stroke-width",1))))
    elif tag == "line":
        pen.line((num("x1"),num("y1"),num("x2"),num("y2")),fill=a.get("stroke","black"),width=max(1,round(num("stroke-width",1))))
    elif tag == "text":
        anchor = {"middle":"ms","end":"rs"}.get(a.get("text-anchor"),"ls")
        pen.text((num("x"),num("y")),"".join(element.itertext()),font=ImageFont.truetype(font_path,round(num("font-size",20))),fill=a.get("fill","black"),anchor=anchor)
    else:
        raise ValueError("Unsupported dimension SVG element: "+tag)
diagram.crop((70,150,1140,1270)).save(WORK/"dimension-crop.png")
with Image.open(WORK/"04-3d/cabinet-mechanical.png") as img:
    img.crop((220,240,1030,1390)).save(WORK/"hero-crop.png")
with Image.open(WORK/"04-3d/modules-exploded.png") as img:
    img.crop((240,240,1050,1390)).save(WORK/"exploded-crop.png")
build_pdf(PDF_OUTPUT, model, {
    "hero": WORK/"hero-crop.png",
    "dimension": WORK/"dimension-crop.png",
    "exploded": WORK/"exploded-crop.png",
})
reader = PdfReader(PDF_OUTPUT)
pages = len(reader.pages)
assert pages == 7, f"Expected 7 intentional pages, got {pages}; inspect layout before publishing."
assert not any(p.get("/Annots") for p in reader.pages), "PDF must not navigate to external files."
for i, page in enumerate(reader.pages, 1):
    assert page.extract_text().strip(), f"Page {i} has no extractable text"

# Publish only the deliverables that factory workers need to open.
destinations = {
    PDF_NAME: PDF_OUTPUT,
    "3d-model/cabinet-3d.html": WORK/"04-3d/cabinet-3d.html",
    "3d-model/cabinet-layout.scad": WORK/"04-3d/cabinet-layout.scad",
}
for rel, src in destinations.items():
    dst = FACTORY/rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src,dst)
# Remove previous package files only when their original tracked bytes match.
for rel in tracked_before:
    path = ROOT/rel
    local = path.relative_to(FACTORY).as_posix()
    if local in destinations or not path.exists():
        continue
    previous = subprocess.check_output(["git","show","HEAD:"+rel],cwd=ROOT)
    if path.read_bytes() != previous:
        raise RuntimeError("Previous package file has user edits; preserve before removing: "+rel)
    path.unlink()
for directory in sorted((p for p in FACTORY.rglob("*") if p.is_dir()), key=lambda p:len(p.parts),reverse=True):
    if not any(directory.iterdir()):
        directory.rmdir()
actual = {p.relative_to(FACTORY).as_posix() for p in FACTORY.rglob("*") if p.is_file()}
assert actual == set(destinations), ("Unexpected factory files", actual-set(destinations))

ZIP_OUTPUT.parent.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(ZIP_OUTPUT,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
    for rel in sorted(destinations):
        archive.write(FACTORY/rel,"Sharebox26-factory-final/"+rel)
print(json.dumps({
    "factory_files":sorted(destinations),"pdf_pages":pages,"external_file_links":0,
    "pdf_output":str(PDF_OUTPUT.relative_to(ROOT)),
    "archive":str(ZIP_OUTPUT.relative_to(ROOT)),
    "archive_bytes":ZIP_OUTPUT.stat().st_size,
    "net_depths":"B01-B04=500mm; remaining 22=320mm",
},ensure_ascii=False))
