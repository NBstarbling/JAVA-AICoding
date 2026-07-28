import json
from typing import AsyncIterator, Dict, List, TypedDict, Annotated
from langgraph.graph import StateGraph, END
from langgraph.graph.message import add_messages
from src.llm.factory import get_llm_client
from src.tools.registry import list_tool_schemas, call_tool

class State(TypedDict):
    messages: Annotated[List[dict], add_messages]

MAX_ITER = 5


async def _llm_node(state: State) -> dict:
    client = get_llm_client()
    tools = list_tool_schemas()
    resp = await client.chat(state["messages"], tools or None)
    return {"messages": [resp]}


async def _tool_node(state: State) -> dict:
    last = state["messages"][-1]
    results = []
    for tc in (last.get("tool_calls") or []):
        name = tc["function"]["name"]
        args = json.loads(tc["function"]["arguments"])
        res = call_tool(name, args)
        results.append({
            "role": "tool",
            "content": json.dumps(res, ensure_ascii=False),
            "tool_call_id": tc["id"],
        })
    return {"messages": results}


def _should_continue(state: State) -> str:
    last = state["messages"][-1]
    if last.get("tool_calls"):
        return "tools"
    return END


def build_agent():
    g = StateGraph(State)
    g.add_node("llm", _llm_node)
    g.add_node("tools", _tool_node)
    g.set_entry_point("llm")
    g.add_conditional_edges("llm", _should_continue, {"tools": "tools", END: END})
    g.add_edge("tools", "llm")
    compiled = g.compile()

    async def run(messages: List[dict]) -> AsyncIterator[Dict]:
        state = {"messages": messages}
        async for chunk in compiled.astream(state):
            # LangGraph 增量事件，这里把 assistant token 暴露出去
            for node, val in chunk.items():
                if node == "llm":
                    msg = val["messages"][-1]
                    if msg.get("content"):
                        yield {"type": "token", "content": msg["content"]}
                if node == "tools":
                    yield {"type": "tool_call", "content": "tool executed"}
        yield {"type": "done"}

    return run
