#!/usr/bin/env python3
"""Destination notes for every off-board connector pin, in the schematic itself.

Styled after the Apple II sheet: a short text sits beside the pin and says
where that wire goes. Does not rewrite PCB, Gerber, or copper.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate as g

BASE = g.BASE

# One node-board design is built four times. Channel n maps to these doors.
CHANNEL = {
    '1': '01=A01 02=A09 03=T01 04=B01',
    '2': '01=A02 02=A10 03=T02 04=B02',
    '3': '01=A03 02=A11 03=T03 04=B03',
    '4': '01=A04 02=A12 03=T04 04=B04',
    '5': '01=A05 02=禁用 03=T05 04=C01',
    '6': '01=A06 02=禁用 03=T06 04=C02',
    '7': '01=A07 02=禁用 03=禁用 04=C03',
    '8': '01=A08 02=禁用 03=禁用 04=C04',
}

BANNERS = {
    '04_DRIVER1': '通道对照：节点01的1～8是A01～A08；节点02的1～4是A09～A12，5～8禁用；节点03的1～6是T01～T06，7～8禁用；节点04的1～4是B01～B04，5～8是C01～C04。',
    '05_DRIVER2': '通道对照：节点01的1～8是A01～A08；节点02的1～4是A09～A12，5～8禁用；节点03的1～6是T01～T06，7～8禁用；节点04的1～4是B01～B04，5～8是C01～C04。',
    '06_DOORS': '门磁是无源干接点，不要接12V或24V。通道号和锁相同：节点01为A01～A08，02为A09～A12，03为T01～T06，04为B01～B04与C01～C04。',
    '07_LATCHES': '扣合是预留口。没装传感器时记为不可用，不能当成门已经关上。通道号和锁、门磁相同。',
    'BUS': 'RS-485 按 A对A、B对B 串下去。节点 J2 进来、J3 出去；节点04的 J3 不再往下接。主控 J3 接到节点01的 J2。JP1 只在总线两端接通：主控转接板和节点04。信号地不承载锁电流。',
    'MASTER_INTERFACE': 'J1 接到单独安装的 ESP32-S3 开发板。J3 出去接到节点01的 J2。JG1～JG4 分别接到节点01～04的 J5。',
}


def pin_note(ref, pin, symbol_x):
    pin = str(pin)
    ref = str(ref)
    if not ref.startswith('J'):
        return ''
    roomy = float(symbol_x) >= 120
    channel = str(int(ref[-2:])) if len(ref) >= 4 and ref[-2:].isdigit() else ''
    if ref.startswith('JL') and channel in CHANNEL:
        if pin == '1':
            return ('锁正，' + CHANNEL[channel]) if roomy else f'锁正，通道{int(channel)}，见页首'
        if pin == '2':
            return '锁回线，回到本板 J1 电源地'
    if ref.startswith('JD') and channel in CHANNEL:
        if pin == '1':
            return ('门磁干接点，' + CHANNEL[channel]) if roomy else f'门磁，通道{int(channel)}，见页首'
        if pin == '2':
            return '门磁回线。无源，不接12V'
    if ref.startswith('JS') and channel in CHANNEL:
        if pin == '1':
            return ('扣合预留，' + CHANNEL[channel]) if roomy else f'扣合，通道{int(channel)}，见页首'
        if pin == '2':
            return '扣合回线。未装时为空'
    notes = {
        ('J1', '1'): '控制12V，从柜内低压分配来，只供本板逻辑' if roomy else '控制12V，从低压分配来',
        ('J1', '2'): '电源地。锁电流从这里流回配电点',
        ('J1', '3'): '锁12V，从柜内低压分配来，只供本板的锁',
        ('J4', '1'): '3.3V参考，只给SWD调试器，不是外接电源',
        ('J4', '2'): 'SWDIO，接到调试器数据',
        ('J4', '3'): 'SWCLK，接到调试器时钟',
        ('J4', '4'): '调试器地',
        ('J4', '5'): 'RESET，接到调试器复位，低有效',
        ('J2', '1'): 'A，总线进来',
        ('J2', '2'): 'B，总线进来',
        ('J2', '3'): '信号地，不走锁电流',
        ('J3', '1'): 'A，总线出去',
        ('J3', '2'): 'B，总线出去',
        ('J3', '3'): '信号地，不走锁电流',
        ('JP1', '1'): '120Ω终端的一侧',
        ('JP1', '2'): '接到总线B。只在总线两端短上',
        ('J5', '1'): '许可进来，接主控转接板对应的 JG',
        ('J5', '2'): '许可参考地，和信号地成对',
        ('JG1', '1'): '许可输出，接到节点01的 J5',
        ('JG1', '2'): '许可参考地，和节点01成对',
        ('JG2', '1'): '许可输出，接到节点02的 J5',
        ('JG2', '2'): '许可参考地，和节点02成对',
        ('JG3', '1'): '许可输出，接到节点03的 J5',
        ('JG3', '2'): '许可参考地，和节点03成对',
        ('JG4', '1'): '许可输出，接到节点04的 J5',
        ('JG4', '2'): '许可参考地，和节点04成对',
    }
    body = notes.get((ref, pin), '')
    if body and not roomy and ref.startswith('JG'):
        if pin == '1':
            return f'到节点0{ref[-1]}的 J5'
        return '许可参考地'
    return body


def note_for(ref, pin, symbol_x, pin_count):
    pin = str(pin)
    if ref == 'J1' and pin_count >= 8:
        master = {
            '1': '3.3V，取自ESP32开发板，只供这块转接板',
            '2': '地，接到ESP32开发板的GND',
            '3': 'ESP GPIO17 输出，进收发器的D',
            '4': 'ESP GPIO18 输入，接收发器的R',
            '5': 'ESP GPIO21，低=接收，高=发送',
            '6': 'ESP GPIO4，节点选择低位',
            '7': 'ESP GPIO5，节点选择高位',
            '8': 'ESP GPIO6，低则四路许可都关掉',
        }
        return master.get(pin, '')
    return pin_note(ref, pin, symbol_x)


def text_item(body, x, y, justify, key):
    return (
        f'(text {g.q(body)} (exclude_from_sim no) (at {x:.4f} {y:.4f} 0) '
        f'(effects (font (size 1.27 1.27)) (justify {justify})) '
        f'(uuid {g.q(g.uid("port-note/"+key))}))'
    )


def _pins(libsym):
    found = {}

    def walk(node):
        if not isinstance(node, list) or not node:
            return
        if node[0] == 'pin':
            at = num = None
            for part in node:
                if isinstance(part, list) and part and part[0] == 'at':
                    at = (float(part[1]), float(part[2]))
                elif isinstance(part, list) and part and part[0] == 'number':
                    num = str(part[1])
            if at and num:
                found[num] = at
        for part in node:
            if isinstance(part, list):
                walk(part)

    walk(libsym)
    return found


def annotate_file(path):
    text = path.read_text()
    cut = text.find('(text ')
    if cut != -1:
        text = text[:cut].rstrip() + ')'
    root = g.sexpr(text)
    libs = {}
    for item in root:
        if isinstance(item, list) and item and item[0] == 'lib_symbols':
            for sym in item[1:]:
                if isinstance(sym, list) and sym and sym[0] == 'symbol':
                    libs[sym[1]] = _pins(sym)
    additions = []
    banner = BANNERS.get(path.stem, '')
    if banner:
        additions.append(text_item(banner, 12, 8, 'left bottom', path.name + '/banner'))
    for item in root:
        if not (isinstance(item, list) and item and item[0] == 'symbol' and isinstance(item[1], list) and item[1][0] == 'lib_id'):
            continue
        ref = at = None
        for part in item:
            if isinstance(part, list) and part and part[0] == 'property' and part[1] == 'Reference':
                ref = str(part[2])
            elif isinstance(part, list) and part and part[0] == 'at':
                at = (float(part[1]), float(part[2]))
        if not ref or not ref.startswith('J') or not at:
            continue
        pins = libs.get(item[1][1], {})
        sx, sy = at
        for num, (px, py) in pins.items():
            body = note_for(ref, num, sx, len(pins))
            if not body:
                continue
            ax, ay = sx + px, sy - py
            if px < 0:
                additions.append(text_item(body, ax - 12, ay, 'right bottom', f'{path.name}/{ref}/{num}'))
            else:
                additions.append(text_item(body, ax + 12, ay, 'left bottom', f'{path.name}/{ref}/{num}'))
    if not additions:
        return 0
    if not text.rstrip().endswith(')'):
        raise SystemExit('unexpected schematic ending: ' + path.name)
    updated = text.rstrip()[:-1] + ''.join(additions) + ')'
    g.sexpr(updated)
    path.write_text(updated)
    return len(additions)


def main():
    total = 0
    for folder in ('node8', 'master-interface'):
        for path in sorted((BASE / folder).glob('*.kicad_sch')):
            count = annotate_file(path)
            if count:
                print(f'{folder}/{path.name}: {count}')
                total += count
    print('notes', total)


if __name__ == '__main__':
    main()
