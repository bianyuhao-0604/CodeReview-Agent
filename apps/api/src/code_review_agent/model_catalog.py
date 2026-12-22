"""Provider presets are connection defaults, not model capability guarantees."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Preset:
    id: str
    name: str
    provider: str
    base_url: str
    region: str
    token_limit_field: str = "max_tokens"


PRESETS = (
    Preset(
        "local_qwen", "本地 Qwen · 8015", "openai_compatible", "http://127.0.0.1:8015/v1", "本地"
    ),
    Preset(
        "openai",
        "OpenAI · GPT",
        "openai_compatible",
        "https://api.openai.com/v1",
        "国际",
        "max_completion_tokens",
    ),
    Preset(
        "openai_responses",
        "OpenAI · Responses",
        "openai_responses",
        "https://api.openai.com/v1",
        "国际",
    ),
    Preset("anthropic", "Anthropic · Claude", "anthropic", "https://api.anthropic.com/v1", "国际"),
    Preset(
        "gemini",
        "Google · Gemini",
        "gemini",
        "https://generativelanguage.googleapis.com/v1beta",
        "国际",
    ),
    Preset("xai", "xAI · Grok", "openai_compatible", "https://api.x.ai/v1", "国际"),
    Preset("mistral", "Mistral AI", "openai_compatible", "https://api.mistral.ai/v1", "国际"),
    Preset("groq", "Groq", "openai_compatible", "https://api.groq.com/openai/v1", "国际"),
    Preset("openrouter", "OpenRouter", "openai_compatible", "https://openrouter.ai/api/v1", "国际"),
    Preset("deepseek", "DeepSeek", "openai_compatible", "https://api.deepseek.com/v1", "国内"),
    Preset(
        "qwen",
        "阿里云百炼 · 通义千问 Qwen",
        "openai_compatible",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "国内",
    ),
    Preset(
        "qwen_intl",
        "Qwen · 国际站",
        "openai_compatible",
        "https://dashscope-intl.aliyuncs.com/compatible-mode/v1",
        "国际",
    ),
    Preset("kimi", "月之暗面 · Kimi", "openai_compatible", "https://api.moonshot.cn/v1", "国内"),
    Preset(
        "glm", "智谱 · GLM", "openai_compatible", "https://open.bigmodel.cn/api/paas/v4", "国内"
    ),
    Preset("minimax", "MiniMax", "openai_compatible", "https://api.minimaxi.com/v1", "国内"),
    Preset(
        "minimax_intl", "MiniMax · 国际站", "openai_compatible", "https://api.minimax.io/v1", "国际"
    ),
    Preset(
        "doubao",
        "火山方舟 · 豆包",
        "openai_compatible",
        "https://ark.cn-beijing.volces.com/api/v3",
        "国内",
    ),
    Preset(
        "siliconflow",
        "硅基流动 · SiliconFlow",
        "openai_compatible",
        "https://api.siliconflow.cn/v1",
        "国内",
    ),
    Preset(
        "hunyuan",
        "腾讯混元",
        "openai_compatible",
        "https://api.hunyuan.cloud.tencent.com/v1",
        "国内",
    ),
    Preset(
        "baidu", "百度千帆 · ERNIE", "openai_compatible", "https://qianfan.baidubce.com/v2", "国内"
    ),
    Preset("ollama", "Ollama", "openai_compatible", "http://127.0.0.1:11434/v1", "本地"),
    Preset("lmstudio", "LM Studio", "openai_compatible", "http://127.0.0.1:1234/v1", "本地"),
    Preset("vllm", "vLLM", "openai_compatible", "http://127.0.0.1:8001/v1", "本地"),
)


def presets():
    return [asdict(preset) for preset in PRESETS]
