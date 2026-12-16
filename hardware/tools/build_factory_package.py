"""Build the mechanical-only factory package from current geometry.

Factory scope is the outer shell/frame, 26 cell bodies and 26 PC doors.
Electronics, wiring and their assembly remain in the hardware workspace.
"""

import csv
import hashlib
import json
import math
import subprocess
import zipfile
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "factory-package"
H = ROOT / "hardware/deliverables"
VERSION, DATE = "v0.2", "2026-12-16"
ZIP_NAME = "Sharebox26-factory-mechanical-v0.2.zip"
LEGACY_ZIP = "Sharebox26-factory-review-v0.1.zip"
sha = lambda b: hashlib.sha256(b).hexdigest()
old_inventory = {}
if (PACK / "FILES.csv").exists():
    with (PACK / "FILES.csv").open(newline="") as stream:
        old_inventory = {r["相对路径"]: r["SHA256"] for r in csv.DictReader(stream)}
managed = {
    "README.md", "00-scope/加工范围与交付.md",
    "02-materials/STRUCTURE_REQUIREMENTS.md", "02-materials/FACTORY_RFQ.md", "02-materials/COLOR_GROUPS.md",
    "03-assembly/机械试装与交付.md", "04-3d/README.md", "05-feedback/工厂回填与未定参数.md",
}
inputs = []


def source(rel):
    p = ROOT / rel
    raw = p.read_bytes()
    inputs.append({"source": rel, "sha256": sha(raw)})
    return raw


def emit(rel, data):
    path = PACK / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data.encode() if isinstance(data, str) else data)
    managed.add(rel)


def csv_out(rel, header, rows, create_only=False):
    path = PACK / rel
    managed.add(rel)
    if create_only and path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)


model = json.loads(source("hardware/deliverables/H01-layout/layout-model.json"))
scene_source = json.loads(source("hardware/deliverables/H07-assembly/3d-layout/scene.json"))
cells = sorted(model["cells"], key=lambda c: c["id"])
assert len(cells) == 26
assert Counter(c["clear"][2] for c in cells) == {320: 22, 500: 4}
assert model["clear_volume_litres"] == 232
names = {"A": "其他物品", "T": "用户商品", "B": "折叠伞", "C": "纸质笔记本"}
colors = {"A": "蓝", "T": "紫", "B": "绿", "C": "黄"}

mechanical_model = {k: model[k] for k in [
    "version", "units", "cabinet", "depth_budget", "zones", "height_budget", "width_budgets", "bands", "clear_volume_litres"
]}
mechanical_model["scope"] = "Shell/frame, 26 cell bodies, 26 PC doors and mechanical connections only"
mechanical_model["cells"] = [{k: c[k] for k in ["id", "zone", "x", "z", "module_width", "module_height", "clear", "item_limit"]} for c in cells]
emit("01-dimensions/layout-model.json", json.dumps(mechanical_model, ensure_ascii=False, indent=2) + "\n")
for filename in ["H01-layout.svg", "H01-layout.png"]:
    emit("01-dimensions/" + filename, source("hardware/deliverables/H01-layout/" + filename))
emit("02-materials/color-groups.json", source("hardware/deliverables/H02-materials-structure/color-groups.json"))

csv_out("01-dimensions/CELL_DIMENSIONS.csv",
        ["格号", "用途", "门边颜色", "正面左边X_mm", "模数下边离地Z_mm", "模数宽_mm", "模数高_mm",
         "净宽_mm", "净高_mm", "净深_mm", "门面中心离地_mm", "包装宽参考_mm", "包装高参考_mm", "包装深参考_mm", "深向剩余_mm", "尺寸状态"],
        [[c["id"], names[c["zone"]], colors[c["zone"]], c["x"], c["z"], c["module_width"], c["module_height"],
          *c["clear"], c["z"] + c["module_height"]/2, *c["item_limit"], c["clear"][2]-c["item_limit"][2],
          "目标净尺寸，非门叶或下料尺寸；团队后装件只留确认的安装接口"] for c in cells])
types = Counter((c["zone"], c["module_width"], c["module_height"], tuple(c["clear"])) for c in cells)
csv_out("01-dimensions/MODULE_TYPES.csv",
        ["分区", "模数宽_mm", "模数高_mm", "净宽_mm", "净高_mm", "净深_mm", "数量", "加工状态"],
        [[zone,w,h,*clear,n,"门叶尺寸、板厚、孔位、公差由工厂深化后确认"] for (zone,w,h,clear),n in types.items()])
type_lines = "\n".join("| "+zone+" | "+str(w)+"×"+str(h)+" | "+"×".join(map(str,clear))+" | "+str(n)+" |"
                       for (zone,w,h,clear),n in types.items())
emit("01-dimensions/DIMENSIONS.md", """# 外壳、格口与柜门尺寸

> H01-v0.6 · mm；模数不是门叶、内胆外形或下料尺寸。

外形暂估1000 W×600 D×2000 H，底座空舱高400包含在总高内。B01～B04净深500，其余22格约320，数据按320建模。600外深为推导值，须工厂剖面复核。

| 分区/门型 | 单格模数W×H | 目标净空间W×H×D | 数量 |
| --- | --- | --- | --- |
""" + type_lines + """

## 高度与宽度链

从下到上：底座400＋B/C420＋分隔20＋T400＋分隔20＋A420＋顶部协调区320＝2000mm。
对应离地范围：底座0～400、B/C400～820、T840～1240、A1260～1680、顶部1680～2000。
20mm横向分隔是结构预算，不是已选板厚。

- A宽度：50＋4×225＋50＝1000。
- T上排：30＋4×225＋10＋20＋10＋30＝1000；下排：30＋2×460＋20＋30＝1000。
- B/C：30＋2×200＋20＋2×250＋50＝1000。

## 深度及配合

最深B区：门体20＋前部配件预留30＋可用500＋后部预留40＋背部余量10＝暂估外深600。
其余22格可用深度320，较B少180；差额不算商品净深，也不作为工厂额外加工或安装电子器件的空间。
3D暂用平齐外壳；真实板厚、折边、连接、门缝、密封及顶面构造待工厂给图。

26格矩形净体积232L，不代表承重或库存。壁板、折边、安装耳与密封不得占用目标净空间；
锁等团队后装件的安装接口按确认图预留，工厂不安装这些部件。
T区包装深参考320与净深320相同，零余量需团队试装复核；C区B5门洞、A小门高度和T上排10mm安装带同样需复核。

[26格坐标CSV](CELL_DIMENSIONS.csv) · [五类规格CSV](MODULE_TYPES.csv) · [机械模型JSON](layout-model.json) · [矢量图](H01-layout.svg)

![正面与侧面尺寸](H01-layout.png)
""")

allowed_groups = {"shell", "frame", "mounts", "structure", "doors", "clear", "wet"}
boxes = [b for b in scene_source["boxes"]
         if b["group"] in allowed_groups and "模块接口区-" not in b["name"]
         and b["name"] != "节点安装背板占位"]
scene = {
    "version": "SB26-factory-mechanical-v0.2", "date": DATE, "units": "mm",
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

gaps=[
("M01","最终外包络","1000×600×2000暂估，含400底座空舱","总装/三视图/剖面、顶面和检修外包络"),
("M02","材料及表面处理","镀锌钢板＋户外涂层，PC整门","牌号/厚度、框架截面、切口焊口及涂层方案"),
("M03","独立格口柜体","26格，B净深500，其余约320","五类内胆、展开/折弯、实际净空间和门洞"),
("M04","可拆连接","团队后装后螺接入框，不能焊死","安装耳/定位、螺栓防松、前后支承、孔位和公差"),
("M05","柜门材料与配色","PC透明中心，A蓝/T紫/B绿/C黄边","PC厚度/UV、四色样片、边带宽度与工艺"),
("M06","铰链/限位/机械加强","柜门可拆、开闭顺畅","门片/铰链/限位、局部加强及门扫掠图"),
("M07","后装件机械接口","锁等由团队另装，真实图纸另供","按确认部件外形/孔位预留安装面，不采购安装部件"),
("M08","接缝与密封","门、模块、外壳和检修盖防雨","连续密封压合、更换、过孔和检修开口剖面"),
("M09","排水顶面","尽量贴近外壳，向侧后导水","坡度/高差、出口/滴水边、收边和清理路径"),
("M10","雨伞格隔水","B区与纸本、底座空舱实体隔水","可拆接水与清理构造、独立隔水剖面"),
("M11","装入/抽出与试装","26格分别加工，可独立拆换","连接与工具可达性、空件试装记录"),
("M12","尺寸余量","T深向余量0、A小门、C区B5、T上排10mm带","五类门洞/净空间复核；影响目标时先提变更"),
]
csv_out("05-feedback/机械加工参数回填.csv",
        ["编号","项目","已知要求","工厂需回传","拟采用方案","图纸/版本","尺寸影响","工厂负责人","团队确认/日期"],
        [[*g,"","","","",""] for g in gaps],create_only=True)
quote_items=[
("外壳/承力外框/底座空舱","1套"),("A格口柜体","12个"),("B湿伞格柜体/接水隔水结构","4个"),
("C纸本格柜体","4个"),("T小格柜体","4个"),("T大格柜体","2个"),("PC整门/四色边工艺","26扇"),
("固定门框/铰链/限位/机械加强","按图，与门去重"),("安装耳/模块螺接/防松/支承","按确认图"),
("门/模块/检修盖密封","按确认图"),("排水顶面/收边/出口","1套"),("表面处理/防腐","与主体去重"),
("机械图纸/空件试装/机械检查","范围分列"),("包装/运输","是否包含分列"),
("税费","是否已含分列"),("机械范围总价/不含项","不含锁灯电子及接线安装")]
csv_out("05-feedback/机械报价明细.csv",
        ["序号","机械项目","参考数量/口径","确认规格/图纸","数量","单位","单价_CNY","小计_CNY","税费口径","交期","包含/不含项","报价人/日期"],
        [[i,name,qty,*([""]*9)] for i,(name,qty) in enumerate(quote_items,1)],create_only=True)
csv_out("05-feedback/26格机械检查记录.csv",
        ["格号","柜体/柜门图纸版本","净宽实测_mm","净高实测_mm","净深实测_mm","门洞尺寸","柜门开闭/限位","密封/隔水配合",
         "定位/螺接/独立拆换","外观/倒钝/涂层","后装件安装接口","机械问题/整改","检验人/日期","结论"],
        [[c["id"],*([""]*13)] for c in cells],create_only=True)

# Remove only obsolete files recorded in the previous package inventory.
# Modified supplier feedback or unknown files are not silently deleted.
for rel, previous_sha in old_inventory.items():
    if rel in managed or rel in ["SOURCE_MANIFEST.json","FILES.csv"]:
        continue
    path=(PACK/rel).resolve()
    assert path.is_relative_to(PACK.resolve()),rel
    if path.exists():
        if sha(path.read_bytes())!=previous_sha:
            raise RuntimeError("Obsolete package file has user edits; preserve before removing: "+rel)
        path.unlink()
legacy=PACK/LEGACY_ZIP
if legacy.exists():legacy.unlink()
for directory in sorted((p for p in PACK.rglob("*") if p.is_dir()),key=lambda p:len(p.parts),reverse=True):
    if not any(directory.iterdir()):directory.rmdir()

for rel in managed:assert (PACK/rel).exists(),rel
manifest={
    "package":"Sharebox26 factory mechanical-only package", "version":VERSION,"date":DATE,
    "scope":["outer shell/frame","26 cell bodies","26 PC doors","necessary mechanical connections"],
    "team_installs_after_delivery":["locks","sensors","lights","electronics","power","wiring"],
    "status":"mechanical review; detailed manufacturing dimensions remain pending",
    "source_baseline_commit":subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
    "inputs":inputs,"handling":"Geometry and color inputs retained; scene filtered to mechanical-only objects; no electronic files copied.",
}
emit("SOURCE_MANIFEST.json",json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
csv_out("FILES.csv",["相对路径","字节","SHA256"],
        [[rel,(PACK/rel).stat().st_size,sha((PACK/rel).read_bytes())] for rel in sorted(managed)])
with zipfile.ZipFile(PACK/ZIP_NAME,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
    for rel in sorted(managed):archive.write(PACK/rel,"Sharebox26-factory-mechanical-v0.2/"+rel)
print(json.dumps({"package":str(PACK.relative_to(ROOT)),"version":VERSION,"files_in_zip":len(managed),
                  "zip_bytes":(PACK/ZIP_NAME).stat().st_size,"cells":26,"scope":"shell/cell bodies/doors only"},ensure_ascii=False))
