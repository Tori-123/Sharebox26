"""Collect the current H01-H07 review data into a self-contained factory pack.

Only explicit source files and Git-tracked EDA files are copied. No EDA or
geometry generator is invoked. Supplier feedback templates are created once.
"""

import csv
import hashlib
import json
import os
import re
import subprocess
import zipfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote

ROOT = Path(__file__).resolve().parents[2]
PACK = ROOT / "factory-package"
H = ROOT / "hardware/deliverables"
EDA = H / "H04-pcb-design/eda-v0.1"
VERSION, DATE = "v0.1", "2026-12-16"
ZIP_NAME = "Sharebox26-factory-review-v0.1.zip"
mapping = {}


def collect(source, target):
    source = (H / source).resolve()
    assert source.is_file(), source
    mapping[source] = PACK / target


for name in ["layout-model.json", "H01-layout.svg", "H01-layout.png", "CELL_SCHEDULE.md", "FIT_AND_SITE_REVIEW.md"]:
    collect("H01-layout/" + name, "01-dimensions/" + name)
for name in ["STRUCTURE_REQUIREMENTS.md", "FACTORY_RFQ.md", "COLOR_GROUPS.md", "color-groups.json"]:
    collect("H02-materials-structure/" + name, "02-materials/" + name)
for name in ["MODULAR_ASSEMBLY_REVIEW.md", "ASSEMBLY_MAINTENANCE.md"]:
    collect("H07-assembly/" + name, "03-assembly/" + name)
collect("H03-lock-control/channel-map.json", "04-electrical/channel-map.json")
for name in ["LIGHTING_SCHEDULE.csv", "SYSTEM_BOM.csv"]:
    collect("H07-assembly/" + name, "04-electrical/" + name)
for name in ["COMPONENT_PLACEMENT.csv", "ROUTING_CONCEPT.csv"]:
    collect("H07-assembly/3d-layout/" + name, "04-electrical/" + name)
collect("H04-pcb-design/eda-v0.1/review/CABINET_WIRELIST.csv", "04-electrical/CABINET_WIRELIST.csv")
for name in ["LOAD_BUDGET.md", "POWER_DISTRIBUTION.md", "LIGHTING_CONTROL.md"]:
    collect("H05-power/" + name, "04-electrical/" + name)
collect("H06-lighting/README.md", "04-electrical/H06_LIGHTING.md")
for name in ["README.md", "cabinet-layout.scad", "cabinet-3d.html", "scene.json", "MODEL_CHECK.json",
             "01-overall.png", "02-electronics-routing.png", "03-modular-exploded.png"]:
    collect("H07-assembly/3d-layout/" + name, "05-3d/" + name)
collect("H07-assembly/COST_REVIEW.md", "07-feedback/COST_REVIEW.md")
collect("H07-assembly/OPEN_ITEMS.md", "07-feedback/OPEN_ITEMS.md")

# Preserve the entire tracked EDA directory, including sub-sheets and libraries.
tracked = subprocess.check_output(["git", "ls-files", "-z", "--", str(EDA.relative_to(ROOT))], cwd=ROOT).decode().split("\0")
for filename in filter(None, tracked):
    source = ROOT / filename
    target = PACK / "06-pcb-review/eda-v0.1" / source.relative_to(EDA)
    mapping[source.resolve()] = target


def sha(data): return hashlib.sha256(data).hexdigest()


def rewrite_links(text, source, destination):
    def replace(match):
        prefix, link, suffix = match.groups()
        if link.startswith(("http:", "https:", "#", "mailto:", "data:")):
            return match.group(0)
        fragment = "#" + link.split("#",1)[1] if "#" in link else ""
        target = (source.parent / unquote(link.split("#",1)[0].strip("<>"))).resolve()
        if target in mapping:
            ref = Path(os.path.relpath(mapping[target], destination.parent)).as_posix()
        elif target.is_relative_to(EDA) and target.is_dir():
            ref = Path(os.path.relpath(PACK/"06-pcb-review/eda-v0.1"/target.relative_to(EDA),destination.parent)).as_posix()
        elif target.is_relative_to(ROOT):
            kind = "tree" if target.is_dir() else "blob"
            ref = f"https://github.com/Tori-123/Sharebox26/{kind}/main/" + quote(target.relative_to(ROOT).as_posix())
        else:
            raise ValueError((source, link))
        return prefix + ref + fragment + suffix
    return re.sub(r'(!?\[[^\]]*\]\()([^\)]+)(\))', replace, text)


source_records = []
for source, destination in mapping.items():
    destination.parent.mkdir(parents=True, exist_ok=True)
    raw = source.read_bytes()
    data = rewrite_links(raw.decode(), source, destination).encode() if source.suffix == ".md" else raw
    destination.write_bytes(data)
    source_records.append(dict(source=source.relative_to(ROOT).as_posix(), destination=destination.relative_to(PACK).as_posix(),
                               source_sha256=sha(raw), package_sha256=sha(data),
                               handling="relative Markdown links rebased; content preserved" if source.suffix==".md" else "byte-identical copy"))

# Also expose the full wire list beside the other cabinet-level CSVs.
source = EDA / "review/CABINET_WIRELIST.csv"
destination = PACK / "04-electrical/CABINET_WIRELIST.csv"
raw = source.read_bytes()
destination.write_bytes(raw)
source_records.append(dict(source=source.relative_to(ROOT).as_posix(),destination=destination.relative_to(PACK).as_posix(),
                           source_sha256=sha(raw),package_sha256=sha(raw),handling="byte-identical cabinet-level alias"))

model = json.loads((H/"H01-layout/layout-model.json").read_text())
channels = json.loads((H/"H03-lock-control/channel-map.json").read_text())
by_id = {c["cell_id"]: c for c in channels["cells"]}
colors = {"A":"蓝", "T":"紫", "B":"绿", "C":"黄"}
names = {"A":"其他物品", "T":"用户商品", "B":"折叠伞", "C":"纸质笔记本"}
cells = sorted(model["cells"], key=lambda c:c["id"])


def write_csv(path, header, rows, create_only=False):
    path = PACK / path
    if create_only and path.exists(): return
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(header); w.writerows(rows)


write_csv("01-dimensions/CELL_DIMENSIONS.csv",
          ["格号","用途","门边颜色","正面左边X_mm","模数下边离地Z_mm","模数宽_mm","模数高_mm","净宽_mm","净高_mm","净深_mm","门面中心离地_mm","包装宽上限_mm","包装高上限_mm","包装深上限_mm","深向剩余_mm","节点","通道","尺寸状态"],
          [[c["id"],names[c["zone"]],colors[c["zone"]],c["x"],c["z"],c["module_width"],c["module_height"],*c["clear"],
            c["z"]+c["module_height"]/2,*c["item_limit"],c["clear"][2]-c["item_limit"][2],by_id[c["id"]]["node_id"],
            by_id[c["id"]]["channel"],"目标尺寸，非下料/门叶尺寸；样件及配件待核"] for c in cells])
types = Counter((c["zone"],c["module_width"],c["module_height"],tuple(c["clear"])) for c in cells)
write_csv("01-dimensions/MODULE_TYPES.csv",["分区","模数宽_mm","模数高_mm","净宽_mm","净高_mm","净深_mm","数量","门叶/下料/板厚/孔位"],
          [[zone,w,h,*clear,n,"工厂深化后确认，不从模数或3D占位直接下料"] for (zone,w,h,clear),n in types.items()])
write_csv("04-electrical/NODE_CHANNELS.csv",["格号","节点","通道","锁逻辑口","门位置逻辑口","扣合预留口","扣合状态"],
          [[c["id"],by_id[c["id"]]["node_id"],by_id[c["id"]]["channel"],by_id[c["id"]]["lock_connector"],
            by_id[c["id"]]["door_connector"],by_id[c["id"]]["latch_connector"],"预留，未装时UNAVAILABLE"] for c in cells])

volume=sum(c["clear"][0]*c["clear"][1]*c["clear"][2] for c in cells)/1e6
assert len(cells)==26 and sum(c["zone"]=="B" for c in cells)==4
assert all(c["clear"][2]==(500 if c["zone"]=="B" else 320) for c in cells)
assert volume==232 and sum(model["depth_budget"].values())==600
type_lines="\n".join(f"| {zone} | {w}×{h} | {'×'.join(map(str,clear))} | {n} |" for (zone,w,h,clear),n in types.items())
(PACK/"01-dimensions/DIMENSIONS.md").write_text(f"""# 柜体、格口与尺寸链

> H01-v0.6 · {DATE} · mm。模数不是门叶、内胆外形或下料尺寸。

外形暂估1000 W×600 D×2000 H，底座高400包含在总高内。B01～B04净深500，其余22格约320，本版按320建模。600外深由最深B区推导，最终板厚、折边、连接、排水收边及外包络待工厂给图。

| 门型/分区 | 单格模数W×H | 目标净空间W×H×D | 数量 |
| --- | --- | --- | --- |
{type_lines}

26格净空间矩形体积合计232 L，不代表承重或实际库存。净空间必须在锁、铰链、托盘、灯槽/罩、线束与密封安装后仍满足。

## 高度链

| 离地范围 | 用途 |
| --- | --- |
| 0～400 | 底座干燥设备/检修舱 |
| 400～820 | 下层B/C各2×2 |
| 820～840 | 20mm横向结构预算 |
| 840～1240 | 中层T，上4小/下2大 |
| 1240～1260 | 20mm横向结构预算 |
| 1260～1680 | 上层A，4列×3行 |
| 1680～2000 | 标识与排水顶面协调区 |

400＋420＋20＋400＋20＋420＋320＝2000。20mm分隔是预算，不是已确认板厚。

## 宽度链

- A：50＋4×225＋50＝1000。
- T上排：30＋4×225＋10＋20＋10＋30＝1000；T下排：30＋2×460＋20＋30＝1000。
- B/C：30＋2×200＋20＋2×250＋50＝1000。

T上排10mm安装带需工厂给密封、固定和门缝剖面；模块独立壁板、安装耳及折边不得自行挤占净空间。

## 深度链

最深B区：门体20＋前配件30＋可用500＋后走线40＋背部余量10＝暂估外深600。其余22格的可用深度为320，较B区少180；其后差额仅为待评审预留，不计商品净深，也不默认电气安装空间。三维模型暂用前后平齐外壳。

目标净深不是柜体外深。当前3D板厚、安装耳、螺接点、锁、电源及接头尺寸为占位，不用于开孔。T格原包装深320与净深320相同，零深向余量须样件确认，不视为已通过。

## 查看数据

[26格坐标/净尺寸CSV](CELL_DIMENSIONS.csv) · [五类模块CSV](MODULE_TYPES.csv) · [逐格说明](CELL_SCHEDULE.md) · [样品/现场核对](FIT_AND_SITE_REVIEW.md) · [源JSON](layout-model.json) · [矢量尺寸图](H01-layout.svg)

![正面与侧面尺寸](H01-layout.png)
""")

gaps=[
 ("G01","最终外包络/场地","1000×600×2000暂估，顶面与检修/固定净空未冻结","总装、剖面、现场净空图","H01/H02/R05"),
 ("G02","钢板与框架","镀锌钢板＋户外涂层已选；牌号、板厚、截面及涂层体系待定","材料/涂层、切口焊口与承载方案","H02"),
 ("G03","模块/安装耳/螺接","26格预装后螺接已确认；形状、孔位、数量和规格占位","模块装配、展开/折弯、定位/紧固与前后支承图","H01/H02/H07"),
 ("G04","PC整门","透明整片及四色边已确认；PC产品、厚度、UV、色样和工艺待定","五类门叶/五金剖面与四色实样","H02"),
 ("G05","锁扣/铰链/限位","真实锁孔、PC局部加强、对位和承力未核","锁样件/厂家图、连接与开启扫掠","H02/H03"),
 ("G06","锁电气参数","XG07B金属12V已选；目录2A不能代替实测波形","版本、允许端电压、电流/动作窗口及重复条件","H03/H05"),
 ("G07","门位置与扣合预留","独立门位置检测，具体料号/间隙/NO或NC待定","传感器资料、孔位与反馈验证","H03"),
 ("G08","密封与模块接缝","门/模块/后检修盖压合、胶条与过线孔未定","连续密封剖面、更换及防雨验证方案","H02/H07"),
 ("G09","排水顶面","向侧后导水已选；坡度/出口/收边/外包络未定","顶面剖面、水路、溢流及清理图","H02"),
 ("G10","湿伞与干舱隔离","B区托盘和干燥区/底座实体隔水未验证","托盘、排水、清洁及隔水剖面","H02/H07"),
 ("G11","板卡安装/检修/热","四节点后部并列竖装为评审占位，端子及工具空间未核","安装板/支柱/孔位、抽出、密封散热图","H02/H04/H05/H07"),
 ("G12","模块接头","LOCK/DOOR/LED为功能组，真实接头数量及规格未定","防错、针位、电流额定、密封/应力释放和可达性","H03/H04/H07"),
 ("G13","线束/线槽","已有逐门针位与中心路由；实际长度/线径/槽容量未定","裁线、接头、护线、扎束/弯曲和标签图","H03/H05/H07"),
 ("G14","LED灯带","P1灯位、可拆灯槽/罩、白光和统一控制已选；4.04m仅候选长度","电压、色温、功率、节距、封端、槽罩剖面及样格效果","H05/H06/H07"),
 ("G15","电源/保护/灯控","外置成品12V电源位置、电流功率、转换及保护定值未定","分支电流、压降、端子、保护及热验证","H05"),
 ("G16","PCB评审/放行","现有2层工程、BOM、Gerber已归档；原生ERC/DRC等未完成","原生检查、封装/装配/热/电气复核及样机报告","H04/H05"),
 ("G17","现场基础/固定/运输","基础、风环境、安装责任及完整费用未冻结","安装/固定图、责任范围、运税安装报价与交期","R05/H02/H07"),
 ("G18","包装及操作余量","T深向余量0；B5宽向余量与小门取放需实物核对","五类门洞/样品试装和净空间测量记录","H01/H02/V01"),
]
write_csv("07-feedback/加工参数与图纸缺口.csv",
          ["编号","项目","已知状态/缺口","工厂需回传","对应任务","拟采用方案","图纸/版本","尺寸影响/偏差","工厂负责人","用户确认/日期"],
          [[*g,"","","","",""] for g in gaps],create_only=True)
quote_items=[("外框/外壳/底座","1套"),("A格口模块","12个"),("B湿伞模块/托盘","4个"),("C纸本模块","4个"),("T小模块","4个"),("T大模块","2个"),
             ("26片PC整门/四色边工艺","26片，原板用量按图"),("门铰/限位/锁扣加强","按确认图"),("模块安装耳/紧固防松","按确认图"),
             ("门/模块/检修盖密封","按确认图"),("排水顶面/导排水/隔水层","1套"),("表面处理/切口与焊口防腐","1套，与主体去重"),
             ("设备舱安装板/支架/后检修盖","1套"),("线槽/过线护线/密封进线","按图"),("可拆灯槽/柔光罩/封端","26灯位，长度按图"),
             ("锁与门位置传感器（电子另项）","26锁/26门位置，扣合仅预留"),("PCB/电子板装配（电子另项）","4节点+1转接+1主控，BOM去重"),
             ("电源/配电/灯控（电子另项）","规格待确认"),("LED灯带（电子另项）","候选安装4.04m，采购量待选型"),
             ("模块短线/接头/整柜线束","按确认线表"),("图纸深化/代表样格/预检/联调","范围分列"),("包装/运输/装卸","分列"),
             ("现场安装/基础固定","责任范围分列"),("税费","注明已含或另计，避免重复"),("合计/折扣/不含项","按完整交付范围")]
write_csv("07-feedback/报价明细模板.csv",["序号","项目","参考数量/口径","确认规格/图纸","数量","单位","单价_CNY","小计_CNY","税费口径","交期","包含/不含项","报价人/日期"],
          [[i,name,qty,*([""]*9)] for i,(name,qty) in enumerate(quote_items,1)],create_only=True)
write_csv("07-feedback/26格预装检查记录.csv",
          ["格号","节点","通道","模块图纸版本","锁电压_V","灯电压_V","净空间实测W/H/D","锁动作/位置反馈记录","灯与封端检查","线束固定/标签/防错","模块螺接/密封/可拆检查","最终插接及联调记录","检验人/日期","结论/问题"],
          [[c["id"],by_id[c["id"]]["node_id"],by_id[c["id"]]["channel"],"",12,"待选",*([""]*8)] for c in cells],create_only=True)

manifest=dict(package="Sharebox26 factory review",version=VERSION,date=DATE,
              status="technical review and quotation; not manufacturing release",
              source_baseline_commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True).strip(),
              provenance="Source baseline is the current commit; SHA256 records the exact working-tree source bytes, including documented updates.",
              source_files=source_records, generated_tables_source="H01 layout-model.json and H03 channel-map.json",net_volume_litres=volume)
(PACK/"SOURCE_MANIFEST.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n")
files=sorted(p for p in PACK.rglob("*") if p.is_file() and p.name not in [ZIP_NAME,"FILES.csv",".DS_Store"] and "__pycache__" not in p.parts)
write_csv("FILES.csv",["相对路径","字节","SHA256"],[[p.relative_to(PACK).as_posix(),p.stat().st_size,sha(p.read_bytes())] for p in files])
files.append(PACK/"FILES.csv")
with zipfile.ZipFile(PACK/ZIP_NAME,"w",zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in sorted(files):z.write(p,"Sharebox26-factory-review-v0.1/"+p.relative_to(PACK).as_posix())
print(json.dumps(dict(package=str(PACK.relative_to(ROOT)),files=len(files),source_files=len(source_records),zip_bytes=(PACK/ZIP_NAME).stat().st_size,cells=26),ensure_ascii=False))
