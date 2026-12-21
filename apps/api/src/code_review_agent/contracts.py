from typing import Literal

from pydantic import BaseModel, Field

Category = Literal["bug", "security", "performance", "maintainability", "style"]
Severity = Literal["critical", "high", "medium", "low", "info"]


class Snippet(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    file_path: str = Field(min_length=1, max_length=300)
    content: str = Field(min_length=1, max_length=500_000)


class ModelSettings(BaseModel):
    provider: Literal["mock", "openai_compatible", "openai_responses", "anthropic", "gemini"] = (
        "mock"
    )
    base_url: str = "https://api.openai.com/v1"
    model: str = "mock-v1"
    reasoning_effort: Literal["auto", "low", "medium", "high"] = "auto"
    reasoning_supported: bool = False
    reasoning_mode: Literal[
        "unknown",
        "effort",
        "deepseek",
        "qwen_budget",
        "thinking_toggle",
        "claude_adaptive",
        "claude_budget",
        "gemini_level",
        "gemini_budget",
    ] = "unknown"
    token_limit_field: Literal["auto", "max_tokens", "max_completion_tokens"] = "auto"
    max_tokens: int = Field(default=8192, ge=2048, le=65536)
    api_key: str = Field(default="", max_length=4096)


class Candidate(BaseModel):
    title: str
    category: Category
    severity: Severity
    confidence: float = Field(ge=0, le=1)
    file_path: str
    start_line: int = Field(ge=1)
    end_line: int = Field(ge=1)
    quote: str = Field(min_length=1)
    message: str
    suggestion: str


class ReviewRequest(BaseModel):
    project_id: str
