# CodeReview Agent

本地多语言代码审查工作台，安全导入代码、混合检索、异步审查与证据校验。

![Mock 审查工作台](docs/assets/workbench.png)

## 快速开始

安装 Python 3.11+、uv、Node.js 和 pnpm。从仓库根目录启动两个终端。

```sh
cd apps/api
uv sync
uv run uvicorn code_review_agent.main:app --host 127.0.0.1 --port 8000
```

```sh
cd apps/web
pnpm install
pnpm dev
```

Windows 当前工作区可运行 `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1` 一键构建前端并启动集成服务，浏览器自动打开 http://127.0.0.1:8765。Docker 用户可运行 `docker compose up --build`（本地未验证）。

一键启动使用 http://127.0.0.1:8765，双终端开发使用 http://127.0.0.1:5173。打开页面后，选择「体验多语言 Demo」并开始检查。默认 Demo / Mock，确定性本地规则生成审查候选。真实调用可在模型设置中选择国内、国际或本地模型预设，查询模型列表、填写 API Key 和模型 ID，然后测试连接。

## 架构

```mermaid
flowchart LR
  UI[React workbench] --> API[FastAPI]
  API --> Ingest[Safe import]
  Ingest --> DB[(SQLite)]
  DB --> RAG[Tree-sitter + FTS5 + vector RRF]
  RAG --> Agents[Parallel category agents]
  Agents --> Verify[Evidence verification]
  Verify --> Reports[JSON and Markdown]
  Agents --> Provider[Mock / OpenAI Chat / Responses / Claude / Gemini]
```

结构化解析：Python、JavaScript、TypeScript、Java、Go。C/C++、C#、Rust、PHP、Ruby 使用文本行窗口。grammar 不可用或解析失败会降级。Embedding 为本地确定性 token hashing，向量使用 SQLite 持久化与 sqlite-vec 余弦排序（不可加载时使用 Python 余弦排序），FTS5 BM25 结合 RRF。

## 模型兼容性

国内支持 DeepSeek、通义千问 Qwen、Kimi、智谱 GLM、MiniMax、豆包、混元、千帆及硅基流动等 OpenAI-compatible 服务。国际支持 OpenAI Chat/Responses、Claude Messages、Gemini GenerateContent、Grok、Mistral、Groq 和 OpenRouter；本地支持 Ollama、LM Studio、vLLM。提供服务商预设、自定义端点、模型列表和推理参数能力声明。详见 [模型适配指南](docs/model-providers.md)。

## 验证

```sh
cd apps/api
uv run pytest
cd ../web
pnpm build
pnpm test
```

## 实测结果

本地通过 65 项后端测试（1 项真实付费模型 smoke test 默认跳过）、Mypy、Ruff、TypeScript 生产构建、1 项 Vitest 测试和 2 项 Edge Playwright 测试。固定 Mock 样例命中预期问题 3/3，合并重复问题 3 条，检索到预期定义。详情见 [验证记录](docs/verification.md)。

## 已知限制

本地单用户原型。远程 Embedding、完整覆盖率及更多浏览器场景属于待完成项目。兼容端点允许自定义，默认能力未知，按协议及具体模型声明映射推理参数。模型的实际审查能力需真实凭据验证。代码在本地 SQLite 保存，远程模型调用发送必要代码片段。未经部署安全设计不应公开服务。上传项目代码不会被执行。

MIT License.








