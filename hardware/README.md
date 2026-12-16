# Hardware 工作区

> 仓库内工作区 · 对应 PRD v1.3 · H01初版已交付、最终验收待补；H02方案与询价包已整理，M1/26门放大窗/排水顶面及全包预算已确认，制作规格待核实

负责柜体大小、材质、格口数量与分配、门锁与感知、PCB、供电、灯光、BOM、装配和维护方案。

## 入口

- [工厂加工资料包：尺寸、结构、装配、电气、三维与PCB评审](../factory-package/README.md)
- [统一产品需求](../PRD.md)
- [全局任务与依赖](../TASKS.md)
- [本工作区任务及验收](TASKS.md)
- [产物归档说明](deliverables/README.md)
- [采购清单与数据归档](procurement/README.md)
- [H01 柜体、物品与格口布局方案](deliverables/H01-layout/README.md)
- [H02 材料、结构与户外安装候选方案](deliverables/H02-materials-structure/README.md)

## 如何开始

当前 [H01-v0.6](deliverables/H01-layout/README.md)按用户最新要求改为横向分层：上A12（4×3）、中T6（上四下二）、下层B4/C4各2×2并列。用户商品移到中层突出，26门及单格宽高保持；B区净深500 mm，其余约320 mm，外形暂估1000×600×2000 mm；B5和便携伞能力保留。已同步 [逐格表](deliverables/H01-layout/CELL_SCHEDULE.md)、[样品/场地评审](deliverables/H01-layout/FIT_AND_SITE_REVIEW.md)与H02图示，用户尚未选定实物。后续核对R05/R06、门框与锁位、湿区隔离及安装，不按布局图直接加工。

## 协作边界

与 Software 共用柜体—设备—格口—锁的编号和接口；向联调评审提供新设计与验证输入。旧 CAD 不恢复。

H02已确认室外直接淋雨、钣金外包、M1镀锌钢板＋户外涂层、26扇户外PC整片商品门（2026-12-10更新，中间必须透明、四周磨砂可选），以及5000元含税、运输、安装及基础固定的结构总上限。旧金属门叶嵌窗方向被整片PC门替代，顶部改选贴近柜体、向侧后方导水的排水顶面。门板厚度、磨砂工艺、连接与最终结构仍由厂家校核后再请用户确认；26门密封、接缝、顶面排水、冷凝及固定需要完整评审，不能把H01几何预算当作户外制造合格结论。

## 本工作区任务

| 编号 / GitHub Issue | 任务详情 |
| --- | --- |
| [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2) | [确定目标物品、柜体大小、格口数量及分配](TASKS.md#h01) |
| [H02 / #3](https://github.com/Tori-123/Sharebox26/issues/3) | [确定材质、结构、门体及安装方案](TASKS.md#h02) |
| [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4) | [确定锁控、状态感知与格口寻址方案](TASKS.md#h03) |
| [H04 / #8](https://github.com/Tori-123/Sharebox26/issues/8) | [完成 PCB 架构、驱动通道与接口定义](TASKS.md#h04) |
| [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6) | [核算供电、同时动作限制、保护及散热](TASKS.md#h05) |
| [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5) | [确定灯光、状态提示与开门交互](TASKS.md#h06) |
| [H07 / #9](https://github.com/Tori-123/Sharebox26/issues/9) | [汇总新设计、BOM、成本及装配维护方案](TASKS.md#h07) |

本文件夹保存此方向的任务和产物，不另建一份产品需求。调研或设计没有结论时应记录待确认，不能用文件夹创建代替任务完成。

H02用途配色已确认：A其他物品12门蓝、T用户商品6门紫、B折叠伞4门绿、C纸本4门黄，门板四周同用途同色，中间透明；实际色样/色号与加工工艺仍待确认。

## 2026-12-16 H01～H07统一接口

2026-12-16统一尺寸接口：H01-v0.6中仅B01～B04雨伞格可用净深500 mm，其余A/C/T区22格约320 mm，本版按320 mm建模；外深按最深B区暂估600 mm，平齐外壳为草图假设，待工厂复核。正面宽高、门号、26通道及原逻辑映射保持。

[三维建模源文件](deliverables/H07-assembly/3d-layout/cabinet-layout.scad) · [离线交互查看器](deliverables/H07-assembly/3d-layout/cabinet-3d.html) · [安装图与占位说明](deliverables/H07-assembly/3d-layout/README.md) · [H06照明](deliverables/H06-lighting/README.md)
