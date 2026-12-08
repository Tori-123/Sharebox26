# Software任务与验收

> 日期：2026-12-07 · 对应 PRD v1.2 · 9 项任务

[工作区入口](README.md) · [统一 PRD](../PRD.md) · [全局任务与依赖](../TASKS.md)

任务状态以 GitHub Issue 为准。负责人、目标日期和评审人待认领时填写；没有交付物与验收证据不能认定完成。

## S01

**设计共用数据库、服务接口与两端数据访问架构**

GitHub：[S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7)。

前置依赖：[D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4)。

交付物：系统架构图、权威数据模型、API 草案、设备接入边界和部署选项。

归档位置：本工作区 `deliverables/S01-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 小程序与网站共用一个权威数据库，不独立维护商品或库存；客户端通过受控服务接口访问。
- [ ] 建模用户、卖家、商品、刊登记录、柜体、格口、占用、订单与开锁命令。
- [ ] “一个服务器”已确认指一个数据库，服务部署实例数量待评估；明确接口、权限、设备通信、配置隔离和备份恢复。

## S02

**确定校园身份、买卖角色和存取权限**

GitHub：[S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10)。

前置依赖：[D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7)。

交付物：身份验证方案、角色权限矩阵、存入/取出/撤回/维护授权规则。

归档位置：本工作区 `deliverables/S02-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 同一用户可为买家和卖家，分别限定自己商品、订单和格口操作权限。
- [ ] 定义授权有效期、核销、重试、回收及管理员例外操作记录；公开二维码不等于开锁权限。
- [ ] 确定网页公开资料和登录后可见资料，避免展示私人身份与设备凭证。

## S03

**设计校内卖家上架、修改、下架和商品管理**

GitHub：[S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11)。

前置依赖：[S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21)。

交付物：卖家发布流程、商品字段表、刊登状态机、问题商品处理规则。

归档位置：本工作区 `deliverables/S03-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 定义标题、图片、分类、成色、描述、价格、数量和卖家归属，区分商品信息与实际可售状态。
- [ ] 明确商品草稿、实物未存入、在售、预留、售出及撤回的边界；只将柜内在售商品提供给网站浏览，具体发布时点待评审。
- [ ] 确定审核、禁售、举报及处理入口；卖家只能操作自己的刊登记录。
- [ ] 按用户转达的校规，饮料不得上架销售；项目方商品和个人卖家商品均适用，原C区改为纸质笔记本。

## S04

**设计格口预留、卖家存入、买家取出与库存状态**

新增设计输入：[H01 初版方案](../hardware/deliverables/H01-layout/README.md) 建议 26 个独立门，包含湿伞归还周转与用户自主交易格。用户提出出售 / 租借方向，需分别建模销售库存与租借资产的租出、归还、检查、重新可借；不得以门已关闭直接认定资产归还合格。

GitHub：[S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12)。

前置依赖：[S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2), [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4)。

交付物：占用及库存状态机、存取流程、格口分配规则和异常处理表。

归档位置：本工作区 `deliverables/S04-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 覆盖预约、待存入、待售、预留、待取、已取、撤回、超时与故障，写清释放条件。
- [ ] 确定何时将物品视为已存入或已取出，不用开锁指令成功替代物品或门状态事实。
- [ ] 禁止多个订单占用同一库存或同一格口，定义满柜、物品不符和取后未关门的处理。

## S05

**确定小程序交易与付款、卖家结算及争议处理**

新增设计输入：针对本次提出的租借方向，区分商品售出、资产租出、归还和异常处理；按 D01 确认的规则设计租费、可能的押金、逾期及退款，不自行设定收费。网页仍不提供交易或付款入口。

GitHub：[S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13)。

前置依赖：[D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12)。

交付物：小程序订单与支付状态机、支付渠道和卖家结算选项对比、取消退款及纠纷规则。

归档位置：本工作区 `deliverables/S05-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 交易和付款仅在小程序进行，网站不接受订单或付款；评审具体支付渠道、接入条件与失败处理，不将线下付款或网页付款纳入方案。
- [ ] 明确可信支付结果、卖家结算、失败补偿、退款及对账责任；是否收费、如何结算及资金处理机制待团队确认，不默认托管资金。
- [ ] 说明超时未付款、未存入、未取货、物品不符与重复回调处理，不因刷新页面重复开锁。

## S06

**确定两端及时更新与并发一致性方案**

GitHub：[S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14)。

前置依赖：[S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13)。

交付物：更新事件清单、推送或轮询方案、断线恢复和并发验证计划。

归档位置：本工作区 `deliverables/S06-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 上架下架、价格数量、预留售出、取消释放、占用及设备状态写入共用数据库；网站只同步其有权浏览的在售商品，不公开私有订单与开锁凭证。
- [ ] 用版本或事件顺序避免旧状态覆盖新状态；下单与存取必须重新校验权威状态。
- [ ] 评审正常网络下跨端可售状态更新不超过 5 秒这一候选目标，并记录最终口径；断线提示过期且恢复后校准。
- [ ] 给出双用户抢同一物品、重复提交、断网重连与服务重启的验收案例。

## S07

**完成小程序信息架构、柜控及买卖流程原型**

GitHub：[S07 / #15](https://github.com/Tori-123/Sharebox26/issues/15)。

前置依赖：[S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14), [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21)。

交付物：小程序页面清单、关键交互原型、API 对照和异常页面说明。

归档位置：本工作区 `deliverables/S07-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 覆盖识别设备、商品查看、卖家发布、存入、购买、取出、撤回和必要订单记录。
- [ ] 明确扫码后是否确认开锁，区分处理中、执行回执与真实门状态。
- [ ] 覆盖无权限、离线、库存变化、超时、失败重试和返回页面，不混淆模拟与实物状态。

## S08

**完成只读商品网站原型、在售展示与小程序引导设计**

GitHub：[S08 / #16](https://github.com/Tori-123/Sharebox26/issues/16)。

前置依赖：[S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14)。

交付物：网站目录及详情页原型、展示字段和 API 清单、小程序跳转方案。

归档位置：本工作区 `deliverables/S08-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 用户只浏览 Sharebox 柜内在售商品及可售状态；显示的卖家信息和字段范围待设计评审，下架或售出后及时更新。
- [ ] 共用小程序的权威数据库，缓存不形成第二套库存；断网标注状态可能过期，恢复后重新同步。
- [ ] 网站不提供卖家发布、交易下单、付款或开锁入口；有购买意愿时引导去小程序，具体跳转方式待确认。

## S09

**确定运营管理、故障处理和隐私边界**

GitHub：[S09 / #17](https://github.com/Tori-123/Sharebox26/issues/17)。

前置依赖：[S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22)。

交付物：最小管理功能清单、补货维护与投诉流程、操作日志和资料展示规则。

归档位置：本工作区 `deliverables/S09-<产物名称>`；待实际执行时创建，不预填结果。

验收条件：

- [ ] 覆盖商品问题、格口故障、异常占用、卖家撤回、用户联系渠道及责任人角色。
- [ ] 区分管理员维护与用户正常存取，敏感操作记录操作者、对象、原因和结果。
- [ ] 列出所需个人资料和用途、访问权限及保存规则，不能将公开商品页变成私人信息目录。
