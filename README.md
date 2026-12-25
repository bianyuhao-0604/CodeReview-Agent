# CodeReview Agent · v0.4.0

面向多语言仓库的本地 AI 代码审查与修复工作台。结合 Tree-sitter、混合 RAG、模型协议适配、多智能体及 ReAct，支持从缺陷证据到受控补丁验证的完整工作流设计。

![Windows 实测自动修复工作台](docs/assets/windows-verified-workbench.png)

## 核心工程问题

- **上下文定位** — SQLite FTS5/BM25、局部向量检索、RRF 与任务词重排，避免直接提交整个仓库。
- **可审计执行** — Pydantic 结构化工具、计划、检索、诊断、补丁、测试和验证事件，SSE 展示执行记录。
- **修复安全** — 临时 Git 快照、唯一原文匹配、受保护测试文件、无任意命令执行、固定 Docker 验收。
- **公平实验** — 20 个场景，四种策略，显式 Token/时间/迭代预算，分别记录 verified、failed、blocked、cancelled。

## 快速开始

Windows 已准备好依赖的工作区：

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1
```

打开 http://127.0.0.1:8765。可切换「代码审查」与「自动修复」。默认 Demo / Mock，无需 API Key。使用现有 Ubuntu WSL 2 Docker Engine 时，可执行 `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1 -DockerWslDistro Ubuntu -Port 18765` 并打开对应端口。

新环境请先安装 Python 3.11+、uv、Node.js 和 pnpm，执行：

```sh
uv sync --locked --project apps/api
cd apps/web
pnpm install --frozen-lockfile
pnpm build
cd ../..
uv run --project apps/api uvicorn code_review_agent.local_app:app --host 127.0.0.1 --port 8765
```

单端口服务同时提供已构建的 React 页面、REST API 和 SSE。模型设置支持 GPT、Claude、Gemini、DeepSeek、Qwen、Kimi、GLM、MiniMax、豆包及其他兼容平台，详见 [模型配置](docs/model-providers.md)。

## 架构

```mermaid
flowchart LR
  UI[React workbench] --> API[FastAPI REST / SSE]
  API --> Import[Safe import / snapshot]
  Import --> DB[(SQLite)]
  DB --> RAG[Tree-sitter + BM25 + vectors + rerank]
  RAG --> Review[Parallel review agents]
  RAG --> Repair[Planner / Diagnosis / Repair]
  Repair --> Provider[Unified model protocols]
  Repair --> Patch[Validated structured edits]
  Patch --> Runner[Fixed Docker verifier]
  Runner -->|failure feedback| Repair
  Runner --> Report[Diff / report / metrics]
  Review --> Report
```

结构化语言为 Python、JavaScript、TypeScript、Java、Go；其余注册语言使用文本切块。上传项目的通用修复支持既有导入语言生成补丁，当前自动测试配置限定纯 Python 标准库 unittest，保护识别出的测试、配置及 fixture 路径。项目原始文件保持不变。

## Benchmark 与真实结果

Node.js + MongoDB 任务管理基准应用位于 [examples/node-mongodb-app](examples/node-mongodb-app)。包含 JWT、CRUD、租户隔离、分页统计和响应式页面。20 个缺陷场景覆盖 UI、数据库、安全、业务逻辑，每类 5 个。

| 实验/验证 | 实际结果 |
|---|---|
| RAG 目标文件召回 | 19/21 → 21/21，固定 20 场景 |
| 干净隔离基准 | 25/25 项单元、MongoDB/API 与 Chromium 验收通过 |
| 四类代表性 Mock 修复 | 4/4 verified，修复后各 25/25，回归率 0% |
| 完整 Mock 首轮 | 80 次，77 verified、2 failed、1 blocked |
| 完整 Mock 第二轮 | 80 次，79 verified、1 blocked；单独复测后 80 个策略与场景组合均 verified |
| 完整 Mock 第三轮 | 80 次，79 verified、1 blocked，4 次环境重试；阻塞组合在第二轮已 verified |
| 完整 Mock 第四轮（v4） | 80 次，80 verified、0 blocked、0 环境重试 |
| 真实 DeepSeek 20×4 | 80 次，72 verified、8 failed，全量验证率 90%，0 环境重试 |
| ReAct 反馈诊断 | 脚本化候选第一次 21/25，通过实际反馈修复后 25/25，2 次迭代 |
| 真实 Qwen 1.5B，统一 UI 四策略 | 4 次失败，均未验证 |
| 短上下文 Qwen 诊断 | 31.718 s、535 Token、生成候选 Diff，语义错误且 Docker 阻塞 |

![第四轮 Mock 实际执行状态](docs/assets/repair-evaluation-status.svg)

DeepSeek `deepseek-flash` 在查询感知检索修复后先取得四策略小试 4/4 verified，再完成完整 80 次矩阵。Direct 与 ReAct 各 20/20 verified，RAG 17/20，Multi-Agent 15/20；模型报告总 Token 为 343068。原始结果位于 `data/repair-evaluation-live-final/`，历史 Qwen 失败记录继续保留。[详细实测报告](docs/final-evaluation.md) · [真实案例](docs/repair-cases.md)。

![DeepSeek 真实模型实际执行状态](docs/assets/live-repair-evaluation-status.svg)

## 复现实验

安装并启动 Docker Desktop（Linux container 模式），确保 Docker daemon 可访问；Windows 也支持通过现有 WSL 2 Ubuntu 内的 Docker Engine 执行隔离测试，详情见 [Windows 隔离环境](docs/windows-isolation.md)。然后：

```sh
docker pull mongo:7
docker pull python:3.12-slim
docker build -f evaluation/Dockerfile -t code-review-benchmark:local .
uv run --project apps/api python evaluation/evaluate_retrieval.py
uv run --project apps/api python evaluation/run_eval.py --repair --baseline-only
uv run --project apps/api python evaluation/run_eval.py --repair --run-name final --concurrency 2
uv run --project apps/api python evaluation/verify_feedback.py
```

真实模型可在 Web 工作台保存模型设置后点击「开始真实模型对比实验」。也可以使用进程环境变量执行同一场景的四策略小试：

```powershell
$env:REVIEW_PROVIDER="openai_compatible"
$env:REVIEW_BASE_URL="https://api.deepseek.com/v1"
$env:REVIEW_MODEL="<your-model-id>"
# 在当前终端安全配置 REVIEW_API_KEY 后运行
uv run --project apps/api python evaluation/run_eval.py --repair --scenario ui-mobile --token-budget 100000 --time-budget 900 --run-name comparison
```

确认初始缺陷失败、修复后全套验收通过后，再运行完整 20×4。输出写入 Git 忽略的 data/repair-evaluation*。本地 Hugging Face 权重可通过 [本地模型服务](docs/local-model.md) 配置。

## 工程验证

```sh
uv run --project apps/api ruff check apps/api
uv run --project apps/api mypy apps/api/src
uv run --project apps/api pytest apps/api/tests
cd apps/web
pnpm build
pnpm test
pnpm e2e
```

本机通过 130 项 Pytest（1 项真实模型测试默认跳过）、Ruff、Mypy、TypeScript、生产构建、Web Vitest、示例应用真实 MongoDB Vitest 6 项、Compose 冷启动 Playwright 2 项和单端口工作台 Playwright 4 项。GitHub Actions 已配置后端、前端、Compose 全栈浏览器、MongoDB 集成与 Docker Benchmark 验收。远程 CI 尚未运行。

## 文档

- [修复与隔离设计](docs/repair.md)
- [架构](docs/architecture.md)
- [实验方法和结果](docs/final-evaluation.md)
- [安全审计](docs/final-security.md)
- [3–5 分钟演示及深度面试材料](docs/interview.md)

## 已知限制

当前为本地单用户工作台。本机已安装 Docker Desktop，后端启动遇到文件跨盘重命名错误；已验证 WSL 2 Docker Engine、官方 hello-world 和 MongoDB 7.0.50，并通过示例应用的 6 项 Vitest（含真实数据库/API 集成测试）。四轮完整 Mock 和单独复测均有真实容器验收结果，历史 blocked 记录完整保留。第四轮 v4 资源配置下 80/80 verified，未发生环境重试；历史 `exit=14` 根因尚未由日志完全确认。真实 Qwen 模型实验使用已有 1.5B 权重与 CPU，历史小试失败记录完整保留；DeepSeek `deepseek-flash` 完整矩阵为 72/80 verified，8 个 failed 组合仍需通过模型输出与补丁流程改进提高稳定性。上传项目依赖第三方包、指定构建系统、复杂测试配置时，测试明确标记 blocked。Docker 隔离需要实际环境安全配置；公网运行还需要认证、授权、限流及独立执行基础设施。

MIT License.
