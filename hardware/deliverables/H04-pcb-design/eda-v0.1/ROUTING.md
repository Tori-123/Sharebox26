# 两块板的走线图

> EDA-v0.1 草案 · 2026-12-17。图按已经布好的铜线绘制，没有改 PCB、Gerber 或线宽。从元件面看，底层不镜像。这不是打样文件。

柜内板与板之间的接线仍看 [WIRING.md](WIRING.md)。这里只画每块板自己的铜线。

| 板 | 顶层 F.Cu | 底层 B.Cu |
| --- | --- | --- |
| 8 路节点板，180×130 mm | [routing/node8-F.Cu.png](routing/node8-F.Cu.png) | [routing/node8-B.Cu.png](routing/node8-B.Cu.png) |
| 主控转接板，80×65 mm | [routing/master-interface-F.Cu.png](routing/master-interface-F.Cu.png) | [routing/master-interface-B.Cu.png](routing/master-interface-B.Cu.png) |

四块节点用同一张节点走线图。板上的地址跳线区分节点 01～04，不另画四套走线。

## 颜色

| 颜色 | 线类 | 线宽 |
| --- | --- | --- |
| 橙红 | 锁功率：`LOCK_RAW`、`LOCK_FUSED`、`LOCK_12`、`LOCK_VS`、`LOCK1`～`LOCK8` | 规则 0.50 mm；空隙允许处加到 1.20 mm。驱动焊盘出口有局部颈缩 |
| 褐 | 控制 12V：`CTRL_RAW`、`CTRL_FUSED`、`CTRL_12` | 0.50 mm |
| 黄 | 3.3V | 放得下的线段 0.50 mm，其余 0.20 mm |
| 蓝 | RS-485：`BUS_A`、`BUS_B`、终端 `TERM_B` | 0.20 mm |
| 绿 | 许可：`GRANT`、`GRANT_EXT`，主控板上是 `GRANT1`～`GRANT4` | 0.20 mm |
| 青 | 门磁 `DOOR*`、扣合预留 `LATCH*` | 0.20 mm |
| 深灰 | 其他信号 | 0.20 mm |
| 浅绿色块 | 只出现在底层，是地铜 | 地线铜宽规则 0.50 mm，不再在地铜上重复描一遍 |

棕圈是过孔。黄块是焊盘。只标了连接器、芯片、保险、开关和上面这些粗线的网名，电阻电容不逐个写位号。

## 节点板

电源从左下角 `J1` 进来。控制 12V 经 `F1` 到降压模块，得到 3.3V，供给 MCU、收发器和逻辑。锁 12V 经 `F2`、高边开关，再进两颗驱动 `U4`/`U5`，然后分到 `JL01`～`JL08`。

锁的正输出尽量走顶层。`LOCK_VS` 仍有约 79 mm 只到 0.50 mm，是旁边没有空隙，不是还可以直接改成 1.20 mm。这段按 1 oz、2.5 A 估算温升偏高，图上比旁边的锁线细。

`J2`/`J3` 的 A/B 接到收发器，再进 MCU。许可从 `J5` 进来，不和锁电流走同一条铜。门磁 `JD01`～`JD08`、扣合预留 `JS01`～`JS08` 各自回线后进 MCU。底层整板是地铜，锁电流的回流走这层地，再从 `J1` 的 GND 脚出去；信号参考地不拿去当另一块板的锁回线。

## 主控转接板

这块板没有锁电流。上方 `J1` 接 ESP32 开发板的 3.3V、地、串口、方向和两根节点选择。左侧 `J2`/`J3` 是 RS-485 的进和出，A 对 A、B 对 B。下方 `JG1`～`JG4` 各出一路许可。3.3V 和地按 0.50 mm，其余信号 0.20 mm。交叉的串口和许可走到了底层，底层同样有地铜。

## 重新出图

```bash
python3 tools/routing_drawing.py
```

脚本只读 `design.json` 和 `ROUTED_COPPER.json`。再次运行不会改原理图、PCB 或 Gerber。
