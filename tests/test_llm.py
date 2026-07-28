import pytest
from src.llm.base import BaseLLMClient


def test_factory_returns_client():
    from src.llm.factory import get_llm_client
    client = get_llm_client()
    assert isinstance(client, BaseLLMClient)


@pytest.mark.asyncio
async def test_chat_returns_content():
    from src.llm.factory import get_llm_client
    client = get_llm_client()
    # 无 key 时跳过真实调用
    import os
    if not os.getenv("LLM_API_KEY"):
        pytest.skip("no LLM_API_KEY")
    resp = await client.chat([{"role": "user", "content": "hi"}])
    assert "content" in resp
