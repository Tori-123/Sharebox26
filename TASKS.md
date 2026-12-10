# Sharebox26 任务与工作区索引

> 日期：2026-12-07 · 对应 PRD v1.3 · 25 项任务（原 19 项＋新增前置调研 6 项）

交易必须通过 Sharebox 柜体存取交付；小程序负责柜控、交易和付款；网站只查看柜内在售商品；两端共用一个数据库，数据及时更新。

已按用户要求移除买家需求调研、竞品与替代方式调研及其前置依赖；它们不属于当前任务范围。编号保留原标识，因此不使用 R02、R04。

H01已交付 [横向分层布局H01-v0.5](hardware/deliverables/H01-layout/README.md)：上A其他物品12格4×3，中T用户商品6格上四下二，下层左B便携伞4格/右C纸本4格各2×2。26门、每格模数/净空间/受理上限、主体1000×450×2000mm保持；仅改位置，暂无选定实物。逐格清单、样品/场地评审、图模与H02接口已同步；实测与制造冻结待完成。

H02进行中：[材料与户外结构候选方案](hardware/deliverables/H02-materials-structure/README.md)。已确认室外可能直接淋雨、可委托钣金加工、结构总上限5000元（含税、运输、现场安装和基础固定）；用户已确认M1镀锌柜体加户外涂层；2026-12-10商品门改按26片户外PC透明整板细化，中间必须透明、四周磨砂可选，顶部改选贴近柜体的排水顶面，向侧后方导水；板厚、窗孔和最终构造仍待厂家校核后请用户确认，暂未报价、采购选型或制造。

## 四个仓库内工作区

| 工作区 | 入口 | 任务数 | 分项任务与验收 |
| --- | --- | --- | --- |
| 业务与前置调研 | [business/](business/README.md) | 7 | [business/TASKS.md](business/TASKS.md) |
| Hardware | [hardware/](hardware/README.md) | 7 | [hardware/TASKS.md](hardware/TASKS.md) |
| Software | [software/](software/README.md) | 9 | [software/TASKS.md](software/TASKS.md) |
| 联调与评审 | [integration/](integration/README.md) | 2 | [integration/TASKS.md](integration/TASKS.md) |

PRD.md 是统一需求依据，本文件保存跨工作区索引和依赖，各工作区 TASKS.md 保存具体任务要求。GitHub Issue 是认领、进度和完成证据的记录入口；不在四个文件夹复制四份 PRD。工作区是同一仓库内的文件夹，不是独立分支、聊天或 worktree。

## 全部任务与前置依赖

| 编号 / GitHub Issue | 工作区 | 任务详情 | 前置依赖 |
| --- | --- | --- | --- |
| [R01 / #20](https://github.com/Tori-123/Sharebox26/issues/20) | 业务与前置调研 | [制定前置调研计划与证据记录规范](business/TASKS.md#r01) | 无 |
| [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21) | 业务与前置调研 | [开展校内卖家与物品供给调研](business/TASKS.md#r03) | [R01 / #20](https://github.com/Tori-123/Sharebox26/issues/20) |
| [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22) | 业务与前置调研 | [调查校园投放位置、管理条件与基础设施](business/TASKS.md#r05) | [R01 / #20](https://github.com/Tori-123/Sharebox26/issues/20) |
| [R06 / #23](https://github.com/Tori-123/Sharebox26/issues/23) | 业务与前置调研 | [形成候选物品、包装尺寸与周转画像](business/TASKS.md#r06) | [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21) |
| [R07 / #24](https://github.com/Tori-123/Sharebox26/issues/24) | 业务与前置调研 | [评估初步预算、运营成本与可行性](business/TASKS.md#r07) | [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22), [R06 / #23](https://github.com/Tori-123/Sharebox26/issues/23) |
| [R08 / #25](https://github.com/Tori-123/Sharebox26/issues/25) | 业务与前置调研 | [汇总调研证据并提出首期范围与验证建议](business/TASKS.md#r08) | [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22), [R06 / #23](https://github.com/Tori-123/Sharebox26/issues/23), [R07 / #24](https://github.com/Tori-123/Sharebox26/issues/24) |
| [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1) | 业务与前置调研 | [确认校园交易边界、角色与完整履约流程](business/TASKS.md#d01) | [R08 / #25](https://github.com/Tori-123/Sharebox26/issues/25) |
| [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2) | Hardware | [确定目标物品、柜体大小、格口数量及分配](hardware/TASKS.md#h01) | [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22), [R06 / #23](https://github.com/Tori-123/Sharebox26/issues/23) |
| [H02 / #3](https://github.com/Tori-123/Sharebox26/issues/3) | Hardware | [确定材质、结构、门体及安装方案](hardware/TASKS.md#h02) | [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2) |
| [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4) | Hardware | [确定锁控、状态感知与格口寻址方案](hardware/TASKS.md#h03) | [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2) |
| [H04 / #8](https://github.com/Tori-123/Sharebox26/issues/8) | Hardware | [完成 PCB 架构、驱动通道与接口定义](hardware/TASKS.md#h04) | [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4), [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6), [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5), [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7) |
| [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6) | Hardware | [核算供电、同时动作限制、保护及散热](hardware/TASKS.md#h05) | [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4), [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5) |
| [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5) | Hardware | [确定灯光、状态提示与开门交互](hardware/TASKS.md#h06) | [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2) |
| [H07 / #9](https://github.com/Tori-123/Sharebox26/issues/9) | Hardware | [汇总新设计、BOM、成本及装配维护方案](hardware/TASKS.md#h07) | [H02 / #3](https://github.com/Tori-123/Sharebox26/issues/3), [H04 / #8](https://github.com/Tori-123/Sharebox26/issues/8), [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6), [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5), [R07 / #24](https://github.com/Tori-123/Sharebox26/issues/24) |
| [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7) | Software | [设计共用数据库、服务接口与两端数据访问架构](software/TASKS.md#s01) | [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4) |
| [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10) | Software | [确定校园身份、买卖角色和存取权限](software/TASKS.md#s02) | [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7) |
| [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11) | Software | [设计校内卖家上架、修改、下架和商品管理](software/TASKS.md#s03) | [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21) |
| [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12) | Software | [设计格口预留、卖家存入、买家取出与库存状态](software/TASKS.md#s04) | [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2), [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4) |
| [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13) | Software | [确定小程序交易与付款、卖家结算及争议处理](software/TASKS.md#s05) | [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12) |
| [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14) | Software | [确定两端及时更新与并发一致性方案](software/TASKS.md#s06) | [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13) |
| [S07 / #15](https://github.com/Tori-123/Sharebox26/issues/15) | Software | [完成小程序信息架构、柜控及买卖流程原型](software/TASKS.md#s07) | [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14), [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21) |
| [S08 / #16](https://github.com/Tori-123/Sharebox26/issues/16) | Software | [完成只读商品网站原型、在售展示与小程序引导设计](software/TASKS.md#s08) | [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14) |
| [S09 / #17](https://github.com/Tori-123/Sharebox26/issues/17) | Software | [确定运营管理、故障处理和隐私边界](software/TASKS.md#s09) | [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22) |
| [V01 / #18](https://github.com/Tori-123/Sharebox26/issues/18) | 联调与评审 | [制定并验证单格原型的软硬件关键接口](integration/TASKS.md#v01) | [H04 / #8](https://github.com/Tori-123/Sharebox26/issues/8), [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6), [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14) |
| [V02 / #19](https://github.com/Tori-123/Sharebox26/issues/19) | 联调与评审 | [组织制造前评审并形成制造放行或阻塞结论](integration/TASKS.md#v02) | [R01 / #20](https://github.com/Tori-123/Sharebox26/issues/20), [R03 / #21](https://github.com/Tori-123/Sharebox26/issues/21), [R05 / #22](https://github.com/Tori-123/Sharebox26/issues/22), [R06 / #23](https://github.com/Tori-123/Sharebox26/issues/23), [R07 / #24](https://github.com/Tori-123/Sharebox26/issues/24), [R08 / #25](https://github.com/Tori-123/Sharebox26/issues/25), [D01 / #1](https://github.com/Tori-123/Sharebox26/issues/1), [H01 / #2](https://github.com/Tori-123/Sharebox26/issues/2), [H02 / #3](https://github.com/Tori-123/Sharebox26/issues/3), [H03 / #4](https://github.com/Tori-123/Sharebox26/issues/4), [H04 / #8](https://github.com/Tori-123/Sharebox26/issues/8), [H05 / #6](https://github.com/Tori-123/Sharebox26/issues/6), [H06 / #5](https://github.com/Tori-123/Sharebox26/issues/5), [H07 / #9](https://github.com/Tori-123/Sharebox26/issues/9), [S01 / #7](https://github.com/Tori-123/Sharebox26/issues/7), [S02 / #10](https://github.com/Tori-123/Sharebox26/issues/10), [S03 / #11](https://github.com/Tori-123/Sharebox26/issues/11), [S04 / #12](https://github.com/Tori-123/Sharebox26/issues/12), [S05 / #13](https://github.com/Tori-123/Sharebox26/issues/13), [S06 / #14](https://github.com/Tori-123/Sharebox26/issues/14), [S07 / #15](https://github.com/Tori-123/Sharebox26/issues/15), [S08 / #16](https://github.com/Tori-123/Sharebox26/issues/16), [S09 / #17](https://github.com/Tori-123/Sharebox26/issues/17), [V01 / #18](https://github.com/Tori-123/Sharebox26/issues/18) |

## 推荐推进顺序

1. R01 制定调研计划；随后 R03 卖家供给与 R05 场地调查可以分别认领推进。
2. R06 根据实际供给整理物品尺寸与周转；R07 评估初步预算和运营负担；R08 汇总结论，再完成 D01 业务规则。
3. H01 使用场地、物品与业务证据确定容量和布局；其他硬件与软件方案按表中依赖推进。
4. H07 用实际 BOM 复核 R07 的初步预算，V01 验证关键接口，V02 汇总全部证据开展制造前评审。
5. 评审通过的范围和条件明确后，再安排后续制造、编码与部署；本轮仅建立工作区和任务，不假定已经批准实施。

可以提前探索草案，但不能越过未完成的前置决策直接冻结制造参数。R07 不依赖最终 H07，避免形成成本评估与制造方案的循环依赖。

## 认领、归档与完成规则

- 负责人、协作人、评审人与截止日期由团队填写；H01 初版设计已交付，正式验收与其他任务的实际进度以 Issue 为准。
- 任务产物存入相应工作区的 deliverables/，按任务编号命名；各目录说明提供记录格式。采购数据统一放入 [hardware/procurement/](hardware/procurement/README.md)，由相关方案和 BOM 引用。
- 提交事实或结论时标注证据、日期和局限；建议、假设及已确认决定分别标记，不编造调查或测试结果。
- 完成任务前，在 Issue 关联交付物及评审证据，核对分项验收条件；关闭 Issue 不等于自动批准制造。
- 任务需求变更时同步该工作区 TASKS.md、根索引及 Issue；产品边界变更同时更新 PRD.md。
- 所有四个工作区遵守柜体交付、小程序交易付款、网站只读及共用一个数据库的已确认边界。

H02用途配色已确认：A其他物品12门蓝、T用户商品6门紫、B折叠伞4门绿、C纸本4门黄，门板四周同用途同色，中间透明；实际色样/色号与加工工艺仍待确认。
