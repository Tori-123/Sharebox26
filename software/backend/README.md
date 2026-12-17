# Sharebox 后端

Node.js 22.13 及以上版本，使用内置 HTTP、SQLite 与测试模块。开发用单实例，默认只监听本机。运行命令请在本目录执行。

| 命令 | 用途 |
| --- | --- |
| `npm start` | 运行本地演示，默认地址为 http://127.0.0.1:3260 |
| `npm test` | 隔离测试库，模拟时间、支付回调和设备反馈 |
| `node src/sync-layout.js` | 在完整仓库中核对 H01 与 H03，独立交付包运行时无需此步骤 |
| `node src/sync-layout.js --write` | 确认硬件变更后更新布局快照。不会更改设备接线或自动迁移库存 |

## 本地模式

默认 `SB_MODE=demo`。首次在 `data/demo.sqlite` 创建两个演示柜。SB26-001 有示例商品，SB26-002 是空柜。微信身份、付款、退款和柜门反馈均为模拟。演示值班码默认为 `260026`，可用 `SB_DEMO_PIN` 覆盖。演示账号仅用于本机练习，任何人都能切换演示身份，不要对外开放。

停服务后再复制数据库做备份，保留同名 WAL 和 SHM 文件。要使用新的演示数据，可指定另一个空路径，例如 `SB_DATA=data/trial2.sqlite npm start`。不同模式不能共用数据库。禁止把演示库存当作实物库存导入。

[参数](src/config.js)均为可替换的试运行值。信誉初始 100，低于 60 限制新购和新租，每次逾期扣 15 分，同单只扣一次，误扣复核可恢复。按整小时计时，1～24 小时，提前 30 分钟在小程序内提醒。默认全天开放，时区 Asia/Shanghai。队首选购 180 秒、待付款 180 秒、报价 120 秒。金额按分存储。可用以下方式覆盖测试值。

```sh
SB_RULES='{"initial":100,"limit":90,"penalty":15,"turnSeconds":60,"maxHours":8,"version":"trial-2"}' npm start
```

## 数据与接口

- [数据层](src/store.js)在 SQLite 写事务内处理库存、队位、租单、信誉、操作记录和请求去重。每条业务记录一行。该版本每次事务读取业务表，适合单校小规模联调。上量前须改成按柜、用户和状态索引查询，补齐历史归档、分页、日志和图片清理、备份恢复和并发压力测试。
- [柜控与计时](src/core.js)处理排队、过期、逾期、单次授权、门状态反馈。后台约每 3 秒执行检查。归还时门已关、交回待确认的记录暂缓争议扣分。运营人员核实后依据交回时间处理。
- [业务操作](src/actions.js)区分买家、卖家和授权值班员。平台买断和 T 区商品交付后均无退货功能。未交付工单核查后，值班员可恢复取货或登记退款。完成结算仅登记经办凭据，不会向卖家划款。
- `GET /api/config` 返回运行模式和默认柜号。柜内商品从小程序的用户状态接口读取。运营接口及权限见[运营端与数据接口](OPERATIONS.md)。图片通过 `GET /media/<图片编号>` 加载。请只使用适合公开展示的商品图片，不上传身份资料。
- `POST /api/login` 本机传入 `account` 和可选 `pin`，对接模式传入微信临时 `code`。成功后用 `Authorization: Bearer <token>` 访问其余个人接口。登录有效期 24 小时。`POST /api/logout` 注销当前会话。
- `GET /api/state?box=SB26-001` 获取当前用户可见数据。`POST /api/action` 以 JSON 提交 `action`、`box` 和相应业务字段。写请求提供唯一 `Idempotency-Key`。同一请求重发沿用原键，变更参数使用新键。可运行用例在 [business.test.js](test/business.test.js)。

## 对接模式与外部依赖

`SB_MODE=bridge` 关闭演示账号、浏览器小程序预览、模拟支付和模拟门控。独立数据库默认为 `data/bridge.sqlite`，没有预置库存。将后端放在支持 HTTPS 的受控服务之后，按调用方限制访问网关。以下均为服务端环境变量，密钥不得放进小程序、静态网站或仓库。

| 配置 | 含义 |
| --- | --- |
| WX_APPID、WX_SECRET | 已获授权的微信小程序身份参数 |
| SB_PEOPLE | JSON 数组。每人有唯一 id、name、openid。授权运营人员附 staff 为 true，boxes 为允许操作的柜号数组。示例结构见 [对接测试](test/bridge.test.js) |
| SB_BOXES | JSON 数组。每柜有 id、name、独立的 key 和装机核验后的 mapping 版本号。设备凭证至少 32 字符 |
| SB_GATEWAY_KEY | 支付适配服务独立凭证，至少 32 字符，不能复用柜体凭证 |
| SB_RULES、PORT、SB_DATA | 已评审的规则、监听端口和数据库位置 |

这是本项目约定的内部适配接口。所有 `POST /bridge` 请求使用 JSON 和独立的 Bearer 凭证。外部适配服务和柜端固件须分别实现以下协议，不能把来自浏览器的付款结果或用户点击当作设备回执。

1. **支付适配服务**用 `action=jobs` 获取待办。按任务 id 去重。charge 包含 order、amount、openid、title。预下单后用 `action=settle` 回传 id、amount、result 为 prepared，以及 params 中的 timeStamp、nonceStr、package、signType、paySign。用户在订单页调起微信支付。
2. 适配服务负责商户签名、渠道通知验签、查单、超时关单、金额与账户核对。确认到账后提交同一 id、amount、唯一 ref 和 result 为 success。只有渠道确认未扣款且已终止后才提交 cancelled。退款任务 refund 带原 payRef，确认退款后使用独立退款流水提交 success。未知结果保持待核，不能跳过队首或重复出货。
3. **柜端**用对应凭证携带 box、mapping 和 `action=poll` 轮询。有待处理命令时收到 command，字段含 id、box、cell、mapping、expires，时间为 Unix 毫秒。超过 30 秒未通信显示离线。设备必须核对授权时效、已验收的门号映射并持久化去重，禁止默认备用门。响应丢失不自动发第二次指令。
4. 设备用 `action=feedback` 带同一 id、cell、box、mapping 和 event，依次报告 open、closed。明确未执行可报 failed，缺失反馈进入待核实状态。现场人员应核查门与实物后处理。关门不能直接证明物品已放入、已取出或归还合格。

当前没有随附商户网关、生产密钥、校园身份名单、实物控制器固件和已验证的装机映射。真实登录、支付退款、单格及整柜联调均待验证。设备断网、误开、超时、退款和校内申诉需有值班人员处理。上线前还须完成访问控制评审、账号及操作限流、隐私留存策略、商品合规审核、故障处置和规则确认。
