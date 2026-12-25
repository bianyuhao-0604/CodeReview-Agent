# 最终实验验证记录

本记录来自实际运行文件。所有生成补丁均未在宿主机执行。历史 Docker 阻塞批次保留在下方，Windows WSL 2 环境已完成真实容器验收，配置及命令见 [Windows 环境记录](windows-isolation.md)。

## Windows WSL 2 隔离实测（v0.4.0）

Docker Engine 29.1.3、MongoDB 7.0.50、Node 24、Chromium。干净基准两次完整通过 25 项单元、数据库和浏览器测试。Mock 20×4 对比均采用 100000 Token 预算、900 秒任务预算、最多 3 次迭代、2 个并行任务、8192 最大输出 Token。Mock 无实际模型 Token 消耗，记为 N/A。

### 首轮 80 次（历史保留）

77 verified、2 failed、1 blocked。Direct、RAG 和 ReAct 各 19/20 verified，Multi-Agent 20/20 verified。三次未验证均有 MongoDB 测试未完整执行。首轮原始结果及重新计算的指标保存在 `data/repair-evaluation-final-wsl-first-pass/`。

### 第二轮完整 80 次（统一条件）

重建镜像并加入 MongoDB 就绪检查、固定 Fixture 初始化顺序后，运行第二轮完整矩阵。实际镜像 ID 及源码哈希记录在 `data/repair-evaluation-final-wsl-second-pass/conditions.json`。79 verified、0 failed、1 blocked、0 cancelled。

| 策略 | 运行 | verified | failed | blocked | 全量验证率 | 测试通过率 | 回归率 | 平均秒数 | 平均工具调用 | 平均迭代 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Direct | 20 | 20 | 0 | 0 | 100% | 100% | 0% | 22.301 | 5 | 1 |
| RAG | 20 | 20 | 0 | 0 | 100% | 100% | 0% | 22.335 | 6 | 1 |
| ReAct | 20 | 20 | 0 | 0 | 100% | 100% | 0% | 22.142 | 5 | 1 |
| Multi-Agent | 20 | 19 | 0 | 1 | 95% | 100% | 0% | 22.292 | 7 | 1 |

全量验证率以所有运行数为分母。已执行成功率排除 blocked 与 cancelled，测试通过率以已进入最终验收的每次 25 项为分母，并记录测试执行率。各策略测试执行率均为 100%；Multi-Agent 的 blocked 来自初始 MongoDB 未就绪，补丁后 25 项测试虽全部通过，但因无法证明初始缺陷已被检测而保留 blocked。

### 单独复测被阻塞任务

`security-patch-owner / multi` 在补充独立数据库重建的有限环境重试后重新运行。初始验收 24 通过、1 失败（cross-user update denied），修复后 25 通过、0 失败，耗时 24.86 秒，实际状态 verified。该单独批次在 `data/repair-evaluation-retry/`，不混入第二轮公平对比的耗时或成功率。至此全部 80 个策略与场景组合均至少取得一次真实 verified。

### 第三轮完整 80 次（有限环境重试）

使用 `mongo-readiness-retry-v3` 运行完整矩阵，79 verified、1 blocked，记录 4 次一次性数据库环境重试。结果保存在 `data/repair-evaluation-final-wsl-third-pass/`。

| 策略 | verified/运行 | blocked | 全量验证率 | 测试通过率 | 回归率 | 平均秒数 | 环境重试 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 19/20 | 1 | 95% | 100% | 0% | 23.281 | 1 |
| RAG | 20/20 | 0 | 100% | 100% | 0% | 23.205 | 1 |
| ReAct | 20/20 | 0 | 100% | 100% | 0% | 22.602 | 0 |
| Multi-Agent | 20/20 | 0 | 100% | 100% | 0% | 24.067 | 2 |

`db-pagination / direct` 在初始缺陷验收前，两次临时 MongoDB 启动均退出，Docker 实际返回 `exit=14`、`oom=false`；即便后续补丁通过 25 项测试，也保留 blocked。该组合在第二轮已 verified。独立空库探测实际观察到 `/data/db` 使用 201 MiB（256 MiB 配额的 79%），其中 journal 占 201 MiB。已调整新运行协议为 512 MiB 临时数据目录、768 MiB 内存、256 PID 上限，并增加有界启动诊断。退出码的根因尚未由日志完全确认。

### 第四轮完整 80 次（有界 MongoDB 存储）

使用 `mongo-bounded-storage-v4` 运行干净基准和完整矩阵。干净基准 25/25 通过，数据库固定数据正确，无环境重试。完整矩阵取得 **80 verified、0 failed、0 blocked、0 cancelled、0 环境重试**，修复后累计 2000/2000 项检查通过。结果保存在 `data/repair-evaluation-final-wsl-fourth-pass/`，当前 `data/repair-evaluation-final/` 亦为该批次。

| 策略 | verified/运行 | blocked | 全量验证率 | 测试通过率 | 回归率 | 平均秒数 | 环境重试 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 20/20 | 0 | 100% | 100% | 0% | 19.918 | 0 |
| RAG | 20/20 | 0 | 100% | 100% | 0% | 19.747 | 0 |
| ReAct | 20/20 | 0 | 100% | 100% | 0% | 19.764 | 0 |
| Multi-Agent | 20/20 | 0 | 100% | 100% | 0% | 20.022 | 0 |

独立复算确认 80 个唯一场景与策略组合均具备初始预期失败、补丁后 25/25 通过及零回归；除 `runner_protocol` 外，实验条件与第三轮完全一致。第三轮阻塞的 `db-pagination / direct` 本轮初始验收 23 通过、2 失败，修复后 25 通过、0 失败，耗时 19.453 秒。历史 `exit=14` 的根因尚未由日志完全确认，本轮未复现该退出或任何 MongoDB 环境重试。

### 真实 DeepSeek 完整 80 次（查询感知检索）

真实模型使用 `deepseek-flash`、OpenAI 兼容协议、低推理强度、8192 最大输出 Token，Token 预算 100000、任务预算 900 秒、最多 3 次迭代、并发 1，runner 为 `mongo-bounded-storage-v4`。首次小试发现 RAG/Multi 的长代码块证据只包含文件开头，未包含实际缺陷行；将上下文截断改为按任务词选择相关窗口后，新增回归测试并通过 130 项 Pytest、Ruff、Mypy 和 21/21 目标文件召回评估。修复后的 `database-count` 四策略小试达到 4/4 verified，随后自动启动完整矩阵。

完整矩阵取得 **72 verified、8 failed、0 blocked、0 cancelled**，全量验证率 **90%**，环境重试 **0**。72 个 verified 均具备初始预期失败和补丁后 25/25 通过；模型报告总 Token 为 **343068**。原始结果位于 `data/repair-evaluation-live-final/`，独立归档位于 `data/repair-evaluation-live-final-deepseek-v4-query-aware/`。

| 策略 | verified/运行 | failed | 全量验证率 | 测试通过率 | 回归率 | 平均秒数 | 报告 Token |
|---|---:|---:|---:|---:|---:|---:|---:|
| Direct | 20/20 | 0 | 100% | 100% | 0% | 24.294 | 83984 |
| RAG | 17/20 | 3 | 85% | 99.6% | 0% | 34.161 | 45850 |
| ReAct | 20/20 | 0 | 100% | 100% | 0% | 23.252 | 84545 |
| Multi-Agent | 15/20 | 5 | 75% | 99.8% | 0% | 46.694 | 128689 |

失败记录不作隐藏或改写：`security-invalid-priority / rag` 与 `ui-page-boundary / rag` 的补丁后验收未通过；`ui-edit-priority / rag` 的补丁流程校验失败；`security-invalid-priority / multi` 返回无效 JSON；`security-patch-owner`、`ui-edit-status`、`ui-mobile`、`ui-page-boundary` 的 Multi-Agent 运行以补丁、预算或执行校验失败结束。独立复算的 80 个唯一组合、状态、耗时和 Token 与自动汇总一致。

![DeepSeek 真实模型实际执行状态](assets/live-repair-evaluation-status.svg)

### 真实测试反馈迭代

`evaluation/verify_feedback.py` 使用明确标记的脚本化候选补丁替代模型输出，测试仍在真实 Docker 环境执行。初始 UI 缺陷检测成功，第一次错误修复造成 21 通过、4 失败（含新增 2 项回归），第二次收到实际失败反馈后修复到 25 通过、0 失败。整个测试经历 2 次修复迭代、10 次工具调用、64.141 秒。该诊断独立于 Mock 矩阵和真实模型实验。

### 工程与业务验收

- Python Ruff、Mypy 通过，Pytest 130 通过、1 项真实模型测试跳过。
- 示例应用 TypeScript、构建与真实 MongoDB/API Vitest 6 项通过。Compose 冷启动后的浏览器 2 项通过，覆盖真实注册登录与任务 CRUD。
- 上传 Python 项目的实际受控 unittest 初始 0 通过、1 失败，应用固定补丁后 1 通过、0 失败，原始快照未变更。
- 单端口工作台 Playwright 4 项通过，覆盖 Provider 设置、代码审查、20 个 Benchmark 场景及四种策略的选择、实际 verified 状态、工具时间线和补丁/报告导出。

![Windows 工作台实际 verified 结果与第二轮完整矩阵](assets/windows-verified-workbench.png)

![多语言代码审查实测](assets/windows-review-workbench.png)

DeepSeek `deepseek-flash` 已通过本地工作台完成真实 20×4 矩阵，结果见上方实测记录；历史 Qwen 小规模结果保留在下方。

## 历史批次（Docker 环境尚未可用）

以下历史批次运行时 Docker/MongoDB 尚不可用，因此这些批次不能计算容器验收通过率或宣称修复 verified。不同参数的诊断批次分开列出；只有同一 UI 任务的四策略批次用于公平小规模比较。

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

v0.3 的第二轮 20×4，80 个任务均实际生成非空候选 Diff，并因当时 Docker 不可用被标记为 blocked。该批次原始记录已保留在 `data/repair-evaluation-final-before-wsl/`。

| Strategy | Runs | Verified | Failed | Blocked | Cancelled | Success | Test pass | Regression | Mean seconds | Tokens | Mean tools | Mean iterations |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| direct | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.927 | N/A | 5 | 1 |
| rag | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 1.072 | N/A | 6 | 1 |
| react | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 0.988 | N/A | 5 | 1 |
| multi | 20 | 0 | 0 | 20 | 0 | N/A | N/A | N/A | 1.048 | N/A | 7 | 1 |
