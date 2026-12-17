#!/usr/bin/env python3
"""Class-colored routing drawings for the two EDA-v0.1 boards.

Reads each board's design.json and ROUTED_COPPER.json and writes review sheets.
Does not rewrite the PCB, Gerber, or copper.
"""
import json
import math
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
import generate as g

BASE = g.BASE
OUT = BASE / 'routing'
FONT = '/System/Library/Fonts/STHeiti Medium.ttc'

# Print-like colors. Ground pour stays pale so the other classes stay readable.
CLASSES = [
    ('lock', '锁功率', '#c2410c'),
    ('ctrl', '控制 12V', '#b45309'),
    ('v33', '3.3V', '#a16207'),
    ('gnd', '地', '#64748b'),
    ('bus', 'RS-485', '#1d4ed8'),
    ('grant', '许可', '#15803d'),
    ('sense', '门磁 / 扣合', '#0f766e'),
    ('signal', '其他信号', '#334155'),
]
COLOR = {key: value for key, _label, value in CLASSES}


def classify(net):
    if net == 'GND':
        return 'gnd'
    if net in ('+3V3', '3V3'):
        return 'v33'
    if net.startswith('CTRL_'):
        return 'ctrl'
    if net.startswith('LOCK'):
        return 'lock'
    if net in ('BUS_A', 'BUS_B', 'TERM_B'):
        return 'bus'
    if net.startswith('GRANT') or net in ('SAFE_GRANT',):
        return 'grant'
    if net.startswith(('DOOR', 'LATCH')):
        return 'sense'
    return 'signal'


def show_ref(ref):
    return ref.startswith(('J', 'U', 'F', 'Q', 'JP', 'SW'))


def load_board(folder):
    data = json.loads((folder / 'design.json').read_text())
    design = g.Design(data['name'], data['width_mm'], data['height_mm'])
    design.parts = data['parts']
    routed = json.loads((folder / 'ROUTED_COPPER.json').read_text())
    return design, routed


def font(size):
    return ImageFont.truetype(FONT, size)


def length(pts):
    total = 0.0
    for a, b in zip(pts, pts[1:]):
        total += math.hypot(b[0] - a[0], b[1] - a[1])
    return total


def midpoint(pts):
    need = length(pts) / 2
    walked = 0.0
    for a, b in zip(pts, pts[1:]):
        step = math.hypot(b[0] - a[0], b[1] - a[1])
        if walked + step >= need and step:
            t = (need - walked) / step
            return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)
        walked += step
    return pts[0]


def overlaps(box, boxes, gap=2):
    x1, y1, x2, y2 = box
    for a, b, c, d in boxes:
        if x1 - gap < c and x2 + gap > a and y1 - gap < d and y2 + gap > b:
            return True
    return False


def render(design, routed, scale, path, layer, title):
    margin = 28
    legend_w = 250
    foot = 78
    width = round(design.w * scale) + margin * 2 + legend_w
    height = round(design.h * scale) + margin + foot
    image = Image.new('RGB', (width, height), '#f7f6f2')
    draw = ImageDraw.Draw(image)
    title_font = font(22)
    body_font = font(15)
    small = font(13)
    tiny = font(11)

    def xy(x, y):
        return (margin + x * scale, margin + y * scale)

    board = [xy(0, 0), xy(design.w, design.h)]
    draw.rectangle(board, fill='#f4f7f5', outline='#1f2937', width=3)

    if layer == 'B.Cu' and routed.get('ground_fill'):
        from shapely.geometry import shape
        polygon = shape(routed['ground_fill'])
        parts = list(polygon.geoms) if hasattr(polygon, 'geoms') else [polygon]
        for part in parts:
            draw.polygon([xy(x, y) for x, y in part.exterior.coords], fill='#8fbfa8')
            for ring in part.interiors:
                draw.polygon([xy(x, y) for x, y in ring.coords], fill='#f4f7f5')

    order = ['gnd', 'signal', 'sense', 'grant', 'bus', 'v33', 'ctrl', 'lock']
    wires = [item for item in routed['wires'] if item[1] == layer]
    wires.sort(key=lambda item: order.index(classify(item[0])))
    for net, _layer, trace_w, pts in wires:
        if layer == 'B.Cu' and net == 'GND':
            continue
        draw.line(
            [xy(x, y) for x, y in pts],
            fill=COLOR[classify(net)],
            width=max(2, round(trace_w * scale)),
            joint='curve',
        )

    for net, x, y, size in routed['vias']:
        cx, cy = xy(x, y)
        radius = max(3, size * scale / 2)
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill='#92400e', outline='#fff7ed')
        draw.ellipse((cx - 1.4, cy - 1.4, cx + 1.4, cy + 1.4), fill='#fff7ed')

    for part in design.parts:
        for pad in design.pads(part):
            if layer != 'F.Cu' and not pad['drill']:
                continue
            box = (
                pad['ax'] - pad['w'] / 2,
                pad['ay'] - pad['h'] / 2,
                pad['ax'] + pad['w'] / 2,
                pad['ay'] + pad['h'] / 2,
            )
            draw.rectangle([xy(box[0], box[1]), xy(box[2], box[3])], fill='#f3d48a', outline='#92400e')
            if pad['drill']:
                cx, cy = xy(pad['ax'], pad['ay'])
                radius = pad['drill'] * scale / 2
                draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill='#f7f6f2')

    for x, y in ((4, 4), (design.w - 4, 4), (4, design.h - 4), (design.w - 4, design.h - 4)):
        cx, cy = xy(x, y)
        radius = 1.6 * scale
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), outline='#1f2937', width=2)

    taken = []

    def place(text, x, y, face, fill):
        left, top, right, bottom = draw.textbbox((0, 0), text, font=face)
        tw, th = right - left, bottom - top
        px, py = xy(x, y)
        box = (px - tw / 2 - 2, py - th - 2, px + tw / 2 + 2, py + 2)
        if overlaps(box, taken, 1):
            return False
        draw.rectangle(box, fill='#f7f6f2')
        draw.text((px, py), text, font=face, fill=fill, anchor='mb')
        taken.append(box)
        return True

    for part in design.parts:
        if not show_ref(part['ref']):
            continue
        x1, y1, x2, y2 = g.body(part)
        place(part['ref'], part['x'], part['y'] + y1 - 0.4, tiny, '#111827')

    labeled = {}
    for net, _layer, _trace_w, pts in wires:
        kind = classify(net)
        if kind == 'signal' or kind == 'gnd':
            continue
        if length(pts) < 8:
            continue
        best = labeled.get(net)
        if best is None or length(pts) > best[0]:
            labeled[net] = (length(pts), pts)
    for net, (_span, pts) in labeled.items():
        x, y = midpoint(pts)
        place(net, x, y, tiny, COLOR[classify(net)])

    legend_x = margin + round(design.w * scale) + 18
    draw.text((legend_x, margin), title, font=title_font, fill='#111827')
    draw.text((legend_x, margin + 32), '从元件面看，底层不镜像', font=small, fill='#4b5563')
    draw.text((legend_x, margin + 54), '草案，不是打样文件', font=small, fill='#4b5563')
    y = margin + 92
    draw.text((legend_x, y), '线类', font=body_font, fill='#111827')
    y += 28
    for key, label, color in CLASSES:
        draw.line((legend_x, y + 7, legend_x + 28, y + 7), fill=color, width=4)
        draw.text((legend_x + 36, y), label, font=small, fill='#111827')
        y += 24
    y += 8
    notes = [
        '线宽按板上的铜线画。',
        '信号 0.20 mm。',
        '3.3V / 地规则 0.50 mm。',
        '锁支路空隙允许处至 1.20 mm。',
        '棕圈是过孔。',
        '浅绿色块是底层地铜。',
    ]
    for line in notes:
        draw.text((legend_x, y), line, font=small, fill='#374151')
        y += 22

    draw.text((margin, height - 52), f'{design.name}  ·  {design.w:g} × {design.h:g} mm  ·  {layer}  ·  v0.1 草案', font=body_font, fill='#111827')
    draw.text((margin, height - 28), '走线图来自现有铜线，没有改 PCB 或 Gerber。', font=small, fill='#4b5563')
    image.save(path)


def main():
    OUT.mkdir(exist_ok=True)
    jobs = [
        ('node8', 10, '8 路节点板'),
        ('master-interface', 12, '主控转接板'),
    ]
    layers = [('F.Cu', '顶层'), ('B.Cu', '底层')]
    for folder_name, scale, board_name in jobs:
        design, routed = load_board(BASE / folder_name)
        for layer, layer_name in layers:
            target = OUT / f'{folder_name}-{layer}.png'
            render(design, routed, scale, target, layer, f'{board_name}走线图 · {layer_name}')
            print(target.name, target.stat().st_size)


if __name__ == '__main__':
    main()
