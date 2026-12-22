# 最终实验验证记录

本记录来自本机实际运行文件。所有生成补丁均未在宿主机执行。以下历史批次运行时 Docker/MongoDB 尚不可用，因此这些批次不能计算容器验收通过率或宣称修复 verified。后续 Windows 隔离环境验证见 [Windows 环境记录](windows-isolation.md)。不同参数的诊断批次分开列出；只有同一 UI 任务的四策略批次用于公平小规模比较。

## 实际批次

### Mock 20×4

模型 mock-v1，Token 预算 100000，时间预算 900 秒，最大输出 未单独记录。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.934 | N/A | 5 | 1 |
| rag | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.812 | N/A | 6 | 1 |
| react | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.844 | N/A | 5 | 1 |
| multi | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.877 | N/A | 7 | 1 |

### 真实 Proposed 四类任务

模型 qwen2.5-1.5b-local，Token 预算 100000，时间预算 200 秒，最大输出 未单独记录。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| multi | 4 | 0 | 4 | 0 | 0 | 0.0% | N/A | N/A | 138.664 | 19739 | 1.5 | 0.75 |

### 真实 RAG 较短输出四类任务

模型 qwen2.5-1.5b-local，Token 预算 100000，时间预算 100 秒，最大输出 512。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rag | 4 | 0 | 4 | 0 | 0 | 0.0% | N/A | N/A | 100.09 | N/A | 1 | 1 |

### 真实同一 UI 任务四策略

模型 qwen2.5-1.5b-local，Token 预算 24000，时间预算 120 秒，最大输出 384。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 1 | 0 | 1 | 0 | 0 | 0.0% | N/A | N/A | 60.141 | 3887 | 0 | 1 |
| rag | 1 | 0 | 1 | 0 | 0 | 0.0% | N/A | N/A | 99.875 | 1793 | 1 | 1 |
| react | 1 | 0 | 1 | 0 | 0 | 0.0% | N/A | N/A | 64.781 | 3887 | 0 | 1 |
| multi | 1 | 0 | 1 | 0 | 0 | 0.0% | N/A | N/A | 120.218 | 1544 | 2 | 1 |

### 真实重排诊断

模型 qwen2.5-1.5b-local，Token 预算 24000，时间预算 120 秒，最大输出 384。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rag | 1 | 0 | 1 | 0 | 0 | 0.0% | N/A | N/A | 120.093 | N/A | 1 | 1 |

### 真实聚焦上下文诊断

模型 qwen2.5-1.5b-local，Token 预算 24000，时间预算 120 秒，最大输出 256。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| rag | 1 | 0 | 0 | 1 | 0 | N/A | N/A | N/A | 31.718 | 535 | 6 | 1 |

## 可信基准验证

基准代码 19 项测试通过（14 项领域/API、5 项浏览器）。固定缺陷注入 14/20 出现预期失败，6/20 MongoDB 依赖阻塞。该独立检查仅执行仓库自有基准代码和固定注入，未执行模型生成补丁。

| 场景 | 类别 | 可信注入测试状态 |
|---|---|---|
| database-count | database | blocked_mongo |
| database-page-limit | database | expected_failure |
| db-pagination | database | expected_failure |
| database-sort | database | blocked_mongo |
| database-stats | database | blocked_mongo |
| logic-deadline-boundary | logic | expected_failure |
| logic-due | logic | expected_failure |
| logic-missing-due | logic | expected_failure |
| logic-partial | logic | expected_failure |
| logic-title-trim | logic | expected_failure |
| security-auth | security | blocked_mongo |
| security-delete-owner | security | blocked_mongo |
| security-invalid-priority | security | expected_failure |
| security-owner | security | expected_failure |
| security-patch-owner | security | blocked_mongo |
| ui-desktop | ui | expected_failure |
| ui-edit-priority | ui | expected_failure |
| ui-edit-status | ui | expected_failure |
| ui-mobile | ui | expected_failure |
| ui-page-boundary | ui | expected_failure |

## 检索

固定任务产生 21 个预期目标路径。原混合排名前 5 命中 19/21，重排及按文件分配片段预算后命中 21/21。预期路径仅用于离线评价。

![实际召回](assets/retrieval-recall.svg)

## 真实模型失败分析

同一 UI 任务四策略试验均失败。最初 RAG 未召回 layout.ts。重排后模型定位正确文件，较小上下文的一次真实调用生成了候选补丁，但修改逻辑为 2/3 列，与任务预期不符。由于 Docker 缺失，候选未执行，状态 blocked；详见 [真实案例](repair-cases.md)。完整真实 20×4 未开始，避免在尚无可验证验收和小规模失败时消耗大量推理资源。

## 运行数据

原始请求结果、工具事件、生成 Diff、条件 JSON 和 CSV 位于 Git 忽略的 data/repair-evaluation*；可信 fixture 检查与 RAG 评估位于 data/trusted-fixtures.json 和 data/repair-retrieval-eval.json。提交的文档仅保留聚合结果与公开示例片段。

## 最终引擎 Mock 回归

第二轮 20×4，80 个任务均实际生成非空候选 Diff，并因 Docker 不可用被标记为 blocked。保留前一批原始记录，最终结果独立保存于 data/repair-evaluation-final 。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.927 | N/A | 5 | 1 |
| rag | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 1.072 | N/A | 6 | 1 |
| react | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.988 | N/A | 5 | 1 |
| multi | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 1.048 | N/A | 7 | 1 |
