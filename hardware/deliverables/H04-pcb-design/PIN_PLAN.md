# STM32G071RBT7节点引脚草案

> H04-pin-v0.2 · 2026-12-14 · 与EDA-v0.1原理图一致；未批准生产。

[H04入口](README.md) · [实际电路](eda-v0.1/README.md) · [机器分配表](pin-plan.json)

用户授权先设计一版，本表替代此前45信号预分配。PB0～PB2改为一选八地址，PB3作为提前关断保持；PB4～PB7释放。仅保留PC2维护LED，增加PC4/ADC_IN17的锁电源采样；PC3不用于ADC。

| 网络信号 | MCU端口 | LQFP64物理脚 | 类型 |
| --- | --- | --- | --- |
| DOOR6 | PC11 | 1 | input |
| DOOR7 | PC12 | 2 | input |
| RESET_N | NRST | 12 | input |
| ID0 | PC0 | 13 | input |
| ID1 | PC1 | 14 | input |
| HEARTBEAT | PC2 | 15 | output |
| CURRENT1 | PA0 | 17 | input |
| CURRENT2 | PA1 | 18 | input |
| VIN_ADC | PA2 | 19 | input |
| FAULT1_N | PA3 | 20 | input |
| FAULT2_N | PA4 | 21 | input |
| PULSE_TRIG | PA5 | 22 | output |
| SAFE_GRANT | PA6 | 23 | input |
| ACTUATE | PA7 | 24 | input |
| VS_ADC | PC4 | 25 | input |
| SEL0 | PB0 | 27 | output |
| SEL1 | PB1 | 28 | output |
| SEL2 | PB2 | 29 | output |
| DIAG2_L | PB10 | 30 | output |
| DIAG2_H | PB11 | 31 | output |
| RS_DIR | PA8 | 36 | output |
| UART_TX | PA9 | 37 | output |
| DOOR1 | PC6 | 38 | input |
| DOOR2 | PC7 | 39 | input |
| LATCH7 | PD8 | 40 | input |
| LATCH8 | PD9 | 41 | input |
| UART_RX | PA10 | 42 | input |
| SWDIO | PA13 | 45 | bidirectional |
| SWCLK | PA14 | 46 | input |
| DOOR3 | PC8 | 48 | input |
| DOOR4 | PC9 | 49 | input |
| DOOR8 | PD0 | 50 | input |
| LATCH1 | PD1 | 51 | input |
| LATCH2 | PD2 | 52 | input |
| LATCH3 | PD3 | 53 | input |
| LATCH4 | PD4 | 54 | input |
| LATCH5 | PD5 | 55 | input |
| LATCH6 | PD6 | 56 | input |
| REQUEST_HOLD | PB3 | 57 | output |
| DIAG1_L | PB8 | 62 | output |
| DIAG1_H | PB9 | 63 | output |
| DOOR5 | PC10 | 64 | input |

共42个有网络的非电源脚，包含NRST、SWD；不能与旧表不含NRST的45信号口径直接比较。

物理6/7/8脚为VBAT/VREF+/VDD接3.3V，9脚VSS接GND；未用端口在原理图标NC。片内时钟，PF0/PF1、PC14/PC15等未用。

PA9/PA10为USART1 AF1；PA0/1/2为ADC_IN0/1/2，PC4为ADC_IN17。PA13/PA14保留SWD，PA14还涉及BOOT0；PA8/PA9/PA10的UCPD默认行为与启动选项必须在固件设计中核对。

12V和有源传感器不能直接接MCU。电流、电压输入已有分压/限流/滤波/钳位草案；还未做真实硬件或原生ERC验证。扣合未安装时为UNAVAILABLE。

SAFE_GRANT/ACTUATE是逻辑观察；LOCK_VS ADC是电源节点采样。两者不能替代物品归还判定或单故障安全验证。

[厂家依据：Figure 9、Table 12～16](https://www.st.com/resource/en/datasheet/stm32g071rb.pdf)。
