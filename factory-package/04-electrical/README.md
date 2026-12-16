# 电气、线束与板卡安装接口

本章集中机械工厂与电气装配方需要核对的安装和线束输入；板卡原生工程及针位位于 [06-pcb-review](../06-pcb-review/README.md)。

| 文件 | 内容 |
| --- | --- |
| [NODE_CHANNELS.csv](NODE_CHANNELS.csv) / [channel-map.json](channel-map.json) | 26门到四节点、32通道中的26路有效映射；6路备用禁用 |
| [CABINET_WIRELIST.csv](CABINET_WIRELIST.csv) | 78条锁/门位置/扣合预留的逻辑接口与板端针位记录；扣合未装不代表已有反馈 |
| [LIGHTING_SCHEDULE.csv](LIGHTING_SCHEDULE.csv) | 26段灯位、净宽与候选长度，合计4.04m；额定电压/功率未选 |
| [COMPONENT_PLACEMENT.csv](COMPONENT_PLACEMENT.csv) | 主控、四节点、配电、灯控、电源的占位坐标；除板框外多为暂定外形 |
| [ROUTING_CONCEPT.csv](ROUTING_CONCEPT.csv) | 三维中心线路径，含供电、锁、反馈、照明及湿区导排水方向；不是裁线长度 |
| [SYSTEM_BOM.csv](SYSTEM_BOM.csv) | 现有整柜物料及来源/数量口径；准确型号与报价待确认，注意成套和子项去重 |
| [LOAD_BUDGET.md](LOAD_BUDGET.md) | 功耗与电源裕量的假设算例，不是确认的整柜负载 |
| [POWER_DISTRIBUTION.md](POWER_DISTRIBUTION.md) | 控制/锁/照明独立分支、压降及现场待补数据 |
| [LIGHTING_CONTROL.md](LIGHTING_CONTROL.md) / [H06_LIGHTING.md](H06_LIGHTING.md) | 统一照明、周定时、自动/关/常亮及灯槽/柔光罩要求 |

## 机械配合基线

- 底座设备舱高400mm。4块180×130mm节点板在后部并列竖装，80×65mm转接板、ESP32开发板、降压、配电和灯控在前部，均为安装评审布局。真实端子伸出、离板高度、孔位、工具与拆卸空间另核。
- 主控ESP32-S3-DevKitC-1U-N16R8，节点STM32G071RBT7；主控→节点01→02→03→04为非隔离RS-485菊花链，独立GRANT分别直达各节点；电源为分支配电，不能混成同一种拓扑。
- XG07B金属12V锁共26把；每格有独立门位置检测，扣合反馈预留；一次只给一把锁通电。锁实际外形、安装孔、极性、动作电流波形及门磁型号仍需资料/样品。
- 每格预装锁、门反馈、灯及短线束后螺接入外框，再通过可达、干燥、有防错和应力释放的接口插接。LOCK/DOOR/LED是功能组，不能将3D小块数当作实际接头数量或针位。
- 锁和电源、信号、照明分槽；负载正负成对回线，不借信号参考地返回锁电流。RS-485、GRANT、门反馈不是同一种线路。
- 电源外置干燥保护位置，实际位置及主干距离待现场确认。**12V为锁电压，灯带电压待定**；灯带和电源需按全亮＋单锁条件核算后确认。

线束真实长度、余量、线径、接头、固定、槽容量和防水进线图由机械/电气装配方共同回传。当前0.7m采购记录及H05算例不是新柜体的实测线长，不直接用于裁线下单。
