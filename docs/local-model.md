# 本地真实模型服务

本机实验使用已有 D:\models\qwen2.5-1.5b 下的 Hugging Face Qwen 1.5B 权重，Python 3.11 系统环境已经安装 PyTorch。Transformers 4.51.3 和 safetensors 安装在项目忽略的 data/local-model-deps 中。当前 PyTorch 使用 CPU，因此大上下文生成较慢。

如已有模型和 torch/transformers 环境，可运行 `powershell -ExecutionPolicy Bypass -File scripts/start-local-model.ps1`，或手动启动：

```powershell
$env:PYTHONPATH=(Resolve-Path data/local-model-deps).Path
$env:HF_HUB_OFFLINE="1"
$env:TRANSFORMERS_OFFLINE="1"
python scripts/serve_local_model.py --model-dir "D:\models\qwen2.5-1.5b" --port 8015 --alias qwen2.5-1.5b-local --threads 6
```

模型设置中选择 OpenAI Chat Completions，Base URL 为 http://127.0.0.1:8015/v1，模型名 qwen2.5-1.5b-local，密钥留空。该服务仅监听回环地址，不下载权重、不向外传输代码。忙时返回 429，客户端断开后尝试停止生成，遇到完整 JSON 对象提前结束。

历史本地 Qwen 实验是模型调用与失败分析，尚无该模型经过隔离测试的 verified 修复。当前 WSL Docker 隔离环境已验证，可以通过已配置的 DeepSeek 或其他真实模型进行同场景四策略小试，保持同一模型、预算与测试标准。
