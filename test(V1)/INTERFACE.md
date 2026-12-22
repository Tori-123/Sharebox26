# V1 联调接口

网页访问本机服务。ESP32 和模拟设备通过 HTTP 主动访问设备接口。默认网页 `http://127.0.0.1:3270`。实体设备端口建议为 `3271`，只在明确启用实体模式后绑定到电脑的测试网卡 IP。台架允许三个物理通道，编号由 `DEVICE_CHANNELS` 配置并以接线记录为准。模拟通道为 1、2、3。每次命令只包含一个通道，三个通道共用一条待处理命令。

两个设备端点都使用 `Authorization: Bearer <device-token>`，独立凭据绑定到设备 ID 和模式。凭据通过现场本地方式交换。普通 HTTP 仅用于团队控制的隔离测试 Wi-Fi。

## 设备轮询

`POST /v1/devices/{deviceId}/poll`

请求体为 `{"bootId":"esp-boot-123"}`，`bootId` 每次设备启动生成。轮询携带心跳。后端原子领取命令，每个命令只交付一次。成功响应为：

```json
{
  "command": {
    "id": "req-123",
    "action": "unlock",
    "channel": 1,
    "ttlMs": 3000
  }
}
```

无命令返回 `{"command":null}`。命令默认排队有效期为 5 秒，`ttlMs` 为派发时的剩余时间。设备用本轮请求发出时的单调时钟值作为保守起点，超过 `ttlMs` 放弃执行。一次最多有一个等待派发或回执的命令。网页的重复请求复用已有结果或显示忙碌。设备校验命令格式、通道、时限和 ID，并去重。建议设备每 500 毫秒轮询一次，可以等待本轮请求完成后再轮询。3.5 秒未收到轮询即视为离线，派发后最长等待回执 8 秒。

## 回传结果

`POST /v1/devices/{deviceId}/results`

```json
{
  "bootId": "esp-boot-123",
  "id": "req-123",
  "channel": 1,
  "status": "controller_ack",
  "doorState": "unknown"
}
```

| 状态 | 含义 |
| --- | --- |
| `controller_ack` | 控制板确认该指令，页面显示「控制板已应答」 |
| `door_open_confirmed` | 实体门状态反馈确认已开，模拟模式可生成对应模拟反馈 |
| `rejected` | 指令被设备或控制板明确拒绝 |
| `expired` | 指令在执行前已超时 |
| `io_error` | 串口或控制板通信失败，锁状态可能未知 |

`doorState` 允许 `unknown`、`open`、`closed`。没有可靠反馈时填 `unknown`。每条命令回传一个最终结果，有可靠的开门反馈时回传 `door_open_confirmed`，仅收到控制板应答时回传 `controller_ack`。设备回执必须匹配派发记录的 ID、设备会话和通道。成功响应为 `{"accepted":true}`，允许在当前设备会话内幂等地重传相同回执。设备离线或超过回执期限时，页面标记「结果未知」并要求现场核对。任何疑似已执行的命令都禁止自动重发。服务重启或设备会话变化后，之前未完成的操作作废并要求重新确认。
