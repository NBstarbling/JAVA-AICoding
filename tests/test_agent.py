import os
import pytest


@pytest.mark.asyncio
async def test_agent_runs():
    # 无 LLM_API_KEY 时跳过真实调用（验收：无 key 其余测试全绿）
    if not os.getenv("LLM_API_KEY"):
        pytest.skip("no LLM_API_KEY")

    from src.agent.graph import build_agent
    agent = build_agent()
    events = [e async for e in agent.run([{"role": "user", "content": "1+1 等于多少？用代码算一下"}])]
    assert any(e["type"] == "done" for e in events)
