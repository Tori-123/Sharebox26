# STM32G071RBT7节点引脚预分配

> H04-pin-v0.1 · 2026-12-14 · **待用户及电气评审，不可按此直接接线/投板。**

[H04入口](README.md) · [机器可读草案](pin-plan.json) · [信号预算](NODE_REQUIREMENTS.md)

用户已确认按STM32G071RBT7细化，并采用带电流与故障诊断的智能驱动方向。以下在“两颗四路驱动、各自复用电流输出”的条件下预分配45个MCU信号；准确驱动料号和保护电路未定，改动时必须回传本表。GPIO网络名不是外部连接器针号，板上物理脚号待最终符号库/封装校核后另发。

| 信号 | 暂用MCU端口 | 分组 | 仍需审核 |
| --- | --- | --- | --- |
| LOCK_CMD_01 | PB0 | 锁输出控制 | D07/D09 |
| LOCK_CMD_02 | PB1 | 锁输出控制 | D07/D09 |
| LOCK_CMD_03 | PB2 | 锁输出控制 | D07/D09 |
| LOCK_CMD_04 | PB3 | 锁输出控制 | D07/D09 |
| LOCK_CMD_05 | PB4 | 锁输出控制 | D07/D09 |
| LOCK_CMD_06 | PB5 | 锁输出控制 | D07/D09 |
| LOCK_CMD_07 | PB6 | 锁输出控制 | D07/D09 |
| LOCK_CMD_08 | PB7 | 锁输出控制 | D07/D09 |
| DOOR_01 | PC6 | 门位置 | D11/D17 |
| DOOR_02 | PC7 | 门位置 | D11/D17 |
| DOOR_03 | PC8 | 门位置 | D11/D17 |
| DOOR_04 | PC9 | 门位置 | D11/D17 |
| DOOR_05 | PC10 | 门位置 | D11/D17 |
| DOOR_06 | PC11 | 门位置 | D11/D17 |
| DOOR_07 | PC12 | 门位置 | D11/D17 |
| DOOR_08 | PD0 | 门位置 | D11/D17 |
| LATCH_01 | PD1 | 扣合预留 | D12 |
| LATCH_02 | PD2 | 扣合预留 | D12 |
| LATCH_03 | PD3 | 扣合预留 | D12 |
| LATCH_04 | PD4 | 扣合预留 | D12 |
| LATCH_05 | PD5 | 扣合预留 | D12 |
| LATCH_06 | PD6 | 扣合预留 | D12 |
| LATCH_07 | PD8 | 扣合预留 | D12 |
| LATCH_08 | PD9 | 扣合预留 | D12 |
| DRV1_SEL0 | PB8 | 驱动诊断选择 | D07 |
| DRV1_SEL1 | PB9 | 驱动诊断选择 | D07 |
| DRV2_SEL0 | PB10 | 驱动诊断选择 | D07 |
| DRV2_SEL1 | PB11 | 驱动诊断选择 | D07 |
| DRV1_CURRENT | PA0 | 电流ADC | D07/D08 |
| DRV2_CURRENT | PA1 | 电流ADC | D07/D08 |
| DRV1_FAULT | PA3 | 驱动故障 | D07 |
| DRV2_FAULT | PA4 | 驱动故障 | D07 |
| RS485_TX | PA9 | RS-485 | D05 |
| RS485_RX | PA10 | RS-485 | D05 |
| RS485_DIRECTION | PA8 | RS-485 | D05 |
| PULSE_TRIGGER | PA5 | 独立硬件保护相关 | D09/D10 |
| PERMIT_STATUS | PA6 | 独立硬件保护相关 | D09/D10 |
| CUTOFF_FEEDBACK | PA7 | 独立硬件保护相关 | D09/D10 |
| NODE_ID0 | PC0 | 节点ID | D19 |
| NODE_ID1 | PC1 | 节点ID | D19 |
| SUPPLY_SENSE | PA2 | 电压ADC | D13/D14 |
| SWDIO | PA13 | 调试 | D19 |
| SWCLK | PA14 | 调试 | D19 |
| MAINT_LED1 | PC2 | 板内提示预留 | D16/D19 |
| MAINT_LED2 | PC3 | 板内提示预留 | D16/D19 |

## 核对结果与未决项

- 已按ST数据手册LQFP64端口表核对上述端口名称，未重复分配。PA9/PA10对应USART1 TX/RX；PA0/PA1/PA2用于ADC候选，PA13/PA14保留SWD。这里只完成端口/功能草案核对，尚未通过原理图、电平或复位行为审核。
- PF0/PF1留作时钟相关评审，PF2-NRST保留复位，PC14/PC15暂不占用；电源、模拟参考、地和去耦须在原理图单独完整列出，不包含在45个GPIO信号中。
- PA14涉及启动/调试，PA8/PA9/PA10涉及UCPD相关复用与默认行为；需按手册处理启动选项、dead-battery等配置。不能凭UART复用表忽略上电状态。
- 锁驱动控制必须有经审核的上电关闭/许可门控；MCU写入低电平不能替代独立硬件截止。
- 12V供电、锁线和外部传感器电压不得直接接MCU；ADC分压、限压、滤波、电平及输入保护都待选型/计算。
- PULSE_TRIGGER/PERMIT_STATUS/CUTOFF_FEEDBACK仅预留接口位置，实际方向和实现须D09/D10确认；未设计反馈时不得报告已检测到硬件切断。
- 板内两路维护LED为候选，不是已批准装灯。扣合传感器未配置时上报UNAVAILABLE。

下一步：选准确驱动、RS-485收发器/隔离、传感器与低压电源方案，补齐引脚电气表和保护计算后，连同原理图/BOM整批提交用户确认。

依据：[ST STM32G071x8/xB数据手册，图9、表12～16](https://www.st.com/resource/en/datasheet/stm32g071rb.pdf)。
