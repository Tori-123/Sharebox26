"""Build a review-only 3D cabinet layout from the authoritative H01 model.

No electrical design, PCB geometry or procurement parameters are modified.
Python standard library + Pillow; HTML viewer has no external dependencies.
"""

import csv
import html
import json
import math
from collections import Counter
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent
MODEL = json.loads((OUT.parents[1] / "H01-layout/layout-model.json").read_text())
MAP = json.loads((OUT.parents[1] / "H03-lock-control/channel-map.json").read_text())
CELLS = MODEL["cells"]
assert len(CELLS) == 26
assert Counter(c["clear"][2] for c in CELLS) == {320: 22, 500: 4}
COLORS = {"A": "#4387bf", "T": "#9560bf", "B": "#32956c", "C": "#d4a23b"}
boxes, routes, labels, clear_boxes = [], [], [], []
MODULE_ID = None


def box(name, group, origin, size, color, opacity=1, note="示意占位，尺寸与固定待复核"):
    item = dict(name=name, group=group, origin=origin, size=size, color=color,
                opacity=opacity, note=note, module_id=MODULE_ID)
    boxes.append(item)
    return item


def wire(name, group, points, color, note="中心线路径示意；不是成品线束长度或线径"):
    routes.append(dict(name=name, group=group, points=points, color=color, note=note))


# X is left/right, Y front/back, Z height. Drawing thicknesses are placeholders.
box("左侧板", "shell", [0, 0, 0], [4, 600, 2000], "#a4b7c6", .24)
box("右侧板", "shell", [996, 0, 0], [4, 600, 2000], "#a4b7c6", .24)
box("后板", "shell", [0, 596, 0], [1000, 4, 2000], "#b4c3cd", .14)
box("排水顶面占位", "shell", [0, 0, 1994], [1000, 600, 6], "#7f9bab", .6,
    "这里只表示顶面占位；真实坡度、滴水边、出口与外包络待工厂设计")
box("标识区", "shell", [0, 8, 1680], [1000, 12, 310], "#dbe5eb", .8)
box("底板", "shell", [0, 0, 0], [1000, 600, 6], "#91a6b6", .8)
box("干舱上方连续隔水层", "structure", [4, 20, 390], [992, 572, 10], "#688b9a", .9,
    "湿区与设备舱须实体隔离；本图不是防水剖面或IP等级证明")
for x in [10, 976]:
    for y in [14, 572]:
        box("整体承力外框立柱占位", "frame", [x,y,400], [14,14,1280], "#667f91", .85,
            "金属外框先完成焊接及表面处理；型材、厚度与承载待工厂核对")
for z in sorted({c["z"] for c in CELLS}):
    box("模块前安装横梁占位", "frame", [24,15,z-3], [952,12,6], "#667f91", .85,
        "每排连接位置示意；连接截面、后支承和安装跨度待设计")

for c in CELLS:
    MODULE_ID = c["id"]
    x, z, w, h = c["x"], c["z"], c["module_width"], c["module_height"]
    cw, ch, depth = c["clear"]
    color = COLORS[c["zone"]]
    rear = 50 + depth
    box(c["id"] + "底层/隔板", "structure", [x + 3, 30, z + 5], [w - 6, depth + 25, 3], "#b5c6d0", .5)
    box(c["id"] + "净深后挡面", "structure", [x + 3, rear, z + 8], [w - 6, 3, h - 16], color, .22)
    box(c["id"] + "侧隔板", "structure", [x, 30, z + 5], [3, depth + 25, h - 10], "#b5c6d0", .35)
    box(c["id"] + "独立模块右壁", "structure", [x+w-3,30,z+5], [3,depth+25,h-10], "#b5c6d0", .35)
    box(c["id"] + "独立模块顶板", "structure", [x+3,30,z+h-5], [w-6,depth+25,3], "#b5c6d0", .35)
    for px, pz in [(x+6,z+8),(x+w-22,z+8),(x+6,z+h-16),(x+w-22,z+h-16)]:
        box(c["id"] + "安装耳及螺接位置", "mounts", [px,14,pz], [16,12,8], "#cc9566", .95,
            "模块可拆螺接已确认；位置、形状、数量、规格均为待工厂校核的示意，不是孔位图")
    # An intact PC door, with color on the perimeter and a clear center.
    box(c["id"] + "整片透明PC门", "doors", [x + 4, 8, z + 4], [w - 8, 4, h - 8], color, .10)
    for sx, sz, sw, sh in [(x + 4, z + 4, w - 8, 9), (x + 4, z + h - 13, w - 8, 9),
                           (x + 4, z + 13, 9, h - 26), (x + w - 13, z + 13, 9, h - 26)]:
        box(c["id"] + "同色边带", "doors", [sx, 6, sz], [sw, 3, sh], color, .8,
            "同一片PC的边缘示意，不是独立金属门框；边宽与工艺待确认")
    clear = dict(id=c["id"], origin=[x + (w - cw) / 2, 50, z + 15], size=[cw, depth, ch])
    clear_boxes.append(clear)
    box(c["id"] + "可用净空间", "clear", clear["origin"], clear["size"], color, .10,
        f"W×H×D = {cw}×{ch}×{depth} mm；目标包络，未实测")
    box("LED-" + c["id"], "lighting", [x + (w - (cw - 40)) / 2, 29, z + h - 12],
        [cw - 40, 13, 6], "#efbd5a", 1, "可拆灯槽/柔光罩占位；灯带固定白光，电压及功率未选")
    box("LOCK-" + c["id"], "locks", [x + w - 23, 24, z + h - 40], [18, 18, 26], "#475361", .95,
        "XG07B金属12V；图形为占位符，非厂家真实外形/孔位")
    box("SENSOR-" + c["id"], "locks", [x + 12, 24, z + h - 24], [7, 8, 10], "#749e91", .95,
        "独立门位置传感器占位，准确型号与安装间隙待定；扣合反馈仅预留")
    for name, px, pz, color in [("LOCK",x+w-20,z+h-33,"#cc6350"),
                                ("DOOR",x+9,z+h-25,"#3975c6"),
                                ("LED",x+w-24,z+h-13,"#de9d2c")]:
        box(c["id"]+"模块接口区-"+name, "mounts", [px,rear+5,pz], [12,12,8], color, 1,
            "功能接口占位；不规定实际壳体、针位或数量。需干燥、可触及、防误插和应力释放；规格待确认")
    labels.append(dict(text=c["id"], point=[x + w / 2, 0, z + h / 2], kind="cell", module_id=c["id"]))
    if c["zone"] == "B":
        box("TRAY-" + c["id"], "wet", [x + 6, 45, z + 8], [w - 12, 505, 4], "#62ad9d", .9,
            "可拆湿伞托盘示意，在目标净空间下方；边缘、坡度、出水口待复核")
        wire("DRAIN-" + c["id"], "wet", [[x + 20, 60, z + 10], [-25, 60, z + 10], [-25, 60, 405]], "#398e93",
             "独立湿区向柜外侧排水方向占位，不进入底部设备舱；真实水路需工厂剖面")

MODULE_ID = None
# Dry base, rear vertical board rail; front lower area reserved for servicing.
box("节点安装背板占位", "structure", [35, 475, 155], [930, 4, 160], "#96aab7", .55,
    "竖装背板示意；厚度、刚度、紧固及防腐待工厂校核")
for i, x in enumerate([55, 285, 515, 745], 1):
    box(f"NODE-{i:02} / STM32G071RBT7", "electronics", [x, 465, 170], [180, 1.6, 130], "#277b63", 1,
        "H04节点板180×130 mm现有板框；安装朝向与离板/端子空间暂定")
    for j in range(8):
        box(f"NODE-{i:02}端子{j+1}", "electronics", [x + 10 + j * 20, 447, 278], [14, 18, 15], "#356a52", 1)
    labels.append(dict(text=f"N{i:02}", point=[x + 90, 438, 230], kind="part"))
box("主控转接板", "electronics", [310, 100, 120], [80, 65, 1.6], "#258270", 1,
    "H04现有板框80×65 mm；主控开发板固定及连接器伸出待核对")
box("ESP32-S3-DevKitC-1U-N16R8", "electronics", [320, 110, 128], [60, 25, 14], "#315a68", 1,
    "主控型号已确认；本体图形仅占位，真实外形以实物/厂家图为准")
labels.append(dict(text="ESP32 + MASTER", point=[350, 90, 155], kind="part"))
box("12V→5V主控降压", "electronics", [420, 100, 85], [70, 50, 28], "#5e8397", 1)
box("低压总保护/分支配电", "power", [590, 80, 65], [200, 80, 65], "#bb7750", 1,
    "控制、锁、照明分支；保险、端子与线径按H05最终电流选择，图中尺寸暂定")
box("照明定时/功率开关/三档选择", "power", [65, 95, 85], [155, 75, 65], "#a88e42", 1,
    "自动/关/常亮；低压器件占位，额定值须按最终灯带复核")
box("成品12V电源（柜外干燥位置）", "external", [1110, 420, 80], [170, 90, 65], "#778895", .95,
    "功率、真实外形、现场位置及防雨安装待定；柜内只画低压直流，不设计市电接线")
labels.append(dict(text="12V PSU*", point=[1195, 410, 160], kind="part"))
wire("PSU→低压配电", "power", [[1110, 465, 110], [980, 465, 110], [980, 120, 110], [790, 120, 110]], "#cc6350")
wire("配电→5V降压→主控", "power", [[590, 120, 110], [455, 120, 110], [455, 125, 130], [390, 125, 130]], "#cc6350")
wire("配电→统一照明开关", "lighting", [[590, 120, 95], [590, 200, 95], [145, 200, 95], [145, 170, 115]], "#de9d2c")
wire("RS485主干", "signal", [[350, 165, 130], [350, 420, 130], [145, 420, 130], [145, 420, 320],
                                      [375, 420, 320], [605, 420, 320], [835, 420, 320]], "#3975c6",
     "非隔离RS-485菊花链，主控→01→02→03→04；终端/参考地/短支线按H04核对")
wire("独立GRANT许可线槽", "signal", [[350, 165, 125], [350, 400, 125], [145, 400, 125],
                                           [145, 400, 338], [835, 400, 338]], "#8870b3",
     "主控到各节点独立许可，四节点线成束示意；不与RS485 A/B混接")
for i, x in enumerate([145, 375, 605, 835], 1):
    wire(f"节点{i:02}控制/锁供电", "power", [[690, 160, 105], [690, 510, 105], [x, 510, 105], [x, 470, 290]], "#cc6350",
         "控制与锁为独立正极支路，图中同路由并列表达；GND回线按H05核算")
    wire(f"RS485节点{i:02}短支线", "signal", [[x, 420, 320], [x, 447, 293]], "#3975c6")

by_id = {c["id"]: c for c in CELLS}
for m in MAP["cells"]:
    c = by_id[m["cell_id"]]
    x, z, w, h = c["x"], c["z"], c["module_width"], c["module_height"]
    nx = [145, 375, 605, 835][int(m["node_id"]) - 1]
    end = [x + w - 14, 32, z + h - 27]
    wire("LOCK-" + c["id"], "power", [[nx, 470, 290], [980, 580, 340], [980, 580, end[2]],
                                           [end[0], 580, end[2]], end], "#cc6350")
    wire("FEEDBACK-" + c["id"], "signal", [[nx, 470, 285], [18, 565, 345], [18, 565, z + h - 19],
                                                [x + 15, 565, z + h - 19], [x + 15, 32, z + h - 19]], "#3975c6")
    wire("LED-FEED-" + c["id"], "lighting", [[145, 170, 115], [955, 580, 350], [955, 580, z + h - 9],
                                                [x + w - 18, 580, z + h - 9], [x + w - 18, 35, z + h - 9]], "#de9d2c",
         "灯带逐格并联、统一开关；额定电压及功率未定，路由仅示意")

offsets = {c["id"]: -260-c["x"]*.16-c["z"]*.05 for c in CELLS}
scene = dict(version="SB26-3D-v0.2", date="2026-12-16", units="mm", layout=MODEL["version"],
             status="concept review only; not fabrication geometry or electrical routing release",
             axes="X left-right; Y front-back; Z up", cabinet=[1000, 600, 2000],
             depth={"B01-B04": 500, "A/C/T remaining 22": 320}, boxes=boxes, routes=routes, labels=labels, module_explode_y=offsets,
             assumptions=["600mm common exterior depth is provisional, driven by B cells", "Only node/master board outlines reflect current H04 dimensions",
                          "Other component, sheet, channel, lock and sensor geometry is placeholder", "PSU outside in protected dry location; LED voltage unselected"])
(OUT / "scene.json").write_text(json.dumps(scene, ensure_ascii=False, indent=2) + "\n")
with (OUT / "COMPONENT_PLACEMENT.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["名称", "类别", "X_mm", "Y_mm", "Z_mm", "宽X", "深Y", "高Z", "状态"])
    for b in boxes:
        if b["group"] in ["electronics", "power", "external"]:
            w.writerow([b["name"], b["group"], *b["origin"], *b["size"], b["note"]])
with (OUT / "ROUTING_CONCEPT.csv").open("w", newline="") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow(["线路", "组别", "三维中心线坐标_mm", "边界"])
    for r in routes: w.writerow([r["name"], r["group"], json.dumps(r["points"]), r["note"]])

# Simple orthographic renderer shared in spirit with the dependency-free viewer.
def vertices(b):
    x, y, z = b["origin"]; w, d, h = b["size"]
    return [(x + a*w, y + k*d, z + c*h) for a, k, c in [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]]


FACES = [(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
FONT = "/System/Library/Fonts/STHeiti Medium.ttc"


def font(n): return ImageFont.truetype(FONT, n)


def project(p, yaw, pitch, scale, center):
    x, y, z = p; x -= 500; y -= 300; z -= 1000
    a, b = math.radians(yaw), math.radians(pitch)
    u, v = math.cos(a)*x-math.sin(a)*y, math.sin(a)*x+math.cos(a)*y
    return (center[0]+scale*u, center[1]-scale*(math.cos(b)*z-math.sin(b)*v), math.cos(b)*v+math.sin(b)*z)


def render(name, yaw, service=False, exploded=False):
    img = Image.new("RGB", (1800, 1800), "#f5f8fb")
    draw = ImageDraw.Draw(img)
    draw.text((65, 40), "Sharebox26 · " + ("分格预装／模块分解" if exploded else "检修侧／电路与线槽" if service else "正面三维布置草图"), font=font(42), fill="#173b51")
    draw.text((68, 106), "B区4格净深500 mm · 其余22格约320 mm · 外形暂估1000×600×2000 mm", font=font(25), fill="#526f82")
    center = (760, 890); scale = .63; pitch = 15
    def proj(p): return project(p, yaw, pitch, scale, center)
    faces = []
    for b in boxes:
        if b["group"] == "clear" or (service and b["group"] in ["shell", "doors"]): continue
        origin = list(b["origin"])
        if exploded and b.get("module_id"): origin[1] += offsets[b["module_id"]]
        v = [proj(p) for p in vertices(dict(b, origin=origin))]
        for idx, face in enumerate(FACES):
            pts = [(v[i][0], v[i][1]) for i in face]
            faces.append((sum(v[i][2] for i in face)/4, pts, b, idx))
    for _, pts, b, idx in sorted(faces, reverse=True, key=lambda f: f[0]):
        overlay = Image.new("RGBA", img.size, (0,0,0,0)); d = ImageDraw.Draw(overlay)
        color = b["color"]
        opacity = b["opacity"] if not service else min(b["opacity"], .38) if b["group"] == "structure" else b["opacity"]
        rgb = tuple(int(color[i:i+2],16) for i in (1,3,5))
        d.polygon(pts, fill=(*rgb,int(255*opacity)), outline=(*rgb, min(160,int(255*opacity)+55)))
        img = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(img)
    # All routes visible in service view; only common bus/power and light strips in overall.
    for r in routes:
        if exploded: continue
        if not service and r["name"].startswith(("LOCK-", "FEEDBACK-", "LED-FEED-")): continue
        points = [(proj(p)[0], proj(p)[1]) for p in r["points"]]
        draw.line(points, fill=r["color"], width=2 if service else 3)
    for l in labels:
        if service and l["kind"] == "cell": continue
        point = list(l["point"])
        if exploded and l.get("module_id"): point[1] += offsets[l["module_id"]]
        px, py, _ = proj(point)
        draw.text((px, py), l["text"], font=font(14 if l["kind"] == "cell" else 16), fill="#183d52", anchor="mm")
    if service:
        legend = [("#cc6350", "红：12V供电／独立锁线"), ("#3975c6", "蓝：RS-485／门反馈，分槽"),
                  ("#8870b3", "紫：独立GRANT许可"), ("#de9d2c", "金：照明并联支路，电压待选"),
                  ("#398e93", "青：湿伞向柜外排水方向"), ("#277b63", "N01–N04：四块180×130节点板")]
    else:
        legend = [(COLORS["A"], "A／其他物品12格／净深320"), (COLORS["T"], "T／用户商品6格／净深320"),
                  (COLORS["B"], "B／折叠伞4格／净深500"), (COLORS["C"], "C／纸本4格／净深320"),
                  ("#efbd5a", "每格内顶前部：可拆灯槽＋柔光罩"), ("#277b63", "底部400高：干燥设备／检修舱")]
    for i, (color, text) in enumerate(legend):
        y = 300 + i*76
        draw.rectangle((1230,y,1250,y+20), fill=color)
        draw.text((1265,y-3),text,font=font(20),fill="#25495e")
    draw.text((65,1630), "分解视图将26格向前移出，仅表达装配关系；柜外预装后螺接入框，固定件/密封规格待确认。" if exploded else "底座前检修板及部分外壳隐藏以显示内部；外置电源须位于受保护干燥位置，型号/功率待定。",font=font(23),fill="#526f82")
    draw.text((65,1675), "草图仅用于评审安装关系：锁、传感器、电源、端子、板厚与线槽均非最终加工尺寸。",font=font(23),fill="#795b40")
    draw.text((65,1720), "完整旋转／隐藏图层请打开 cabinet-3d.html；原生几何见 cabinet-layout.scad。",font=font(23),fill="#526f82")
    img.save(OUT / name)


render("01-overall.png", 25)
render("02-electronics-routing.png", 205, True)
render("03-modular-exploded.png", 25, exploded=True)

# Portable parametric CSG model; visible cable radii are symbolic, not wire sizes.
scad = ["// SB26 concept review only. mm. X horizontal, Y front-back, Z up.",
        "// B clear depth 500; other cells 320. Common exterior 600 is provisional.",
        "$fn=10; show_shell=false; show_doors=true; show_wires=true; show_clear=false; explode_modules=false;",
        "module cable(a,b,r=2){ v=b-a; translate(a) rotate([0,acos(v[2]/norm(v)),atan2(v[1],v[0])]) cylinder(h=norm(v),r=r); }"]
for b in boxes:
    color = [int(b["color"][i:i+2],16)/255 for i in (1,3,5)] + [b["opacity"]]
    cond = {"shell":"show_shell", "doors":"show_doors", "clear":"show_clear"}.get(b["group"], "true")
    offset = offsets.get(b.get("module_id"),0)
    scad.append(f'// {b["name"]}: {b["note"]}\nif({cond}) translate([0,explode_modules ? {offset} : 0,0]) color({color}) translate({b["origin"]}) cube({b["size"]});')
for r in routes:
    color = [int(r["color"][i:i+2],16)/255 for i in (1,3,5)]
    for a,b in zip(r["points"],r["points"][1:]):
        if a != b: scad.append(f'if(show_wires && !explode_modules) color({color}) cable({a},{b});')
(OUT / "cabinet-layout.scad").write_text("\n".join(scad)+"\n")

template = (OUT / "viewer-template.html").read_text()
(OUT / "cabinet-3d.html").write_text(template.replace("__SCENE_JSON__", json.dumps(scene, ensure_ascii=False)))
checks = dict(cells=len(CELLS), depths=dict(Counter(c["clear"][2] for c in CELLS)),
              net_volume_litres=MODEL["clear_volume_litres"], node_boards=4, master_interfaces=1,
              lights=26, assigned_locks=26, route_count=len(routes),
              prewired_cell_modules=len(offsets), module_connection="bolted to prefinished frame; exact hardware pending",
              note="Concept geometry checks only; no collision/thermal/structural/electrical certification")
# Verify all clear envelopes fit the outer budget, and solids stay out of usable space.
conflicts = []
for c in clear_boxes:
    for b in boxes:
        if b["group"] == "clear": continue
        overlap = all(min(c["origin"][i]+c["size"][i], b["origin"][i]+b["size"][i]) - max(c["origin"][i],b["origin"][i]) > .01 for i in range(3))
        if overlap: conflicts.append([c["id"],b["name"]])
checks["placeholder_solids_intersecting_target_clear_boxes"] = conflicts
assert not conflicts, conflicts
(OUT / "MODEL_CHECK.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2)+"\n")
print(json.dumps(checks, ensure_ascii=False))
