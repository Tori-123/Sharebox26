"""Build H07 schedules from the current procurement table and H01 model."""

import csv
import json
from pathlib import Path


folder = Path(__file__).resolve().parent
hardware = folder.parents[1]
model = json.loads((folder.parent / "H01-layout/layout-model.json").read_text())
cells = sorted(model["cells"], key=lambda cell: cell["id"])
assert len(cells) == len({cell["id"] for cell in cells}) == 26
rows = sorted({cell["z"] for cell in cells}, reverse=True)
row_names = {height: f"横排{i + 1}" for i, height in enumerate(rows)}
assert len(rows) == 7

with (folder / "LIGHTING_SCHEDULE.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow([
        "灯段编号", "格号", "分区", "横排", "目标净宽_mm", "左端留量假设_mm",
        "右端留量假设_mm", "候选安装长度_mm", "实际裁剪长度_mm", "灯带电压_V", "功率_W",
    ])
    for cell in cells:
        writer.writerow([
            "LED-" + cell["id"], cell["id"], cell["zone"], row_names[cell["z"]],
            cell["clear"][0], 20, 20, cell["clear"][0] - 40,
            "待剖面及裁剪节距", "待选", "待选型核算",
        ])

procurement = hardware / "procurement/PURCHASE_LIST.md"
materials = []
for line in procurement.read_text().splitlines():
    if line.startswith("| MAT-"):
        fields = [value.strip() for value in line.strip().strip("|").split("|")]
        assert len(fields) == 12, fields
        materials.append(fields)
assert len({row[0] for row in materials}) == len(materials)

updates = {
    "MAT-017": ("4块相同8路节点板，现有2层EDA-v0.1方案", "板方案已确认，评审与验证待完成"),
    "MAT-032": ("TPS4H160 B版，每节点2颗，整柜8颗", "路线已确认，采购料号/限流/散热待核"),
    "MAT-033": ("非隔离RS-485，THVD1410D草案共5端", "非隔离已确认，接口保护与料号待核"),
    "MAT-035": ("主控转接板1块及安装配套，现有2层EDA-v0.1", "板方案已确认，装配接口待核"),
}
with (folder / "SYSTEM_BOM.csv").open("w", newline="") as stream:
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerow([
        "物料编号", "分类", "名称", "规格与确认状态", "关联任务", "设计数量", "单位",
        "已有", "待购", "负责人", "状态", "计价与装配备注", "单价区间", "交期", "替代条件",
    ])
    for fields in materials:
        if fields[0] in updates:
            fields[3], fields[10] = updates[fields[0]]
        if fields[0] == "MAT-032":
            fields[5] = "8"
        if fields[0] == "MAT-035":
            fields[5] = "1块及安装配套"
        writer.writerow(fields + [
            "待同版本报价", "待供应商确认", "按功能、额定值、封装、针位和结构配合复核，变更由用户确认",
        ])
    writer.writerow([
        "MAT-020/024子项", "照明控制", "定时器、三档开关与功率开关",
        "全柜统一控制，准确型号与灯带电压及电流配合",
        "H05/H06/H07", "1", "套", "待核实", "待核实", "待认领",
        "功能方案已同意，器件参数待核", "计入配电和照明报价，避免重复计费",
        "待同版本报价", "待供应商确认", "核对直流额定、时钟保持、触点及浪涌，变更由用户确认",
    ])

summary = {
    "layout": model["version"],
    "cells": len(cells),
    "rows": len(rows),
    "net_width_sum_mm": sum(cell["clear"][0] for cell in cells),
    "end_allowance_each_mm_assumed": 20,
    "candidate_installed_strip_total_mm": sum(cell["clear"][0] - 40 for cell in cells),
    "strip_voltage": "unselected",
    "switching": "all strips together",
    "procurement_rows_read": len(materials),
    "lighting_control_assembly_extra_row": 1,
    "purchase_length": "pending profile, cut pitch, connectors and spares",
}
assert summary["candidate_installed_strip_total_mm"] == 4040
(folder / "SCHEDULE_CHECK.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
print(json.dumps(summary, ensure_ascii=False))
