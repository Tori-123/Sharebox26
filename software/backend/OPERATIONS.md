# 小程序运营端与数据接口

扫码进入小程序后，普通用户在首页或柜体图查看可买、可租的物品。运营人员登录后从「运营」进入授权柜体的工作台。微信登录与既有校园身份绑定，柜体权限按账号分配。本地预览用「值班员」和演示码 `260026`。

| 工作台栏目 | 运营任务 |
| --- | --- |
| 待办 | 查看待归还验收、异常、信誉复核、待登记结算及审核数量 |
| 库存和审核 | 核对个人商品并上架或退回，编辑或撤下项目方库存 |
| 设备 | 查看当前柜体，对指定格口停用或恢复，登记整柜检修 |
| 记录 | 查看当前柜体最近的操作时间、操作者、操作类型和结果 |

## 访问约定

客户端向同一个后端请求 JSON，业务接口携带 `Authorization: Bearer <token>`。写请求携带 `Idempotency-Key`，网络重试沿用相同的键和请求内容。鉴权失败返回 401，账号或柜体权限不足返回 403，状态或库存冲突返回 409。柜控网关以自己的凭证调用 [`/bridge`](README.md)。

| 请求 | 输入 | 返回或效果 |
| --- | --- | --- |
| `POST /api/login` | 正式对接使用微信临时 `code`，演示使用账号和相应值班码 | 会话令牌。角色和授权柜由服务端配置确定 |
| `GET /api/state?box=<柜号>` | 柜号 | 小程序用户视图。包含物品、可用状态、本人订单、队位、信誉和各柜空格 |
| `GET /api/ops/state?box=<柜号>` | 授权柜号 | 用户视图加 `ops`。运营字段包括 `paused`、`move`、`items`、`orders`、`cases`、`logs` 和 `lastCheck` |
| `POST /api/action` | `box`、`action` 及业务参数 | 执行用户购买、租借、归还、个人卖家上架申请等操作 |
| `POST /api/ops/action` | `box`、`action` 及下表字段 | 执行一项运营操作，按业务返回记录编号或空对象。提交后重新读取工作台状态 |

| 运营操作 | 参数 |
| --- | --- |
| `stock` | `cell`、`title`、`price`（分）、`rent`、选填描述和类别。出租资产还需 `asset` |
| `edit`、`approve`、`reject` | `item`、`revision`。编辑另附待更新字段 |
| `withdraw`、`resume` | `item` |
| `inspect` | `order`、`result`（pass、wrong、damaged）、`reason` |
| `resolve` | `caseId`、`result` 和 `reason`。结果取值随未交付、归还故障或信誉申诉等类型核验 |
| `settle` | `order`、`reason`。仅登记核对后的结算证据 |
| `maintenance`、`pause` | `cell` 和 `block`，或 `pause`。必须填写 `reason` |
| `reconcile`、`staffConfirm` | `move` 和 `reason`。人工核对还需提交相符的 `result` |

**共享库存。** 两种角色读取同一个 SQLite 数据库。审核通过或补货完成后，用户首页与柜体图会显示可用物品。预留、停用、售出或下架时从可选列表移除。预览中前台约每 2.5 秒刷新一次，也可以下拉刷新。开门仍沿用原柜控反馈和交接确认流程。浏览详情不会触发开门。
