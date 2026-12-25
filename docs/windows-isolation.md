# Windows 本地隔离环境

## 已验证环境

| 组件 | 实际版本及状态 |
|---|---|
| WSL | Ubuntu 26.04.1 LTS，WSL 2，systemd 正常运行 |
| Docker Desktop | 4.103.0，安装成功，启动时后端出现跨盘文件重命名错误 |
| Windows Docker CLI | 29.10.2，Compose 5.8.1 |
| WSL Docker Engine | 29.1.3，客户端及守护进程正常响应 |
| WSL Docker Compose | 2.40.3 |
| MongoDB | 官方 `mongo:7`，实际 7.0.50 |

实际执行 `hello-world` 成功，包括通过 Docker Hub 拉取镜像、启动和退出 Linux 容器。WSL NAT 环境直连 Docker Hub 超时，使用现有 Windows 本机代理后正常拉取。代理地址基于当前 WSL 网关，网关变化时需相应更新 Docker 服务的代理配置。

本机 Docker 服务代理配置位于 Ubuntu 的 `/etc/systemd/system/docker.service.d/code-review-proxy.conf`。在当前 Windows 代理端口为 7890 且 WSL 网关确实可连接时，可在镜像构建阶段显式传递代理变量：

```powershell
wsl -d Ubuntu -u root --exec sh -c 'gateway=$(ip route show default | cut -d " " -f3); docker build --build-arg HTTP_PROXY=http://$gateway:7890 --build-arg HTTPS_PROXY=http://$gateway:7890 -f evaluation/Dockerfile -t code-review-benchmark:local .'
```

构建代理仅用于下载可信依赖。Benchmark 执行仍使用内部网络及固定测试命令。

Benchmark 镜像实际构建成功，包含 Node 24、锁定依赖、Chromium 和可信验收文件。干净基准首次执行发现 Vite 需要可写临时缓存，随后浏览器新页面实测触发 `pthread_create: Resource temporarily unavailable` 与 PID 限制计数。增加 16 MiB 专用 Vite tmpfs、将仍有限制的 PID 上限调整为 256 后，干净基准 **25/25** 验收通过，MongoDB 观测为 3 条固定任务、2 条 todo、1 条 doing。容器根文件系统和输入源码继续保持只读。

## Windows PowerShell 运行方式

优先选择已正常启动的 Docker Desktop；其 CLI 路径会由系统配置或程序自动发现。如果使用现有 Ubuntu Docker Engine，则保持 Desktop 关闭，启动 WSL 中的 Docker 服务：

```powershell
wsl -d Ubuntu -u root --exec systemctl start docker
wsl -d Ubuntu -u root --exec docker version
wsl -d Ubuntu -u root --exec docker compose version
wsl -d Ubuntu -u root --exec docker run --rm hello-world
wsl -d Ubuntu -u root --exec docker pull mongo:7
wsl -d Ubuntu -u root --exec docker pull python:3.12-slim
wsl -d Ubuntu -u root --exec docker build -f evaluation/Dockerfile -t code-review-benchmark:local .
$env:REVIEW_DOCKER_WSL_DISTRO = 'Ubuntu'
uv run --project apps/api python evaluation/run_eval.py --repair --baseline-only
uv run --project apps/api python evaluation/run_eval.py --repair --scenario ui-mobile --scenario db-pagination --scenario security-owner --scenario logic-due --strategy multi --run-name representative
uv run --project apps/api python evaluation/run_eval.py --repair --run-name final --concurrency 2
```

上述命令在仓库根目录运行。使用 `powershell -ExecutionPolicy Bypass -File scripts/start-local.ps1 -DockerWslDistro Ubuntu` 可以在单端口工作台中启用同一后端。Docker 命令通过 WSL 调用本地 Unix socket，修复源文件的 Windows 驱动器路径转换为 WSL 路径；未开启 Docker TCP API。Windows Python 已实际通过该适配层读取挂载在 `/input` 的临时源码文件，退出码为 0。

## 本机数据库测试

使用临时容器、512 MiB 内存限制、单 CPU、临时数据库目录，并仅在 `127.0.0.1:27019` 发布 MongoDB 端口。通过 `MONGO_TEST_URL=mongodb://127.0.0.1:27019` 执行示例应用 `pnpm test`，真实 MongoDB 测试及 5 项领域测试全部通过。集成测试覆盖注册登录、JWT、资源所有者隔离、查询分页、更新、统计、删除及未认证请求拒绝。测试创建独立随机数据库，结束后删除数据库和对应临时容器。

后端 130 项 Pytest 通过（1 项真实模型测试跳过），Ruff 与 Mypy 通过；示例应用和 Web 工作台 TypeScript、构建与现有 Vitest 通过。

基准网站 Docker Compose 冷启动成功，使用 Windows Edge 的 Playwright 2 项浏览器测试通过。真实全栈测试完成注册、登录、创建、编辑、删除和空列表确认，直接访问 Vite、Express 和独立 MongoDB，随后清理 Compose 项目。可复现命令为 `docker compose up -d --build`，设置 `REVIEW_FULL_STACK_URL=http://127.0.0.1:4173` 后执行 `pnpm e2e`，完成后 `docker compose down --volumes`。

上传 Python 项目受控测试使用 `python:3.12-slim`，通过实际 `run_uploaded` 执行一个自建算术缺陷和受保护的 unittest：初始版本 0 通过、1 失败；应用受控补丁后 1 通过、0 失败，原始快照保持不变。该测试验证隔离和补丁执行路径，真实模型生成补丁仍需另行实验。

历史 Mock 实验中的 blocked 结果保留。Benchmark 修复只有初始缺陷被检测、补丁在隔离环境中执行且全部必要验收和回归测试通过时，才能记为 verified。新批次结果写入 Git 忽略的 `data/repair-evaluation*`，凭据通过模型配置或进程环境提供。

首轮完整 Docker Mock 评估执行 80 次，77 verified、2 failed、1 blocked。三个未验证结果均缺少 6 项数据库检查的完整执行，不能记为成功。首轮记录保存在 `data/repair-evaluation-final-wsl-first-pass/`。为降低初始化竞争，已补充 Docker 内 MongoDB ping、容器内连接探测，以及固定 Fixture 的索引初始化与重建顺序。重建镜像后干净基准再次通过 25/25；第二轮完整 80 次取得 79 verified、1 blocked。唯一阻塞场景在补充一次有限数据库重建重试后单独复测通过，保存为 `data/repair-evaluation-retry/`。两轮完整批次与独立复测的结果见 [最终实验记录](final-evaluation.md)。

第三轮完整 80 次记录 79 verified、1 blocked，失败的数据库启动重试保留实际 `exit=14` 和 `oom=false`。独立启动探测 10 次均成功；空库数据目录实际使用 201 MiB，原 256 MiB tmpfs 仅余 56 MiB。为增加受限存储余量，最新 runner 将 MongoDB 数据 tmpfs 调整为 512 MiB、内存 768 MiB、PID 上限 256，保留内部网络和一次环境重试。此前原始第三轮数据单独归档。

第四轮使用 `mongo-bounded-storage-v4` 完成实际容器复测。干净基准 25/25 通过且无环境重试；完整矩阵 80/80 verified，修复后累计 2000/2000 项检查通过，无 failed、blocked、cancelled 或环境重试。第三轮阻塞的 `db-pagination / direct` 本轮初始验收 23 通过、2 失败，修复后 25/25 通过。原始结果归档在 `data/repair-evaluation-final-wsl-fourth-pass/`；历史 `exit=14` 的根因尚未由日志完全确认，本轮未复现。

查询感知检索修复后，DeepSeek `deepseek-flash` 先通过四策略小试，再完成真实模型完整矩阵：72/80 verified、8 failed、0 blocked、0 cancelled，环境重试为 0，模型报告总 Token 为 343068。Direct 与 ReAct 各 20/20 verified，RAG 17/20，Multi-Agent 15/20。结果保存在 `data/repair-evaluation-live-final/`，所有失败组合保留原始记录。

如果完整评估中途停止，在原命令末尾追加 `--resume` 可以继续未完成场景。恢复时会校验模型、预算、源码哈希、镜像 ID、策略以及并发数等实验条件。

用户也可在 Web 工作台的模型设置中配置真实模型凭据，选择 Benchmark 场景后点击「开始真实模型对比实验」。服务在内存中复用该会话配置，先运行四策略小试；只有全部 verified 才启动完整 80 次。批次支持取消与查看进度，模型密钥不会写入评估文件。
