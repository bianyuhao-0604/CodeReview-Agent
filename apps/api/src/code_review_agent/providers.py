import re

from .contracts import Candidate
from .provider_http import (
    AnthropicProvider,
    GeminiProvider,
    OpenAICompatibleProvider,
    OpenAIResponsesProvider,
)

RULES = [
    ("bug", r"range\(len\(\w+\)\s*\+\s*1\)", "循环边界越界", "移除额外的 +1。", "high"),
    (
        "security",
        r"(?i)(api[_-]?key|password|secret)\s*[:=]\s*['\"]",
        "硬编码凭据",
        "从环境或密钥管理器读取。",
        "high",
    ),
    ("security", r"\b(?:eval|exec)\s*\(", "动态执行风险", "使用明确的数据解析或白名单。", "high"),
    ("maintainability", r"\bTODO\b", "待处理维护事项", "明确责任和完成条件。", "low"),
]


def local_rules(file, category):
    for line_no, line in enumerate(file["content"].splitlines(), file["start_line"]):
        for cat, regex, title, suggestion, severity in RULES:
            if cat == category and re.search(regex, line):
                yield Candidate(
                    title=title,
                    category=cat,
                    severity=severity,
                    confidence=0.9,
                    file_path=file["file_path"],
                    start_line=line_no,
                    end_line=line_no,
                    quote=line,
                    message=title + "，请检查对应代码。",
                    suggestion=suggestion,
                )


class MockProvider:
    async def list_models(self, settings):
        return {"models": ["mock-v1"]}

    async def complete(self, settings, category, chunk, context):
        return list(local_rules(chunk, category))

    async def health_check(self, settings):
        return {"ok": True, "message": "Demo / Mock，无网络调用"}


def provider_for(settings):
    providers = {
        "mock": MockProvider,
        "openai_compatible": OpenAICompatibleProvider,
        "openai_responses": OpenAIResponsesProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
    }
    return providers[settings.provider]()
