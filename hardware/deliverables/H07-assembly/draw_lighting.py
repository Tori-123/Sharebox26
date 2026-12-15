"""Draw the proposed lamp positions from the existing H01 cell coordinates."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


folder = Path(__file__).resolve().parent
model = json.loads((folder.parent / "H01-layout/layout-model.json").read_text())
assert len(model["cells"]) == 26
image = Image.new("RGB", (1500, 1260), "#f7f9fb")
draw = ImageDraw.Draw(image)
font_path = "/System/Library/Fonts/STHeiti Medium.ttc"


def text(x, y, value, size=23, color="#233a49"):
    draw.text((x, y), value, font=ImageFont.truetype(font_path, size), fill=color)


text(65, 35, "H07 已确认灯带位置 P1", 38)
text(65, 90, "每格内顶前部横向安装，全柜统一开关。灯带电压待选。", 25)
scale = 0.48
left, top = 80, 170
width = model["cabinet"]["width"] * scale
height = model["cabinet"]["height"] * scale
draw.rectangle((left, top, left + width, top + height), fill="#e6edf2", outline="#64798a", width=3)
text(left + 25, top + 55, "标识与顶部协调区", 24)
colors = {"A": "#e1effb", "T": "#eee5f9", "B": "#e3f2e8", "C": "#fbf0cc"}
for cell in model["cells"]:
    x = left + cell["x"] * scale
    y = top + (2000 - cell["z"] - cell["module_height"]) * scale
    w = cell["module_width"] * scale
    h = cell["module_height"] * scale
    draw.rectangle((x + 2, y + 2, x + w - 2, y + h - 2), fill=colors[cell["zone"]], outline="#8298a8", width=2)
    draw.line((x + 12, y + 12, x + w - 12, y + 12), fill="#e39221", width=7)
    text(x + 12, y + h / 2 - 5, cell["id"], 22)
text(left + 60, top + height - 115, "底座设备与检修舱", 24)
text(left + 70, top + height + 20, "正面位置示意 · 沿用26格布局", 22)

text(710, 190, "单格侧面剖面示意", 29)
door, back, roof, floor = 770, 1400, 350, 650
draw.rectangle((door, roof, back, floor), fill="#ffffff", outline="#607889", width=4)
draw.line((door, roof, door, floor), fill="#59a5ca", width=9)
text(710, 680, "透明门", 24)
text(1275, 680, "格口后部", 24)
draw.rectangle((door + 40, roof + 12, door + 110, roof + 35), fill="#e39221")
draw.line((door + 28, roof, door + 28, roof + 48), fill="#607889", width=5)
draw.polygon([(door + 80, roof + 40), (door + 210, floor - 10), (back - 10, floor - 10)], fill="#fff4cf")
draw.rectangle((door + 250, floor - 100, back - 70, floor - 5), fill="#dae4ec", outline="#8096a6", width=2)
text(door + 285, floor - 70, "物品", 25)
text(815, 270, "灯槽固定在内顶前部，光线朝内下方", 25)
draw.line((850, 315, 850, roof + 8), fill="#e39221", width=3)
text(705, 780, "· 前部遮光边与柔光罩一起评审", 24)
text(705, 830, "· 灯带逐格分段、并联馈电、统一开关", 24)
text(705, 880, "· 雨伞区接头和封端与排水结构复核", 24)
text(705, 930, "· 先确认灯位，再统计长度和功率", 24)
text(705, 1030, "橙色线段仅标记灯位，实际灯光为白光。", 21)
text(65, 1200, "灯位方向已确认；灯槽、遮光、密封及取物空间需样格复核，侧视图表达安装方向。", 23)
image.save(folder / "lighting-position.png")
