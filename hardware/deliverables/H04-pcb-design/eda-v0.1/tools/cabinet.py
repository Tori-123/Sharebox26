#!/usr/bin/env python3
import json,csv,collections
from pathlib import Path
import generate as g
B=g.BASE;source=json.loads((B.parents[1]/'H03-lock-control'/'channel-map.json').read_text())
with (B/'review'/'CABINET_WIRELIST.csv').open('w') as f:
 w=csv.writer(f,lineterminator="\n");w.writerow(['Cell','Node','Channel','Function','H03 logical connector','PCB connector','Pin 1','Pin 2','End device','Status','Length mm'])
 for cell in source['cells']:
  ch=cell['channel'];node=cell['node_id'];name=cell['cell_id']
  for function,prefix,key,p1,end,status in [('lock','JL','lock_connector','switched positive output','XG07B metal 12V coil','polarity and pulse pending'),('door','JD','door_connector','dry contact signal','independent door-position dry contact','sensor model NO/NC pending'),('latch','JS','latch_connector','dry contact signal','optional independent latch feedback','reserved UNAVAILABLE until installed')]:
   w.writerow([name,node,ch,function,cell[key],prefix+f'{ch:02}',p1,'GND',end,status,'TBD measured route'])
summary=collections.defaultdict(lambda:collections.Counter());details={}
for d,qty in [(g.node(),4),(g.master(),1)]:
 for c in d.parts:
  if c['ref'].startswith('TP'):continue
  key=(c['value'],c['fp']);summary[key]['node8' if qty==4 else 'master']+=1
with (B/'review'/'DRAFT_BOM_SUMMARY.csv').open('w') as f:
 w=csv.writer(f,lineterminator="\n");w.writerow(['Draft item / MPN','Footprint','Per node board','Per master interface','Total for 4 nodes + 1 interface','Order status'])
 for (value,fp),counts in sorted(summary.items()):w.writerow([value,fp,counts['node8'],counts['master'],4*counts['node8']+counts['master'],'DRAFT not approved; exact MPN/holder/header assembly requires review'])
# Replace old port-only draft with the actual schematic pin assignment, preserving the previous plan in Git history.
d=g.node();g.pack(d);u=next(c for c in d.parts if c['ref']=='U1');signals=[]
for pin,net in u['pins'].items():
 if not net or net in ['+3V3','GND']:continue
 signals.append(dict(signal=net,mcu_pin=u['names'][pin],physical_pin=int(pin),mode=g.pin_type(u,pin),status='eda_v0.1_draft_not_final_approved'))
root=B.parent
(root/'pin-plan.json').write_text(json.dumps(dict(version='H04-pin-v0.2',date='2026-12-14',status='schematic_draft_not_for_manufacturing',mcu_design_input='STM32G071RBT7',mcu_package_candidate='LQFP64',driver_assumption='2x TPS4H160BQPWPRQ1 provisional',source='https://www.st.com/resource/en/datasheet/stm32g071rb.pdf',signal_count=len(signals),signals=signals),ensure_ascii=False,indent=2)+'\n')
s=['# STM32G071RBT7节点引脚草案','', '> H04-pin-v0.2 · 2026-12-14 · 与EDA-v0.1原理图一致；未批准生产。','', '[H04入口](README.md) · [实际电路](eda-v0.1/README.md) · [机器分配表](pin-plan.json)','', '用户授权先设计一版，本表替代此前45信号预分配。PB0～PB2改为一选八地址，PB3作为提前关断保持；PB4～PB7释放。仅保留PC2维护LED，增加PC4/ADC_IN17的锁电源采样；PC3不用于ADC。','', '| 网络信号 | MCU端口 | LQFP64物理脚 | 类型 |','| --- | --- | --- | --- |']
for z in signals:s.append(f'| {z["signal"]} | {z["mcu_pin"]} | {z["physical_pin"]} | {z["mode"]} |')
s += ['',f'共{len(signals)}个有网络的非电源脚，包含NRST、SWD；不能与旧表不含NRST的45信号口径直接比较。','', '物理6/7/8脚为VBAT/VREF+/VDD接3.3V，9脚VSS接GND；未用端口在原理图标NC。片内时钟，PF0/PF1、PC14/PC15等未用。','', 'PA9/PA10为USART1 AF1；PA0/1/2为ADC_IN0/1/2，PC4为ADC_IN17。PA13/PA14保留SWD，PA14还涉及BOOT0；PA8/PA9/PA10的UCPD默认行为与启动选项必须在固件设计中核对。','', '12V和有源传感器不能直接接MCU。电流、电压输入已有分压/限流/滤波/钳位草案；还未做真实硬件或原生ERC验证。扣合未安装时为UNAVAILABLE。','', 'SAFE_GRANT/ACTUATE是逻辑观察；LOCK_VS ADC是电源节点采样。两者不能替代物品归还判定或单故障安全验证。','', '[厂家依据：Figure 9、Table 12～16](https://www.st.com/resource/en/datasheet/stm32g071rb.pdf)。']
(root/'PIN_PLAN.md').write_text('\n'.join(s)+'\n')
print('26 cells, 78 wiring rows;',len(signals),'MCU non-power nets')
