from openai import AsyncOpenAI
from src.llm.base import BaseLLMClient

_PROVIDER_URLS = {
    "deepseek": "https://api.deepseek.com/v1",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "zhipu": "https://open.bigmodel.cn/api/paas/v4",
}

_PROVIDER_MODELS = {
    "deepseek": "deepseek-chat",
    "qwen": "qwen-turbo",
    "zhipu": "glm-4",
}


class OpenAICompatibleClient(BaseLLMClient):
    def __init__(self, provider: str, api_key: str, base_url: str = ""):
        url = base_url or _PROVIDER_URLS.get(provider, _PROVIDER_URLS["deepseek"])
        self._model = _PROVIDER_MODELS.get(provider, _PROVIDER_MODELS["deepseek"])
        # 懒加载 client：构造时不校验凭据，保证无 key 时工厂仍可返回客户端（验收标准）
        self._api_key = api_key
        self._base_url = url
        self._client: AsyncOpenAI | None = None

    def _get_client(self) -> AsyncOpenAI:
        if self._client is None:
            self._client = AsyncOpenAI(api_key=self._api_key or "EMPTY", base_url=self._base_url)
        return self._client

    async def chat(self, messages, tools=None):
        kwargs = {"model": self._model, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        resp = await self._get_client().chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        return {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [tc.model_dump() for tc in (msg.tool_calls or [])] or None,
        }

    async def stream(self, messages, tools=None):
        kwargs = {"model": self._model, "messages": messages, "stream": True}
        if tools:
            kwargs["tools"] = tools
        async for chunk in await self._get_client().chat.completions.create(**kwargs):
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta.content:
                yield {"type": "token", "content": delta.content}
