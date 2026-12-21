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

Windows 当前工作区也可运行 `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1` 启动。Docker 用户可运行 `docker compose up --build`（本地未验证）。

打开 http://127.0.0.1:5173，选择「体验多语言 Demo」并开始检查。默认 Demo / Mock，确定性本地规则生成审查候选。真实调用可在模型设置里选择 OpenAI Compatible、输入模型名和密钥，通过测试连接检查服务。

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
  Agents --> Provider[Mock / OpenAI compatible]
```

结构化解析：Python、JavaScript、TypeScript、Java、Go。C/C++、C#、Rust、PHP、Ruby 使用文本行窗口。grammar 不可用或解析失败会降级。Embedding 为本地确定性 token hashing，向量使用 SQLite 持久化与 sqlite-vec 余弦排序（不可加载时使用 Python 余弦排序），FTS5 BM25 结合 RRF。

## 验证

```sh
cd apps/api
uv run pytest
cd ../web
pnpm build
pnpm test
```

## 实测结果

本地通过 20 项后端测试、Mypy、Ruff、TypeScript 生产构建、1 项 Vitest 测试和 1 项 Edge Playwright 主流程测试。固定 Mock 样例命中预期问题 3/3，合并重复问题 3 条，检索到预期定义。详情见 [验证记录](docs/verification.md)。

## 已知限制

本地单用户原型。原生 Anthropic/Gemini、远程 Embedding、完整覆盖率及更多浏览器场景属于待完成项目。兼容端点允许自定义，默认能力未知，明确声明支持才映射 reasoning_effort。模型的实际审查能力需真实凭据验证。代码在本地 SQLite 保存，远程模型调用发送必要代码片段。未经部署安全设计不应公开服务。上传项目代码不会被执行。

MIT License.





