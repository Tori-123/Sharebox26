#!/usr/bin/env python3
"""Write JLC SMT BOM/centroid files and stamp the same fields onto the current schematic and PCB.

Does not move parts or rewrite copper. Coordinates use the drill/place origin: X right, Y up, both positive.
"""
import csv, math, re, zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import generate as g

BASE = Path(__file__).resolve().parents[1]
BOM_HEADER = ['Comment', 'Designator', 'Footprint', 'Quantity']
POS_HEADER = ['Designator', 'Footprint', 'Mid X', 'Mid Y', 'Ref X', 'Ref Y', 'Pad X', 'Pad Y', 'Layer', 'Rotation', 'Comment']
# JLC draws these libraries horizontal at 0°, pin 1 at the lower left. Our pads follow
# KiCad: pin 1 at the upper left, pins down the left side. 270° CCW lands their part on our pads.
# Two-terminal parts stay at 0°: both sides already put pin 1 on the left.
JLC_ROT = {
    'SOIC8': 270, 'VSSOP8': 270, 'TSSOP14': 270, 'TSSOP16': 270, 'HTSSOP28_EP': 270,
    'SOT23': 270, 'SOT23_6': 270, 'LQFP64': 270,
}


def refkey(ref):
    m = re.match(r'([A-Za-z]+)(\d+)$', ref)
    return (m.group(1), int(m.group(2))) if m else (ref, 0)


def parse_pcb(path):
    cur = None
    found = {}
    for line in path.read_text().splitlines():
        m = re.match(r'\(footprint "([^"]+)" \(layer "F\.Cu"\) \(tstamp "[^"]+"\) \(at ([0-9.]+) ([0-9.]+)(?: ([0-9.]+))?\) \(attr ([^)]+)\)', line)
        if m:
            cur = dict(fp=m.group(1).split(':')[-1], x=float(m.group(2)), y=float(m.group(3)), rot=float(m.group(4) or 0), attr=m.group(5), pads=[], ref=None)
            continue
        if cur is None:
            continue
        rm = re.search(r'\(fp_text reference "([^"]+)"', line)
        if rm:
            cur['ref'] = rm.group(1)
        pm = re.match(r'\(pad "([^"]+)" \w+ \w+ \(at ([0-9.-]+) ([0-9.-]+)\)', line)
        if pm:
            cur['pads'].append((pm.group(1), float(pm.group(2)), float(pm.group(3))))
        if line == ')':
            if cur['ref']:
                found[cur['ref']] = cur
            cur = None
    return found


def absolute(fp, px, py):
    a = math.radians(fp['rot'])
    rx = px * math.cos(a) + py * math.sin(a)
    ry = -px * math.sin(a) + py * math.cos(a)
    return fp['x'] + rx, fp['y'] + ry


def plot_origin(path):
    # Drill/place origin sits on the board's lower-left once Y is plotted upward.
    # JLCPCB mirrors a negative Mid Y, so the centroid and the Gerbers share this corner and stay positive.
    m = re.search(r'\(aux_axis_origin ([0-9.]+) ([0-9.]+)\)', Path(path).read_text())
    if not m:
        raise SystemExit(f'no aux origin in {path}')
    return float(m.group(1)), float(m.group(2))


def gerber_xy(x, y, origin):
    ox, oy = origin
    return x - ox, oy - y


def rows_for(design, pcb, origin):
    missing = [c['ref'] for c in design.parts if c['ref'] not in pcb]
    extra = sorted(set(pcb) - {c['ref'] for c in design.parts})
    if missing or extra:
        raise SystemExit(f'{design.name} ref mismatch missing={missing} extra={extra}')
    smt, skip = [], []
    for c in design.parts:
        fp = pcb[c['ref']]
        comment = g.jlc_comment(c['value'])
        place = g.jlc_place(c['fp'])
        jfp = g.JLC_FP[c['fp']]
        pads = []
        for n, px, py in fp['pads']:
            ax, ay = absolute(fp, px, py)
            pads.append((n, *gerber_xy(ax, ay, origin)))
        xs = [p[1] for p in pads]
        ys = [p[2] for p in pads]
        mid = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
        ref = gerber_xy(fp['x'], fp['y'], origin)
        pad1 = next(p for p in pads if p[0] == '1')
        rec = dict(ref=c['ref'], comment=comment, footprint=jfp, place=place, value=c['value'],
                   mid=mid, refxy=ref, pad1=(pad1[1], pad1[2]),
                   rot=(fp['rot'] + JLC_ROT.get(c['fp'], 0)) % 360,
                   group=c['group'], lib=c['fp'])
        (smt if place == 'SMT贴片' else skip).append(rec)
    return smt, skip


def bom_rows(parts):
    groups = {}
    for p in parts:
        groups.setdefault((p['comment'], p['footprint']), []).append(p['ref'])
    out = []
    for (comment, footprint), refs in groups.items():
        refs = sorted(refs, key=refkey)
        out.append([comment, ','.join(refs), footprint, len(refs)])
    out.sort(key=lambda r: refkey(r[1].split(',')[0]))
    return out


def pos_rows(parts):
    out = []
    for p in sorted(parts, key=lambda z: refkey(z['ref'])):
        out.append([p['ref'], p['footprint'], f'{p["mid"][0]:.4f}', f'{p["mid"][1]:.4f}',
                    f'{p["refxy"][0]:.4f}', f'{p["refxy"][1]:.4f}', f'{p["pad1"][0]:.4f}', f'{p["pad1"][1]:.4f}',
                    'T', f'{p["rot"]:.1f}', p['comment']])
    return out


def write_csv(path, header, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def col(n):
    s = ''
    while n:
        n, r = divmod(n - 1, 26)
        s = chr(65 + r) + s
    return s


def sheet_xml(rows):
    body = []
    for r, row in enumerate(rows, 1):
        cells = []
        for c, value in enumerate(row, 1):
            ref = f'{col(c)}{r}'
            if isinstance(value, int):
                cells.append(f'<c r="{ref}"><v>{value}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(value))}</t></is></c>')
        body.append(f'<row r="{r}">{"".join(cells)}</row>')
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            f'<sheetData>{"".join(body)}</sheetData></worksheet>')


def write_xlsx(path, sheets):
    # sheets: list of (name, rows including header)
    content_types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                     '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
                     '<Default Extension="xml" ContentType="application/xml"/>',
                     '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>']
    overrides = []
    workbook = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
                '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>']
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    files = {}
    for i, (name, rows) in enumerate(sheets, 1):
        overrides.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
        workbook.append(f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>')
        rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
        files[f'xl/worksheets/sheet{i}.xml'] = sheet_xml(rows)
    content_types.append(''.join(overrides) + '</Types>')
    workbook.append('</sheets></workbook>')
    rels.append('</Relationships>')
    files['[Content_Types].xml'] = ''.join(content_types)
    files['xl/workbook.xml'] = ''.join(workbook)
    files['xl/_rels/workbook.xml.rels'] = ''.join(rels)
    files['_rels/.rels'] = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                            '</Relationships>')
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            z.writestr(name, data)


def stamp_pcb(path, by_ref):
    lines = path.read_text().splitlines()
    out = []
    pending = None
    for i, line in enumerate(lines):
        out.append(line)
        m = re.search(r'\(fp_text reference "([^"]+)"', line)
        if m:
            pending = m.group(1)
        if pending and line.startswith('(fp_text value ') and 'JLC_Place' not in '\n'.join(lines[i:i + 6]):
            info = by_ref[pending]
            for field, text in (('Comment', info['comment']), ('JLC_Footprint', info['footprint']), ('JLC_Place', info['place'])):
                out.append(f'(property {g.q(field)} {g.q(text)} (at 0 0 0) (layer "F.Fab") (hide yes) (uuid {g.q(g.uid(path.stem + "/" + pending + "/" + field))}) (effects (font (size 0.8 0.8) (thickness 0.1))))')
            pending = None
        if line == ')':
            pending = None
    path.write_text('\n'.join(out) + '\n')


def write_design_bom(folder, design):
    with (folder / 'BOM.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.writer(f, lineterminator='\n')
        w.writerow(['Reference', 'Value / draft MPN', 'Footprint', 'Quantity per board', 'Status', 'Sheet', 'Comment', 'JLC_Footprint', 'JLC_Place'])
        for c in design.parts:
            w.writerow([c['ref'], c['mpn'], c['fp'], 1, 'DRAFT_REQUIRES_REVIEW', c['group'], g.jlc_comment(c['value']), g.JLC_FP[c['fp']], g.jlc_place(c['fp'])])


def check_against_gerber(sub, parts):
    gerber = next((BASE / 'gerber' / sub).glob('*-F_Paste.gtp'))
    text = gerber.read_text(errors='replace')
    sample = parts[0]
    # Pad 1 center should be a paste flash. Format 4.6, Y already negated.
    x = int(round(sample['pad1'][0] * 1_000_000))
    y = int(round(sample['pad1'][1] * 1_000_000))
    token = f'X{x}Y{y}D03'
    return sample['ref'], token, token in text


def main():
    designs = [g.node(), g.master()]
    for d in designs:
        g.pack(d)
    folders = {'SB26_NODE8_DRAFT': BASE / 'node8', 'SB26_MASTER_IF_DRAFT': BASE / 'master-interface'}
    subs = {'SB26_NODE8_DRAFT': 'node8', 'SB26_MASTER_IF_DRAFT': 'master-interface'}
    for d in designs:
        folder = folders[d.name]
        g.write_schematic(d, folder)
        pcb_path = folder / f'{d.name}.kicad_pcb'
        pcb = parse_pcb(pcb_path)
        smt, skip = rows_for(d, pcb, plot_origin(pcb_path))
        stamp_pcb(folder / f'{d.name}.kicad_pcb', {p['ref']: p for p in smt + skip})
        write_design_bom(folder, d)
        out = BASE / 'smt' / subs[d.name]
        out.mkdir(parents=True, exist_ok=True)
        bom = bom_rows(smt)
        pos = pos_rows(smt)
        write_csv(out / 'BOM.csv', BOM_HEADER, bom)
        write_csv(out / '坐标.csv', POS_HEADER, pos)
        write_csv(out / '不贴.csv', ['Designator', 'Comment', 'Footprint', 'Place', 'Design value'],
                  [[p['ref'], p['comment'], p['footprint'], p['place'], p['value']] for p in sorted(skip, key=lambda z: refkey(z['ref']))])
        write_xlsx(out / 'BOM.xlsx', [('BOM', [BOM_HEADER] + bom),
                                      ('不贴', [['Designator', 'Comment', 'Footprint', 'Place', 'Design value']] +
                                       [[p['ref'], p['comment'], p['footprint'], p['place'], p['value']] for p in sorted(skip, key=lambda z: refkey(z['ref']))])])
        write_xlsx(out / '坐标.xlsx', [('坐标', [POS_HEADER] + pos)])
        hit = check_against_gerber(subs[d.name], smt)
        print(d.name, 'smt', len(smt), 'lines', len(bom), 'skip', len(skip), 'gerber_pad', hit)


if __name__ == '__main__':
    main()
