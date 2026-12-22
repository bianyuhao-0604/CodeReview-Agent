# 四类修复案例

以下四个固定任务使用确定性 Mock 模型，通过 WSL Docker Engine 和一次性 MongoDB 实际执行缺陷检测、补丁应用、验收与回归测试。四个任务全部 verified，最终均通过 25 项测试。

| 类别 | 场景 | 初始缺陷 | 确定性 Mock 候选 |
|---|---|---|---|
| UI | ui-mobile | 小屏仍使用双列 | 小屏 1 列，桌面 2 列 |
| Database | db-pagination | offset 为 page×size | 改为 (page−1)×size |
| Security | security-owner | 按任务 ID 查询时缺少 owner | 同时限制 owner 与 _id |
| Logic | logic-due | 完成任务被纳入逾期计算 | 排除 done 状态 |

| 场景 | 初始失败测试 | 初始通过/失败 | 修复后通过/失败 | 实际状态 |
|---|---|---|---|---|
| ui-mobile | mobile layout; mobile columns | 23/2 | 25/0 | verified |
| db-pagination | Mongo pagination and sort; pagination offset | 23/2 | 25/0 | verified |
| security-owner | cross-user update denied; cross-user deletion denied; ownership | 22/3 | 25/0 | verified |
| logic-due | completed tasks; overdue task | 23/2 | 25/0 | verified |

该小规模多智能体批次的平均耗时为 20.336 秒，平均工具调用 7 次，修复迭代 1 次，回归率 0%。Mock 用于验证工作流，Token 指标为 N/A。

## 真实 Qwen 修复案例：ui-mobile

本地 Qwen 1.5B、CPU、RAG、2 个检索片段、1,200 字符、256 最大输出 Token、24,000 预算、120 秒超时。实际一次调用完成，耗时 31.718 秒，服务报告 535 Token。

模型实际返回的候选 Diff：

```diff
--- a/client/src/layout.ts
+++ b/client/src/layout.ts
@@ -1,2 +1,3 @@
-export function columns(width:number){return width < 700 ? 2 : 2;}
+export function columns(width:number) {
+  return width < 700 ? 2 : 3;}
```

路径与唯一原文校验成功，模型找对了文件，但目标要求小屏单列、桌面双列，候选逻辑不符合。该历史批次运行时 Docker 不可用，未执行候选测试，实际状态 blocked。此案例表明生成合法补丁和业务正确性是不同阶段，必须由验收测试把关。

在此前小规模四策略试验中，RAG 甚至没有召回 layout.ts。重新排序、限制每文件数量并分配上下文预算后，20 个场景的 21 个目标文件全部召回。该召回指标不等同于修复成功率。
