# H04 电路与PCB第一版

> EDA-v0.1 · 2026-12-14 · **可审阅工程，未批准采购、打样或制造。** 用户本轮授权先设计一版；本页新增料号、参数和尺寸均为待确认的设计假设，不改写之前的确认记录。

本版实际包含**原理图、放置元件并布好铜线的PCB、柜内接线、位号BOM和检查结果**。四块8路板使用同一个节点工程，另有一块主控转接板；ESP32开发板单独安装。工程由可复现脚本生成，采用KiCad文件格式；原理图需KiCad 9或更新版本。每个对外接口的针脚旁都写了它接到哪里，页首有整页说明。尚未在原生KiCad中打开或运行ERC/DRC，第三方解析与独立检查的结果不能替代原生检查。

| 交付 | 直接打开 |
| --- | --- |
| 8路节点板：原理图PDF，含电源、MCU、通信、互锁、两组驱动和16路输入 | [SCHEMATIC_REVIEW.pdf](node8/SCHEMATIC_REVIEW.pdf) |
| 节点板可编辑工程入口 | [SB26_NODE8_DRAFT.kicad_pro](node8/SB26_NODE8_DRAFT.kicad_pro) |
| 节点板根原理图 / PCB | [原理图](node8/SB26_NODE8_DRAFT.kicad_sch) / [PCB](node8/SB26_NODE8_DRAFT.kicad_pcb) |
| 主控转接板 | [原理图PDF](master-interface/SCHEMATIC_REVIEW.pdf) / [工程](master-interface/SB26_MASTER_IF_DRAFT.kicad_pro) / [PCB](master-interface/SB26_MASTER_IF_DRAFT.kicad_pcb) |
| 原理图各部分的作用、参数与计算 | [DESIGN_NOTES.md](DESIGN_NOTES.md) |
| 接头逐针说明、26门线束表、供电与总线连接 | [WIRING.md](WIRING.md) / [CABINET_WIRELIST.csv](review/CABINET_WIRELIST.csv) |
| 位号BOM | [节点板](node8/BOM.csv) / [主控转接板](master-interface/BOM.csv) |
| 嘉立创SMT上传文件（贴片BOM和坐标，插件另表） | [节点板](smt/node8/BOM.csv) / [转接板](smt/master-interface/BOM.csv)，同目录有 xlsx 和坐标 |
| 独立检查与仍需完成的验证 | [CHECKS_AND_RELEASE.md](CHECKS_AND_RELEASE.md) / [机器汇总](review/CHECK_SUMMARY.json) |
| 全柜草案用量（不代表可以按表下单） | [DRAFT_BOM_SUMMARY.csv](review/DRAFT_BOM_SUMMARY.csv) |

## 本版怎么工作

```mermaid
flowchart LR
    ESP[ESP32-S3开发板] --> IF[主控转接板：RS-485收发器＋一选四许可]
    IF <-->|A/B/GND串接| NODE[四块相同8路节点板]
    IF -->|每板独立GRANT/GND| NODE
    NODE --> MCU[STM32G071RBT7]
    MCU --> SAFE[一次触发锁存＋独立限时＋一选八译码]
    SAFE --> CUT[锁电源高边切断]
    SAFE --> DRV[两颗四路智能驱动]
    CUT --> DRV
    DRV --> LOCK[8把12V锁]
    SENSOR[8门位置＋8扣合预留] --> MCU
    DRV -->|电流与故障| MCU
```

RS-485传命令和诊断数据；GRANT是另一组实体许可线。主控板在正常逻辑条件下只允许一个节点，节点板再选择一个通道，独立计时器限制本次通电窗口。**这不是经过单故障安全认证的系统**；地址切换时序、短路、器件失效和供电异常仍要验证。

## 走线图

两块板的顶层和底层分开画在 [ROUTING.md](ROUTING.md)。锁功率、控制 12V、3.3V、RS-485、许可、门磁和扣合用不同颜色，线宽按现有铜线。图没有改 PCB 或 Gerber。

## PCB预览

节点板暂定**180×130 mm、2层、1.6 mm、1 oz**；主控转接板**80×65 mm、2层**。这是为审阅预留的空间，不能视为已与柜体安装孔、后部40 mm空间或接头高度配合。节点板按底座干燥设备舱内安装评审，不安排在湿伞区。下面两张是两层叠在一起的铜线预览；分层走线看上面的走线图。

![8路节点板铜线预览](node8/PCB_PREVIEW.png)

![主控转接板铜线预览](master-interface/PCB_PREVIEW.png)

预览由相同网表、封装坐标和真实FreeRouting SES铜线生成，并非KiCad截图或3D实物图。各层SVG位于各板目录；填充后的地铜、铜线和过孔保存在PCB文件中。

## 打开和复现

1. 保持整个`eda-v0.1`目录结构，分别打开两块板的`.kicad_pro`。根原理图包含子页，板间同名网络不通过项目文件互相连接；实际柜内连线以接线文档为准。
2. 原理图内嵌符号；封装库在`Sharebox26_Draft.pretty`，各工程`fp-lib-table`使用相对路径。符号按物理脚号显示，后续需替换/复核符合采购料号的正式库元件。
3. `tools/generate.py`生成未布线板、原理图、DSN、网表和BOM，**再次运行会覆盖人工编辑**。不要把它当作在KiCad里编辑后的无损更新工具。
4. 用FreeRouting CLI 2.6.0对各板DSN运行`-de 输入.dsn -do 输出.ses -mp 30 -mt 2`，再运行`tools/finish.py`。后者需要Python、Shapely 2.1+、Pillow、ReportLab；它导入SES、拓宽可容纳的锁电源铜线和3.3V、生成底层地铜、检查和预览。未把下载的EDA工具或厂家PDF加入仓库。
5. KiUtils 1.4.x用于额外文件解析。`gerber/`里是KiCad 8.0.4导出的2层Gerber和钻孔，丝印为REVIEW ONLY。原生ERC、DRC、封装与机械审核仍属于下一阶段。
