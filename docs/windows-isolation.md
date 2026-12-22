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
uv run --project apps/api python evaluation/run_eval.py --repair --scenario ui-mobile --scenario db-pagination --scenario security-owner --scenario logic-due --strategy multi --run-name representative
uv run --project apps/api python evaluation/run_eval.py --repair --run-name final
```

上述命令在仓库根目录运行。当模型工作台从同一 PowerShell 启动时，会继承 `REVIEW_DOCKER_WSL_DISTRO`。Docker 命令通过 WSL 调用本地 Unix socket，修复源文件的 Windows 驱动器路径转换为 WSL 路径；未开启 Docker TCP API。

## 本机数据库测试

使用临时容器、512 MiB 内存限制、单 CPU、临时数据库目录，并仅在 `127.0.0.1:27019` 发布 MongoDB 端口。通过 `MONGO_TEST_URL=mongodb://127.0.0.1:27019` 执行示例应用 `pnpm test`，真实 MongoDB 测试及 5 项领域测试全部通过。集成测试覆盖注册登录、JWT、资源所有者隔离、查询分页、更新、统计、删除及未认证请求拒绝。测试创建独立随机数据库，结束后删除数据库和对应临时容器。

后端 127 项 Pytest 通过（1 项真实模型测试跳过），Ruff 与 Mypy 通过；示例应用和 Web 工作台 TypeScript、构建与现有 Vitest 通过。

历史 Mock 实验中的 blocked 结果保留。Benchmark 修复只有初始缺陷被检测、补丁在隔离环境中执行且全部必要验收和回归测试通过时，才能记为 verified。新批次结果写入 Git 忽略的 `data/repair-evaluation*`，凭据通过模型配置或进程环境提供。
