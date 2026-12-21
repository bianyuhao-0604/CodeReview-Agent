# 模型供应商与配置

工作台的模型设置支持服务商预设、自定义协议与 Base URL、账户模型列表（如服务端支持）、手动输入模型 ID、会话级密钥、真实连接测试和结构化结果校验。

## 支持矩阵

| 供应商 / 模型系列 | API 协议 | Base URL |
|---|---|---|
| OpenAI GPT | Chat Completions / Responses | https://api.openai.com/v1 |
| Anthropic Claude | Messages | https://api.anthropic.com/v1 |
| Google Gemini | GenerateContent (Developer API) | https://generativelanguage.googleapis.com/v1beta |
| DeepSeek | Chat Completions | https://api.deepseek.com/v1 |
| 通义千问 Qwen | Chat Completions | https://dashscope.aliyuncs.com/compatible-mode/v1 |
| 月之暗面 Kimi | Chat Completions | https://api.moonshot.cn/v1 |
| 智谱 GLM | Chat Completions | https://open.bigmodel.cn/api/paas/v4 |
| MiniMax、豆包、混元、千帆、硅基流动 | Chat Completions | 预设填写，支持修改 |
| Grok、Mistral、Groq、OpenRouter | Chat Completions | 预设填写，支持修改 |
| Ollama、LM Studio、vLLM | Chat Completions | 本机服务，端口可改 |

预设覆盖接口连接配置，模型 ID、账号授权、限额及具体功能取决于供应商。模型列表接口仅在供应商提供时可用，也可以直接填写控制台显示的模型 ID。火山方舟等服务可能需要部署 ID。远程端点须使用 HTTPS，本机回环地址支持 HTTP 及无密钥模式。Gemini 原生适配器使用 Google AI Studio API Key，Vertex AI 的 OAuth/项目鉴权属于后续扩展。

## 使用

1. 打开模型设置，选择服务商，确认协议和 Base URL。
2. 输入该提供商的 API Key。本地回环服务可留空。
3. 获取模型列表或手动输入模型 ID。列表是当前账户的服务端返回结果。
4. 根据具体型号选择推理能力声明；不确定时保持未知 / auto。
5. 保存并测试连接。测试发送一段固定无敏感内容的 Python 示例，验证返回的 findings JSON。
6. 回到项目并开始审查。

## 推理参数映射

| 声明模式 | 实际请求 |
|---|---|
| 未知 / auto | 省略推理覆盖参数 |
| OpenAI Chat effort | reasoning_effort |
| OpenAI Responses effort | reasoning.effort |
| DeepSeek | thinking.type=enabled；low→low，medium/high→high |
| Qwen budget | enable_thinking=true + thinking_budget |
| 仅开关 | enable_thinking=true；各非 auto 强度效果相同 |
| Claude adaptive | thinking.type=adaptive + output_config.effort |
| Claude extended | thinking.type=enabled + budget_tokens |
| Gemini level | thinkingConfig.thinkingLevel |
| Gemini budget | thinkingConfig.thinkingBudget |

预算模式以配置的最大输出 Token 约束，保留至少 1024 Token 给回答。某些模型只支持特定等级、预算范围或默认思考模式，请按具体型号文档配置。切换模型时重置能力声明，避免发送未经确认的参数。OpenAI Chat 的 max_completion_tokens 与兼容服务的 max_tokens 可手动调整。

## 安全和测试

密钥仅通过后端内存保存。更换 API 协议或 Base URL 时要求重新提供对应密钥，避免将原有密钥发送给其他服务。服务错误不会回显供应商原始响应、认证头或密钥。响应型 reasoning/thinking 内容不进入审查结果。连接/读取/总请求超时及响应大小受限。

普通 CI 使用 httpx MockTransport 验证请求与响应，无需真实密钥。真实 smoke test 需要显式设置 REVIEW_LIVE_SMOKE=1、REVIEW_PROVIDER、REVIEW_BASE_URL、REVIEW_MODEL、REVIEW_API_KEY（本地服务可省略），然后在 apps/api 执行：

```sh
uv run pytest tests/test_live_provider.py
```

可选 REVIEW_REASONING_MODE、REVIEW_REASONING_EFFORT。请从可信环境变量读入凭据。

## 官方文档

- [OpenAI Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create)
- [OpenAI Responses](https://developers.openai.com/api/reference/resources/responses/methods/create)
- [Claude Messages](https://platform.claude.com/docs/en/api/messages)
- [Gemini API](https://ai.google.dev/api/generate-content)
- [DeepSeek thinking mode](https://api-docs.deepseek.com/guides/thinking_mode/)
- [Qwen DashScope](https://docs.qwencloud.com/api-reference/chat/dashscope)
- [硅基流动](https://docs.siliconflow.cn/docs/userguide/quickstart)
- [火山方舟](https://docs.volcengine.com/docs/ark/chat-api)
- [腾讯混元](https://cloud.tencent.com/document/product/1729/111007)

