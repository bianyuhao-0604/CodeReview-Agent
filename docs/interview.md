# 简历与面试材料

## 中文简历

**CodeReview Agent｜多模型代码审查与自动修复智能体平台**

- 基于 FastAPI、React、Tree-sitter 和 SQLite 实现多语言代码审查、BM25/向量混合 RAG、模型协议统一适配与 SSE 执行工作台。
- 设计 Planner、Retrieval、Diagnosis、Repair、Test、Verifier、Reporter 工作流，支持结构化工具调用、跨文件精确补丁、迭代预算、取消及测试反馈，保留原项目并在隔离副本中修复。
- 构建 Node.js + MongoDB 基准应用及 20 个四类缺陷任务，完成三轮各 80 次真实 Docker 验收的 Mock 对比；后两轮各 79/80 verified，阻塞任务与跨批次验收结果均完整保留，80 个策略与场景组合均取得实际验收通过。
- 通过任务词重排和上下文分配，将固定场景目标文件召回由 19/21 提升到 21/21；在 WSL 2 完成 Docker/MongoDB 隔离环境、25 项干净基准验收、真实全栈 Playwright 测试与失败反馈迭代验证。

## English résumé

**CodeReview Agent | Multi-model code review and repair workbench**

- Implemented a FastAPI/React workbench with Tree-sitter parsing, hybrid SQLite retrieval, provider adapters and SSE progress.
- Designed bounded multi-agent/ReAct repair with structured tool calls, exact-context multi-file edits, cancellation, isolated test profiles and auditable reports.
- Built a 20-task Node.js/MongoDB benchmark across UI, database, security and logic defects, ran three 80-trial Mock comparisons with real Docker acceptance tests; each of the last two verified 79/80, and all 80 strategy/task combinations verified across the measured runs and separate retest.
- Improved target-file recall from 19/21 to 21/21 on the fixed benchmark. Verified the clean 25-test suite, disposable MongoDB, real full-stack browser workflow and two-step repair feedback. Recorded historical local Qwen pilot failures separately.

## 3–5 分钟演示

1. **0:00–0:40** 说明需求与架构。展示项目首页、模型设置及本地单端口。
2. **0:40–1:30** 导入多语言 Demo，展示审查证据、精确行号和 RAG 检索。
3. **1:30–2:40** 切换自动修复，选择 UI 或数据库场景，运行 Mock，展示 Planner/Repair/Test 时间线、初始失败和 Diff。展示真实初始失败、补丁后 25/25 通过和 verified。
4. **2:40–3:30** 展示第二轮 80 次 Mock 实验图表、独立阻塞复测和目标文件召回变化，并区分 Qwen/DeepSeek 真实模型实验。
5. **3:30–5:00** 展示上传项目测试保护、取消、报告下载、测试和 GitHub CI，说明完整验证条件。

## 10–15 分钟技术深入讲解

- **0–2 min：数据与模型适配。** ZIP 限制、Tree-sitter 切块、统一 Provider 与能力声明；API Key 会话内存与脱敏。
- **2–5 min：检索。** 原始混合 RRF 漏召回 layout.ts；利用任务词逆文档频率和文件多样性重排，按候选均分上下文，比较 21 个已知目标路径。
- **5–8 min：智能体与 ReAct。** 计划、诊断、修复、验证职责；真实 Provider 使用结构化动作，测试失败反馈重新生成补丁，迭代、Token、时间和并发上限。
- **8–11 min：隔离与安全。** 临时 Git 快照，原文唯一匹配、测试文件保护；Docker 固定命令、无宿主密钥挂载、内部测试网络和一次性 Mongo。上传 Python 使用无网络的 unittest profile。
- **11–13 min：评估。** 四策略统一初始状态与预算，明确初始预期失败和回归测试；Mock 是机制验证，真实 Qwen 小规模失败与 blocked 均保留。
- **13–15 min：工程质量与后续。** 测试与 CI、模型调用超时后的本地取消改进、WSL Docker 环境初始化故障诊断、有限环境重试和真实模型验证条件。

## 常见技术问答

**为什么不直接给模型整个仓库？** 预算、相关性和数据暴露。检索以代码片段和路径证据传递必要上下文，当前向量是确定性 token hashing，未来可以替换为语义 embedding。

**为什么多智能体？** 拆分可验证职责与状态，不依赖角色轮流输出。模型在真实流程中完成计划、诊断和结构化编辑；程序确定性执行路径校验、测试和状态判断。局部 CPU 模型不适合并行请求，因此可序列化诊断。

**如何处理不可靠的模型输出？** 结构化 schema，唯一旧文本匹配，行路径限制，测试保护；异常有界退出。实际 Qwen 候选虽然合法却不满足业务目标，证明测试不可省略。

**如何避免模型看到答案？** 隐藏验收、缺陷参考修复位于独立 fixture 目录；工作副本只包含源代码，模型收到检索片段和受限测试反馈。

**如何保证公平实验？** 同一源快照哈希、模型、时间和 Token 预算，验收标准一致。Blocked 不进入成功率分母；真实模型不同条件的批次分开展示。

**Docker 不可用怎么办？** 记录 blocked；只允许运行仓库方明确可信的基准及固定缺陷测试，不在宿主机执行模型补丁。CI 中构建镜像、启动一次性 Mongo 并要求验收真正通过。

**怎样对比真实模型与 Mock？** Mock 是确定性机制测试，容器内验收、回归和计时真实发生。真实 Qwen 小试曾生成错误候选补丁；远程模型通过会话配置小规模验证后才扩大实验。

**如果服务器重启或者用户删除项目？** 任务状态落盘，未完成任务标记失败；删除上传项目先取消相关修复，再清除相关报告。

**如何继续提高指标？** Docker 基准已通过 25 项验收，可靠真实模型配置完成后先验证一个场景的四策略，再逐步扩展到全量 20×4。评估采用独立的业务验收、回归率和真实 Token/耗时。

