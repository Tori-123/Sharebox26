# PCB评审参考工程

本目录保留当前H04的原生工程与资料结构，供电子装配方审阅。**已确认电路架构与板方案，不等于已完成制造放行。** 原生ERC/DRC、封装/连接器/机械配合及电气/热/实物验证仍待完成。

| 对象 | 数量 | 打开文件 |
| --- | --- | --- |
| 同款8路节点板 | 4块 | [SB26_NODE8_DRAFT.kicad_pro](eda-v0.1/node8/SB26_NODE8_DRAFT.kicad_pro)；[原理图PDF](eda-v0.1/node8/SCHEMATIC_REVIEW.pdf) |
| 主控转接板 | 1块 | [SB26_MASTER_IF_DRAFT.kicad_pro](eda-v0.1/master-interface/SB26_MASTER_IF_DRAFT.kicad_pro)；[原理图PDF](eda-v0.1/master-interface/SCHEMATIC_REVIEW.pdf) |
| 接线与针位 | — | [WIRING.md](eda-v0.1/WIRING.md) |
| 工程总说明与BOM/SMT索引 | — | [原工程README](eda-v0.1/README.md) |
| 检查与放行缺口 | — | [CHECKS_AND_RELEASE.md](eda-v0.1/CHECKS_AND_RELEASE.md) |

节点板现有板框180×130mm、2层、1.6mm、1oz；转接板80×65mm、2层。不要只按板框认定端子、支柱、线束弯曲和检修空间已满足。原理图子页与相对封装库须保留目录结构。

Gerber、钻孔、SMT BOM/坐标、网表、PDF和既有检查文件均随原工程收录，仅代表现有评审版本。原工程生成脚本再次运行会覆盖板文件；资料整理过程未运行该生成器，也未改变PCB铜线、针位或封装。

本章用于PCB及电子协作方；钣金工厂从板框、孔位与安装/线束接口提出配合问题。未给本包新增“生产已批准”或“测试已通过”状态。
