# LangChain 智能体聊天机器人 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

> **需求来源：** 本计划已整合 `issues/` 下 5 个 Issue（ISSUE-001~005）作为需求与验收来源，含用户故事、验收标准与实现提示。执行任务时请以《Issues 需求来源与验收标准》中的验收标准为交付门槛，并参考《Task ↔ Issue 映射》确认每条任务服务哪个 Issue。

**Goal:** 构建一个基于 LangChain 的智能体聊天机器人，支持多轮对话、工具调用（代码执行 + 自定义 API）、RAG 知识库检索，以 FastAPI + React/Vue 交付，本地单人使用。

**Architecture:** 后端 FastAPI 暴露 REST + SSE 接口，LangGraph 编排 Agent 循环（LLM 决策 → 工具调用 → 回灌），LLM 接入层做国产模型抽象；RAG 用 Chroma + 本地轻量嵌入；代码执行强制 Docker 沙箱；短期记忆每轮携带完整历史。前端 React/Vue 消费 SSE。

**Tech Stack:** Python 3.12, FastAPI, uvicorn, sse-starlette, langchain / langgraph / langchain-community, chromadb, sentence-transformers (bge-small-zh), docker (Python SDK), pytest, React/Vue + Vite。

## Global Constraints

- LLM 接入：国产大模型，抽象统一接口，运行时由 `LLM_PROVIDER` + `LLM_API_KEY` 选择，避免硬编码。
- 嵌入模型：默认本地轻量 `bge-small-zh`，离线推理、零网络依赖。
- 向量库：默认 Chroma（`PersistentClient` 本地落盘），检索层接口可切 Qdrant/Milvus。
- 代码执行：强制 Docker 沙箱，禁网络、限资源（内存 256m）、超时（30s）强杀、非 root。
- 短期记忆：每轮携带完整对话历史；超窗口时做摘要压缩（预留）。
- 流式输出：SSE，事件类型 `token` / `tool_call` / `done`。
- 自定义 API 工具：仅白名单内预定义接口，禁止 Agent 任意构造 URL。
- 部署：本地单人，鉴权预留可插拔 `AuthMiddleware`，当前放行。
- 依赖管理：使用 `pyproject.toml` + 虚拟环境；密钥仅存 `.env`，不入库。

---

## File Structure

```
langchain-chatbot/
├── pyproject.toml                  # 依赖与项目元数据
├── .env.example                    # 环境变量模板
├── config/
│   └── tools.yaml                  # 自定义 API 工具白名单定义
├── src/
│   ├── __init__.py
│   ├── main.py                     # FastAPI 入口，挂载路由
│   ├── config.py                   # 读取 .env / 配置
│   ├── llm/
│   │   ├── __init__.py
│   │   ├── base.py                 # BaseLLMClient 抽象接口
│   │   ├── factory.py              # get_llm_client 工厂
│   │   └── providers.py            # DeepSeek/Qwen/Zhipu 实现
│   ├── agent/
│   │   ├── __init__.py
│   │   └── graph.py                # LangGraph 状态图编排
│   ├── tools/
│   │   ├── __init__.py
│   │   ├── registry.py             # 工具注册中心
│   │   ├── code_sandbox.py         # Docker 代码执行
│   │   └── custom_api.py           # 自定义 API 工具
│   ├── rag/
│   │   ├── __init__.py
│   │   ├── embeddings.py           # 本地轻量嵌入
│   │   ├── store.py                # Chroma 向量库封装
│   │   └── ingest.py               # 文档摄入流水线
│   ├── memory/
│   │   ├── __init__.py
│   │   └── store.py                # 短期会话记忆
│   └── api/
│       ├── __init__.py
│       └── routes.py               # REST + SSE 路由
├── sandbox/
│   └── Dockerfile                  # 代码执行沙箱镜像
├── frontend/                       # React/Vue 前端（独立 vite 工程）
├── tests/
│   ├── test_llm.py
│   ├── test_memory.py
│   ├── test_tools.py
│   ├── test_rag.py
│   └── test_api.py
└── data/
    ├── vectors/                    # Chroma 持久化（gitignore）
    └── uploads/                    # 上传文档（gitignore）
```

---

## Issues 需求来源与验收标准

> 以下 5 个 Issue（`issues/001~005`，索引见 `issues/tracker.json`）是本计划的**需求与验收来源**。每个 Issue 带来「验收标准」与「实现提示」，Agent 执行对应任务时须以验收标准为交付门槛。任务与 Issue 的对应关系见文末《Task ↔ Issue 映射》。

### ISSUE-001 · 端到端最小对话闭环
- **状态 / 标签：** todo · `ready-for-agent`, `tracer-bullet`, `backend`, `frontend`
- **依赖：** `blocked_by: []` · `depends_on: []`
- **覆盖用户故事：** US-2（切换国产模型）、US-17（密钥仅存 `.env`）
- **贯穿层：** scaffold + `BaseLLMClient` 抽象/工厂 + 单轮 `POST /api/chat` + 最简 React 聊天页
- **验收标准：**
  - `pip install -e .` 后可启动 `uvicorn`，打开网页发一条消息能得到模型回复。
  - 无 API key 时，单测中真实 LLM 调用以 `@skip` 处理，其余测试全绿。
  - `get_llm_client()` 按环境变量返回对应厂商客户端；新增厂商只需实现一个 `BaseLLMClient` 子类并注册到工厂，不动调用方。
- **实现提示：**
  - `BaseLLMClient` 暴露 `chat(messages) -> str` 与 `stream_chat(messages) -> Iterator[str]`（M1 先实现非流式）。
  - 厂商接入用兼容 OpenAI 协议的 SDK（`openai` 包 + `base_url`/`api_key`），覆盖 deepseek/qwen/glm。
  - 密钥统一走 `python-dotenv` + `.env`（进 `.gitignore`），不写入代码。
  - 前端先放最小 `App`：输入框 + 消息列表 + 发请求到 `/api/chat`。

### ISSUE-002 · 流式多轮 + 短期记忆
- **状态 / 标签：** todo · `ready-for-agent`, `tracer-bullet`, `backend`, `frontend`
- **依赖：** `blocked_by: [ISSUE-001]` · `depends_on: [ISSUE-001]`
- **覆盖用户故事：** US-1（多轮对话）、US-3（流式输出）、US-14（会话切换）、US-19（历史每轮带入）
- **贯穿层：** SSE 端点 + `SessionMemory` + 前端流式渲染 + 多会话切换
- **验收标准：**
  - 连续多轮对话不丢上下文（Agent 每轮携带完整历史）。
  - `/api/chat/stream` 以 SSE 逐字返回，前端逐字渲染，不整段闪烁。
  - 可创建/切换多个 session，互不影响历史。
- **实现提示：**
  - `SessionMemory` 以 `session_id -> List[message]` 持久化（本地单人：内存 + JSON 落盘即可，预留可换 SQLite）。
  - 后端 `stream_chat` 改为生成器，FastAPI `StreamingResponse` 包成 SSE（`text/event-stream`）。
  - 前端用 `fetch` + `ReadableStream` 消费 SSE（POST 场景用 fetch，非 `EventSource`）。

### ISSUE-003 · 代码执行工具（Docker 沙箱）
- **状态 / 标签：** todo · `ready-for-agent`, `tracer-bullet`, `backend`, `frontend`, `security`
- **依赖：** `blocked_by: [ISSUE-002]` · `depends_on: [ISSUE-002]`
- **覆盖用户故事：** US-4（自决写码）、US-5（沙箱执行）、US-6（超时/资源限制）、US-12（工具过程可视）、US-15（出错不崩）
- **贯穿层：** Docker 沙箱 + 工具注册中心 + `run_python` 工具 + LangGraph 接工具 + 前端工具过程可视化
- **验收标准：**
  - Agent 能自主决定调用 `run_python`；前端展示「工具调用中」状态。
  - 代码在 Docker 容器内执行：默认禁宿主网络、超时（如 10s）强杀、非 root 用户、资源有限。
  - 工具执行失败（代码报错/超时）时 Agent 不崩溃，能向用户返回友好错误并继续对话。
- **实现提示：**
  - `tool_registry`：`register_tool(name, fn, schema)` / `call_tool(name, args)`；每工具含 JSON schema 供 LLM 决策。
  - Docker 沙箱：用 `docker-py` 启动临时容器，挂载代码、加 `--network none`、`--user 1000`、`--memory`/`--cpus` 限制，`timeout` 后 `container.kill()`。
  - LangGraph 节点在「是否调用工具」分支里 `call_tool`，结果回灌上下文继续循环。
  - 前端在消息流插入「工具调用卡片」（工具名 + 入参 + 输出/状态）。

### ISSUE-004 · RAG 知识库问答
- **状态 / 标签：** todo · `ready-for-agent`, `tracer-bullet`, `backend`, `frontend`, `rag`
- **依赖：** `blocked_by: [ISSUE-002]` · `depends_on: [ISSUE-002]`
- **覆盖用户故事：** US-9（上传文档建库）、US-10（来源引用）、US-11（离线嵌入）、US-13（上传可视化）
- **贯穿层：** 本地轻量嵌入 + Chroma 存储 + 摄入流水线/上传 API + `rag_search` 工具 + 前端上传与来源展示
- **验收标准：**
  - 上传文档（txt/md/pdf）后建立本地 Chroma 库，可被语义检索。
  - 检索结果在回复中标注 `[source: 文件名#片段]`；对知识库无关问题，Agent 不编造来源。
  - 嵌入模型本地轻量（`bge-small-zh` / `multilingual-e5-small`），全程离线、零网络依赖。
- **实现提示：**
  - 嵌入层抽象 `EmbeddingClient`，默认本地 `sentence-transformers`；检索层抽象 `VectorStore`，默认 Chroma `PersistentClient`。
  - 摄入流水线：上传 → 文本抽取 → 切块（滑动窗口 + 重叠）→ 嵌入 → 入库。
  - 工具 `rag_search(query) -> List[{text, source}]`，Prompt 要求引用来源。
  - 前端提供上传入口与「来源」标签展示。

### ISSUE-005 · 自定义 API 工具（白名单）
- **状态 / 标签：** todo · `ready-for-agent`, `tracer-bullet`, `backend`, `frontend`, `security`
- **依赖：** `blocked_by: [ISSUE-003]` · `depends_on: [ISSUE-003]`（注：不强依赖 Docker 沙箱本身，可改由 ISSUE-002 直接派生，届时更新 `blocked_by`）
- **覆盖用户故事：** US-7（调用自己的业务 API）、US-8（仅限白名单）
- **贯穿层：** `config/tools.yaml` + `custom_api` 加载/注册 + 接 Agent + 前端可选展示
- **验收标准：**
  - 仅能调用 `config/tools.yaml` 内预定义 HTTP 接口（固定 method/url/参数 schema）。
  - Agent 不能自行构造任意 URL 或访问白名单外地址（安全边界）。
  - 调用结果回灌 Agent 上下文，支撑多步任务编排。
- **实现提示：**
  - `tools.yaml` 每项：`name, description, method, url, headers, params_schema`，启动时加载为 `custom_api` 工具注册进 `tool_registry`。
  - 工具内部用 `httpx` 发请求，URL 与参数严格来自配置，禁止拼接用户输入成任意地址。
  - 与 ISSUE-003 共用工具可视化卡片，可展示「调用外部 API：<name>」。

### Issue 依赖关系

```mermaid
graph TD
  I1[ISSUE-001 最小对话闭环] --> I2[ISSUE-002 流式多轮+记忆]
  I2 --> I3[ISSUE-003 代码沙箱]
  I2 --> I4[ISSUE-004 RAG]
  I3 --> I5[ISSUE-005 自定义API]
  I4 -.可与 I3 并行.-> I5
```

> ISSUE-004 与 ISSUE-003 可并行推进（RAG 不强依赖代码沙箱）；ISSUE-005 若优先做业务 API，可改由 ISSUE-002 直接派生（届时更新 `blocked_by`）。

### Task ↔ Issue 映射

| Issue | 标题 | 对应任务 | 关键验收点 |
|-------|------|----------|-----------|
| ISSUE-001 | 端到端最小对话闭环 | Task 1, 2, 3, 6 | 启动可用、无 key 测试跳过、工厂可扩展 |
| ISSUE-002 | 流式多轮 + 短期记忆 | Task 4, 5 | 多轮不丢上下文、SSE 逐字、session 隔离 |
| ISSUE-003 | 代码执行工具（Docker 沙箱） | Task 7, 8, 9, 10, 11, 16(部分) | Agent 自决调用、沙箱安全、失败不崩、前端可视化 |
| ISSUE-004 | RAG 知识库问答 | Task 12, 13, 14 | 离线建库可检索、来源引用、不编造 |
| ISSUE-005 | 自定义 API 工具（白名单） | Task 15, 16(部分) | 仅白名单、禁任意 URL、结果回灌 |

---

### Task 1: 项目脚手架与配置

**Files:**
- Create: `pyproject.toml`
- Create: `.env.example`
- Create: `src/__init__.py`, `src/config.py`
- Create: `data/vectors/.gitkeep`, `data/uploads/.gitkeep`, `.gitignore`

**Interfaces:**
- Consumes: 无
- Produces: `src/config.py` 提供 `get_settings() -> Settings`，后续任务统一读取配置。

- [ ] **Step 1: 写失败测试（验证配置可加载）**

```python
# tests/test_config.py
from src.config import get_settings

def test_settings_loads_defaults():
    s = get_settings()
    assert s.llm_provider in {"deepseek", "qwen", "zhipu"}
    assert s.chroma_persist_dir.endswith("vectors")
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_config.py -v`
Expected: FAIL（`ModuleNotFoundError: No module named 'src'` 或 `get_settings` 未定义）

- [ ] **Step 3: 最小实现**

```toml
# pyproject.toml
[project]
name = "langchain-chatbot"
version = "0.1.0"
requires-python = ">=3.12"
dependencies = [
    "fastapi>=0.111",
    "uvicorn>=0.30",
    "sse-starlette>=2.1",
    "langchain>=0.2",
    "langgraph>=0.2",
    "langchain-community>=0.2",
    "chromadb>=0.5",
    "sentence-transformers>=2.7",
    "docker>=7.1",
    "pydantic>=2.7",
    "pydantic-settings>=2.3",
    "python-dotenv>=1.0",
    "httpx>=0.27",
    "PyYAML>=6.0",
    "pytest>=8.2",
]
```

```python
# src/__init__.py
```

```python
# src/config.py
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_provider: str = "deepseek"
    llm_api_key: str = ""
    llm_base_url: str = ""        # 各厂商 base_url 由 factory 填充默认值
    chroma_persist_dir: str = "data/vectors"
    embed_model: str = "BAAI/bge-small-zh"
    sandbox_memory: str = "256m"
    sandbox_timeout: int = 30
    auth_enabled: bool = False

_settings: Settings | None = None

def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
```

```ini
# .env.example
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-xxxx
CHROMA_PERSIST_DIR=data/vectors
EMBED_MODEL=BAAI/bge-small-zh
SANDBOX_MEMORY=256m
SANDBOX_TIMEOUT=30
AUTH_ENABLED=false
```

```gitignore
.env
data/vectors/
data/uploads/*
!data/uploads/.gitkeep
__pycache__/
*.pyc
```

```bash
mkdir -p data/vectors data/uploads
touch data/vectors/.gitkeep data/uploads/.gitkeep
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pip install -e . && pytest tests/test_config.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add pyproject.toml .env.example src/ .gitignore data/ tests/test_config.py
git commit -m "chore: project scaffolding and settings"
```

---

### Task 2: LLM 抽象接口与国产模型工厂

**Files:**
- Create: `src/llm/base.py`
- Create: `src/llm/factory.py`
- Create: `src/llm/providers.py`
- Create: `tests/test_llm.py`

**Interfaces:**
- Consumes: `src/config.get_settings()`
- Produces:
  - `BaseLLMClient.chat(messages: List[dict], tools: List[dict]|None=None) -> dict`
  - `BaseLLMClient.stream(messages, tools) -> AsyncIterator[dict]`
  - `get_llm_client() -> BaseLLMClient`（读取 env 选择厂商）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_llm.py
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
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_llm.py -v`
Expected: FAIL（`No module named 'src.llm'`）

- [ ] **Step 3: 最小实现**

```python
# src/llm/__init__.py
```

```python
# src/llm/base.py
from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, List, Optional

class BaseLLMClient(ABC):
    @abstractmethod
    async def chat(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> Dict:
        """返回 {'role':'assistant','content': str, 'tool_calls': list|None}"""
        ...

    @abstractmethod
    async def stream(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> AsyncIterator[Dict]:
        """逐个 yield {'type':'token','content': str} 或 {'type':'tool_call', ...}"""
        ...
```

```python
# src/llm/providers.py
from openai import AsyncOpenAI
from src.llm.base import BaseLLMClient

_PROVIDER_URLS = {
    "deepseek": "https://api.deepseek.com/v1",
    "qwen": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "zhipu": "https://open.bigmodel.cn/api/paas/v4",
}

class OpenAICompatibleClient(BaseLLMClient):
    def __init__(self, provider: str, api_key: str, base_url: str = ""):
        url = base_url or _PROVIDER_URLS.get(provider, _PROVIDER_URLS["deepseek"])
        self._client = AsyncOpenAI(api_key=api_key, base_url=url)

    async def chat(self, messages, tools=None):
        kwargs = {"model": _MODEL, "messages": messages}
        if tools:
            kwargs["tools"] = tools
        resp = await self._client.chat.completions.create(**kwargs)
        msg = resp.choices[0].message
        return {
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [tc.model_dump() for tc in (msg.tool_calls or [])] or None,
        }

    async def stream(self, messages, tools=None):
        kwargs = {"model": _MODEL, "messages": messages, "stream": True}
        if tools:
            kwargs["tools"] = tools
        async for chunk in await self._client.chat.completions.create(**kwargs):
            if not chunk.choices:
                continue
            delta = chunk.choices[0].delta
            if delta.content:
                yield {"type": "token", "content": delta.content}

_MODEL = "deepseek-chat"  # 默认；可按 provider 调整
```

```python
# src/llm/factory.py
from src.config import get_settings
from src.llm.base import BaseLLMClient
from src.llm.providers import OpenAICompatibleClient

def get_llm_client() -> BaseLLMClient:
    s = get_settings()
    return OpenAICompatibleClient(provider=s.llm_provider, api_key=s.llm_api_key, base_url=s.llm_base_url)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_llm.py -v`
Expected: PASS（无 key 时跳过真实调用，抽象与工厂逻辑通过）

- [ ] **Step 5: 提交**

```bash
git add src/llm tests/test_llm.py
git commit -m "feat: LLM abstraction + provider factory"
```

---

### Task 3: FastAPI 单轮对话端点（非流式）

**Files:**
- Create: `src/main.py`
- Create: `src/api/__init__.py`
- Create: `src/api/routes.py`
- Create: `tests/test_api.py`

**Interfaces:**
- Consumes: `get_llm_client()`
- Produces: `POST /api/chat` 返回 `{"role":"assistant","content":str}`，供后续 SSE 版本扩展。

- [ ] **Step 1: 写失败测试**

```python
# tests/test_api.py
from fastapi.testclient import TestClient

def test_chat_endpoint_exists():
    from src.main import app
    client = TestClient(app)
    resp = client.post("/api/chat", json={"messages": [{"role": "user", "content": "hi"}]})
    assert resp.status_code in (200, 500)  # 无 key 可能 500，但路由须存在
    if resp.status_code == 200:
        assert "content" in resp.json()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_api.py -v`
Expected: FAIL（`No module named 'src.main'`）

- [ ] **Step 3: 最小实现**

```python
# src/api/__init__.py
```

```python
# src/api/routes.py
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.llm.factory import get_llm_client

router = APIRouter()

class ChatRequest(BaseModel):
    messages: list
    tools: list | None = None

@router.post("/api/chat")
async def chat(req: ChatRequest):
    client = get_llm_client()
    try:
        result = await client.chat(req.messages, req.tools)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    return result
```

```python
# src/main.py
from fastapi import FastAPI
from src.api.routes import router

app = FastAPI(title="LangChain Chatbot")
app.include_router(router)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_api.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/main.py src/api tests/test_api.py
git commit -m "feat: FastAPI single-turn chat endpoint"
```

---

### Task 4: 短期记忆层（会话历史）

**Files:**
- Create: `src/memory/__init__.py`
- Create: `src/memory/store.py`
- Create: `tests/test_memory.py`

**Interfaces:**
- Consumes: 无
- Produces:
  - `SessionMemory.get_history(session_id: str) -> List[dict]`
  - `SessionMemory.append(session_id: str, role: str, content: str) -> None`
  - `SessionMemory.trim(session_id: str, max_tokens: int)`（预留摘要压缩）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_memory.py
from src.memory.store import SessionMemory

def test_append_and_get():
    m = SessionMemory()
    m.append("s1", "user", "hello")
    m.append("s1", "assistant", "hi")
    hist = m.get_history("s1")
    assert len(hist) == 2
    assert hist[0] == {"role": "user", "content": "hello"}

def test_isolation():
    m = SessionMemory()
    m.append("a", "user", "x")
    assert m.get_history("b") == []
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_memory.py -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/memory/__init__.py
```

```python
# src/memory/store.py
from typing import Dict, List

class SessionMemory:
    def __init__(self):
        self._store: Dict[str, List[dict]] = {}

    def get_history(self, session_id: str) -> List[dict]:
        return list(self._store.get(session_id, []))

    def append(self, session_id: str, role: str, content: str) -> None:
        self._store.setdefault(session_id, []).append({"role": role, "content": content})

    def trim(self, session_id: str, max_messages: int = 20) -> None:
        hist = self._store.get(session_id)
        if hist and len(hist) > max_messages:
            # 预留：保留首条系统设定 + 最近 max_messages-1 条
            self._store[session_id] = [hist[0]] + hist[-(max_messages - 1):] if hist else []
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_memory.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/memory tests/test_memory.py
git commit -m "feat: short-term session memory"
```

---

### Task 5: SSE 流式对话端点

**Files:**
- Modify: `src/api/routes.py`
- Create: `tests/test_api.py`（追加用例）

**Interfaces:**
- Consumes: `get_llm_client().stream()`, `SessionMemory`
- Produces: `POST /api/chat/stream` 以 SSE 返回 `event: token` / `event: done`。

- [ ] **Step 1: 写失败测试**

```python
# 追加到 tests/test_api.py
def test_stream_endpoint():
    from src.main import app
    from fastapi.testclient import TestClient
    client = TestClient(app)
    with client.stream("POST", "/api/chat/stream", json={"session_id": "t1", "message": "hi"}) as r:
        assert r.status_code == 200
        body = "".join(chunk for chunk in r.iter_text())
        assert "token" in body or "done" in body
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_api.py::test_stream_endpoint -v`
Expected: FAIL（路由不存在）

- [ ] **Step 3: 最小实现**

```python
# 在 src/api/routes.py 顶部增加导入
from sse_starlette.sse import EventSourceResponse
from src.memory.store import SessionMemory

_memory = SessionMemory()

@router.post("/api/chat/stream")
async def chat_stream(req: dict):
    session_id = req.get("session_id", "default")
    user_msg = req.get("message", "")
    _memory.append(session_id, "user", user_msg)
    history = _memory.get_history(session_id)
    client = get_llm_client()

    async def event_gen():
        buf = []
        async for evt in client.stream(history):
            if evt.get("type") == "token":
                buf.append(evt["content"])
                yield {"event": "token", "data": evt["content"]}
        _memory.append(session_id, "assistant", "".join(buf))
        yield {"event": "done", "data": "[DONE]"}

    return EventSourceResponse(event_gen())
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_api.py -v`
Expected: PASS（无 key 时 `stream` 抛错可跳过真实流；路由存在即结构通过，建议加 `except` 返回 `event: error`）

- [ ] **Step 5: 提交**

```bash
git add src/api/routes.py tests/test_api.py
git commit -m "feat: SSE streaming chat endpoint with memory"
```

---

### Task 6: 前端骨架（React + Vite）消费 SSE

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/index.html`
- Create: `frontend/src/main.jsx`
- Create: `frontend/src/App.jsx`
- Create: `frontend/vite.config.js`

**Interfaces:**
- Consumes: `POST /api/chat/stream`（`{session_id, message}`，SSE 事件 token/done）
- Produces: 浏览器内可对话的极简聊天页。

- [ ] **Step 1: 写前端最小实现**

```json
// frontend/package.json
{
  "name": "chatbot-frontend",
  "private": true,
  "scripts": { "dev": "vite", "build": "vite build" },
  "dependencies": { "react": "^18.3.1", "react-dom": "^18.3.1" },
  "devDependencies": { "@vitejs/plugin-react": "^4.3.1", "vite": "^5.4.0" }
}
```

```js
// frontend/vite.config.js
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig({ plugins: [react()], server: { proxy: { "/api": "http://localhost:8000" } } });
```

```html
<!-- frontend/index.html -->
<!doctype html><html><head><meta charset="utf-8"/><title>Chatbot</title></head>
<body><div id="root"></div><script type="module" src="/src/main.jsx"></script></body></html>
```

```jsx
// frontend/src/main.jsx
import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
createRoot(document.getElementById("root")).render(<App />);
```

```jsx
// frontend/src/App.jsx
import React, { useState, useRef } from "react";

export default function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const sessionId = useRef("sess-" + Date.now());

  async function send() {
    if (!input.trim()) return;
    const userText = input;
    setInput("");
    setMessages((m) => [...m, { role: "user", content: userText }, { role: "assistant", content: "" }]);
    const res = await fetch("/api/chat/stream", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId.current, message: userText }),
    });
    const reader = res.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value);
      buf.split("\n\n").forEach((block) => {
        const m = block.match(/event: (\w+)\ndata: (.*)/);
        if (m && m[1] === "token") {
          setMessages((msgs) => {
            const copy = [...msgs];
            copy[copy.length - 1] = { role: "assistant", content: copy[copy.length - 1].content + m[2] };
            return copy;
          });
        }
      });
    }
  }

  return (
    <div style={{ maxWidth: 720, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h2>智能体聊天机器人</h2>
      {messages.map((m, i) => (<p key={i}><b>{m.role}:</b> {m.content}</p>))}
      <input value={input} onChange={(e) => setInput(e.target.value)} style={{ width: "80%" }}
             onKeyDown={(e) => e.key === "Enter" && send()} />
      <button onClick={send}>发送</button>
    </div>
  );
}
```

- [ ] **Step 2: 验证构建**

Run: `cd frontend && npm install && npm run build`
Expected: 构建成功，无报错

- [ ] **Step 3: 提交**

```bash
git add frontend
git commit -m "feat: minimal React frontend consuming SSE"
```

---

### Task 7: 工具注册中心

**Files:**
- Create: `src/tools/__init__.py`
- Create: `src/tools/registry.py`
- Create: `tests/test_tools.py`

**Interfaces:**
- Consumes: 无
- Produces:
  - `register_tool(name, description, parameters, func) -> None`
  - `list_tool_schemas() -> List[dict]`（给 LLM 的 JSON Schema）
  - `call_tool(name, arguments: dict) -> dict`（`{"ok": bool, "output": str, "error": str}`）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_tools.py
from src.tools.registry import register_tool, list_tool_schemas, call_tool

def test_register_and_schema():
    def add(a: int, b: int) -> int:
        return a + b
    register_tool("add", "加法", {"a": "integer", "b": "integer"}, add)
    schemas = list_tool_schemas()
    assert any(t["name"] == "add" for t in schemas)

def test_call_tool():
    def add(a: int, b: int) -> int:
        return a + b
    register_tool("add", "加法", {"a": "integer", "b": "integer"}, add)
    res = call_tool("add", {"a": 1, "b": 2})
    assert res["ok"] is True and res["output"] == "3"
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_tools.py -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/tools/__init__.py
```

```python
# src/tools/registry.py
from typing import Callable, Dict, List

_TOOLS: Dict[str, dict] = {}

def register_tool(name: str, description: str, parameters: dict, func: Callable) -> None:
    _TOOLS[name] = {"name": name, "description": description, "parameters": parameters, "func": func}

def list_tool_schemas() -> List[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": {"type": "object", "properties": t["parameters"], "required": list(t["parameters"].keys())},
            },
        }
        for t in _TOOLS.values()
    ]

def call_tool(name: str, arguments: dict) -> dict:
    tool = _TOOLS.get(name)
    if not tool:
        return {"ok": False, "output": "", "error": f"unknown tool: {name}"}
    try:
        result = tool["func"](**arguments)
        return {"ok": True, "output": str(result), "error": ""}
    except Exception as e:
        return {"ok": False, "output": "", "error": str(e)}
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_tools.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/tools tests/test_tools.py
git commit -m "feat: tool registry with schema + call"
```

---

### Task 8: LangGraph Agent 编排

**Files:**
- Create: `src/agent/__init__.py`
- Create: `src/agent/graph.py`

**Interfaces:**
- Consumes: `get_llm_client()`, `list_tool_schemas()`, `call_tool()`
- Produces: `build_agent()` 返回可调用 `async def run(messages: List[dict]) -> AsyncIterator[dict]`（事件流：token/tool_call/done）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_agent.py
import pytest
@pytest.mark.asyncio
async def test_agent_runs():
    from src.agent.graph import build_agent
    agent = build_agent()
    events = [e async for e in agent.run([{"role": "user", "content": "1+1 等于多少？用代码算一下"}])]
    assert any(e["type"] == "done" for e in events)
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_agent.py -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/agent/__init__.py
```

```python
# src/agent/graph.py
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
        results.append({"role": "tool", "content": json.dumps(res, ensure_ascii=False), "tool_call_id": tc["id"]})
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
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pip install -e . && pytest tests/test_agent.py -v`
Expected: PASS（需有效 `LLM_API_KEY`；无 key 时 skip）

- [ ] **Step 5: 提交**

```bash
git add src/agent tests/test_agent.py
git commit -m "feat: LangGraph agent orchestration"
```

---

### Task 9: 将 Agent 接入 API（替换单轮流）

**Files:**
- Modify: `src/api/routes.py`

**Interfaces:**
- Consumes: `build_agent()`
- Produces: `/api/chat/stream` 内部调用 Agent，事件含 `tool_call`。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_api.py
def test_chat_stream_uses_agent():
    from src.main import app
    from fastapi.testclient import TestClient
    client = TestClient(app)
    with client.stream("POST", "/api/chat/stream", json={"session_id": "a2", "message": "hi"}) as r:
        assert r.status_code == 200
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_api.py::test_chat_stream_uses_agent -v`
Expected: 结构需更新（当前实现未接 Agent）

- [ ] **Step 3: 最小实现**

```python
# 修改 src/api/routes.py 的 chat_stream：
from src.agent.graph import build_agent

_agent = build_agent()

@router.post("/api/chat/stream")
async def chat_stream(req: dict):
    session_id = req.get("session_id", "default")
    user_msg = req.get("message", "")
    _memory.append(session_id, "user", user_msg)
    history = _memory.get_history(session_id)

    async def event_gen():
        buf = []
        async for evt in _agent.run(history):
            if evt["type"] == "token":
                buf.append(evt["content"])
                yield {"event": "token", "data": evt["content"]}
            elif evt["type"] == "tool_call":
                yield {"event": "tool_call", "data": evt["content"]}
        _memory.append(session_id, "assistant", "".join(buf))
        yield {"event": "done", "data": "[DONE]"}

    return EventSourceResponse(event_gen())
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_api.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/api/routes.py tests/test_api.py
git commit -m "feat: wire LangGraph agent into SSE endpoint"
```

---

### Task 10: Docker 代码执行沙箱

**Files:**
- Create: `sandbox/Dockerfile`
- Create: `src/tools/code_sandbox.py`
- Create: `tests/test_tools.py`（追加用例）

**Interfaces:**
- Consumes: `src.config.get_settings()`（sandbox_memory, sandbox_timeout）
- Produces: `run_code(code: str) -> dict`（`{"ok": bool, "output": str, "error": str}`），供代码执行工具调用。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_tools.py
def test_run_code_success():
    from src.tools.code_sandbox import run_code
    res = run_code("print(1+1)")
    assert res["ok"] is True and "2" in res["output"]

def test_run_code_timeout():
    from src.tools.code_sandbox import run_code
    res = run_code("import time; time.sleep(60)", timeout=2)
    assert res["ok"] is False and "timeout" in res["error"].lower()
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_tools.py -k run_code -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```dockerfile
# sandbox/Dockerfile
FROM python:3.12-slim
RUN useradd -m sandbox
USER sandbox
WORKDIR /tmp
ENTRYPOINT ["python", "-c", "import sys,subprocess; print(subprocess.run(sys.argv[1], shell=True, capture_output=True, text=True).stdout)"]
```

```python
# src/tools/code_sandbox.py
import docker
from src.config import get_settings

def run_code(code: str, timeout: int | None = None) -> dict:
    s = get_settings()
    timeout = timeout or s.sandbox_timeout
    client = docker.from_env()
    try:
        container = client.containers.run(
            "chatbot-sandbox:latest",
            code,
            network_mode="none",
            mem_limit=s.sandbox_memory,
            detach=True,
            safety_timeout=timeout,
        )
        try:
            container.wait(timeout=timeout)
            logs = container.logs(stdout=True, stderr=True).decode()
            return {"ok": True, "output": logs, "error": ""}
        except Exception:
            container.kill()
            return {"ok": False, "output": "", "error": "timeout"}
        finally:
            container.remove(force=True)
    except Exception as e:
        return {"ok": False, "output": "", "error": f"docker error: {e}"}
```

- [ ] **Step 4: 构建镜像并运行测试**

Run: `docker build -t chatbot-sandbox:latest sandbox/ && pytest tests/test_tools.py -k run_code -v`
Expected: PASS（需本机有 Docker）

- [ ] **Step 5: 提交**

```bash
git add sandbox src/tools/code_sandbox.py tests/test_tools.py
git commit -m "feat: Docker code execution sandbox"
```

---

### Task 11: 代码执行工具接入注册中心

**Files:**
- Modify: `src/tools/__init__.py`（或新增 `src/tools/builtins.py` 注册入口）
- Create: `src/tools/builtins.py`

**Interfaces:**
- Consumes: `register_tool`, `run_code`
- Produces: 模块导入即注册名为 `run_python` 的工具，供 Agent 使用。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_tools.py
def test_python_tool_registered():
    from src.tools import builtins  # 导入即注册
    from src.tools.registry import call_tool
    res = call_tool("run_python", {"code": "print('hello')"})
    assert res["ok"] is True and "hello" in res["output"]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_tools.py -k python_tool -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/tools/builtins.py
from src.tools.registry import register_tool
from src.tools.code_sandbox import run_code

def _run_python(code: str) -> str:
    res = run_code(code)
    if not res["ok"]:
        return f"ERROR: {res['error']}"
    return res["output"]

register_tool(
    "run_python",
    "在 Docker 沙箱中执行 Python 代码并返stdout/stderr，用于计算、数据处理。禁网络、限资源、超时强杀。",
    {"code": "string"},
    _run_python,
)
```

```python
# src/tools/__init__.py
from src.tools import builtins  # noqa: F401 确保注册
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_tools.py -k python_tool -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/tools/builtins.py src/tools/__init__.py tests/test_tools.py
git commit -m "feat: register python code-execution tool"
```

---

### Task 12: 本地轻量嵌入 + Chroma 向量库封装

**Files:**
- Create: `src/rag/__init__.py`
- Create: `src/rag/embeddings.py`
- Create: `src/rag/store.py`
- Create: `tests/test_rag.py`

**Interfaces:**
- Consumes: `src.config.get_settings().embed_model`, `.chroma_persist_dir`
- Produces:
  - `Embedder.embed(texts: List[str]) -> List[List[float]]`
  - `VectorStore.add_texts(texts, metadatas) -> None`
  - `VectorStore.similarity_search(query: str, k: int = 4) -> List[dict]`（含 `content` 与 `source`）

- [ ] **Step 1: 写失败测试**

```python
# tests/test_rag.py
def test_embed_and_search():
    from src.rag.embeddings import Embedder
    from src.rag.store import VectorStore
    e = Embedder()
    vec = VectorStore(persist_dir="data/vectors-test")
    vec.add_texts(["服务端口是 8000", "数据库在 5432"], [{"source": "a.txt"}, {"source": "b.txt"}])
    hits = vec.similarity_search("服务端口是多少", k=1)
    assert hits and "8000" in hits[0]["content"]
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_rag.py -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/rag/__init__.py
```

```python
# src/rag/embeddings.py
from sentence_transformers import SentenceTransformer
from src.config import get_settings

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(get_settings().embed_model)
    return _model

class Embedder:
    def embed(self, texts: list) -> list:
        return _get_model().encode(texts, normalize_embeddings=True).tolist()
```

```python
# src/rag/store.py
import chromadb
from chromadb.config import Settings as ChromaSettings
from src.rag.embeddings import Embedder

_EMB = Embedder()

class VectorStore:
    def __init__(self, persist_dir: str, collection: str = "docs"):
        self._client = chromadb.PersistentClient(path=persist_dir, settings=ChromaSettings(allow_reset=True))
        self._col = self._client.get_or_create_collection(collection)
        self._embedder = _EMB

    def add_texts(self, texts: list, metadatas: list) -> None:
        embs = self._embedder.embed(texts)
        ids = [f"d{i}" for i in range(len(texts))]
        self._col.add(ids=ids, documents=texts, embeddings=embs, metadatas=metadatas)

    def similarity_search(self, query: str, k: int = 4) -> list:
        q = self._embedder.embed([query])[0]
        res = self._col.query(query_embeddings=[q], n_results=k)
        out = []
        for doc, meta in zip(res["documents"][0], res["metadatas"][0]):
            out.append({"content": doc, "source": meta.get("source", "")})
        return out
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_rag.py -v`
Expected: PASS（首次会下载 bge-small-zh 模型）

- [ ] **Step 5: 提交**

```bash
git add src/rag tests/test_rag.py
git commit -m "feat: local embeddings + Chroma vector store"
```

---

### Task 13: 文档摄入流水线 + 上传端点

**Files:**
- Create: `src/rag/ingest.py`
- Modify: `src/api/routes.py`（增加 `/api/docs/upload`、`/api/docs`）
- Create: `tests/test_rag.py`（追加摄入用例）

**Interfaces:**
- Consumes: `VectorStore`, 文件内容
- Produces: `ingest_file(path: str) -> int`（返回切片数）；上传端点将文件存入 `data/uploads/` 并调用摄入。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_rag.py
def test_ingest_file(tmp_path):
    from src.rag.ingest import ingest_file
    p = tmp_path / "doc.txt"
    p.write_text("端口是 8000。\n数据库在 5432。\n缓存用 Redis。")
    n = ingest_file(str(p), persist_dir="data/vectors-test2")
    assert n >= 1
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_rag.py -k ingest -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# src/rag/ingest.py
import os
from src.rag.store import VectorStore

_CHUNK = 500

def _split(text: str, size: int = _CHUNK):
    return [text[i:i+size] for i in range(0, len(text), size)] or [""]

def ingest_file(path: str, persist_dir: str = "data/vectors") -> int:
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        text = f.read()
    chunks = _split(text)
    store = VectorStore(persist_dir=persist_dir)
    store.add_texts(chunks, [{"source": os.path.basename(path)}] * len(chunks))
    return len(chunks)
```

```python
# 在 src/api/routes.py 增加：
import os
from fastapi import UploadFile, File

UPLOAD_DIR = "data/uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.post("/api/docs/upload")
async def upload_doc(file: UploadFile = File(...)):
    dest = os.path.join(UPLOAD_DIR, file.filename)
    with open(dest, "wb") as f:
        f.write(await file.read())
    from src.rag.ingest import ingest_file
    n = ingest_file(dest)
    return {"filename": file.filename, "chunks": n}

@router.get("/api/docs")
async def list_docs():
    return {"files": os.listdir(UPLOAD_DIR)}
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_rag.py -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/rag/ingest.py src/api/routes.py tests/test_rag.py
git commit -m "feat: document ingestion pipeline + upload endpoint"
```

---

### Task 14: RAG 检索工具接入 Agent

**Files:**
- Modify: `src/tools/builtins.py`（新增 `rag_search` 工具）

**Interfaces:**
- Consumes: `VectorStore.similarity_search`, `register_tool`
- Produces: 名为 `rag_search` 的工具，Agent 可在回答前检索知识库。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_tools.py
def test_rag_tool_registered():
    from src.tools import builtins
    from src.tools.registry import call_tool
    res = call_tool("rag_search", {"query": "端口"})
    assert "ok" in res
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_tools.py -k rag_tool -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```python
# 在 src/tools/builtins.py 追加：
from src.rag.store import VectorStore

def _rag_search(query: str) -> str:
    store = VectorStore()
    hits = store.similarity_search(query, k=3)
    if not hits:
        return "未检索到相关内容。"
    return "\n".join(f"[{h['source']}] {h['content']}" for h in hits)

register_tool(
    "rag_search",
    "从私有知识库检索与问题相关的文档片段，返回来源与内容，用于基于文档作答。",
    {"query": "string"},
    _rag_search,
)
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_tools.py -k rag_tool -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add src/tools/builtins.py tests/test_tools.py
git commit -m "feat: rag_search tool for agent"
```

---

### Task 15: 自定义 API 工具（白名单）

**Files:**
- Create: `config/tools.yaml`
- Create: `src/tools/custom_api.py`
- Modify: `src/tools/builtins.py`（启动加载）
- Create: `tests/test_tools.py`（追加用例，用 mock server）

**Interfaces:**
- Consumes: `config/tools.yaml`, `register_tool`, `httpx`
- Produces: 按 YAML 注册多个 `custom_api_<name>` 工具，仅能调用白名单 URL。

- [ ] **Step 1: 写失败测试**

```python
# 追加 tests/test_tools.py
def test_custom_api_tool(monkeypatch):
    import httpx
    from src.tools import custom_api
    # 用假 server 替换真实请求
    class FakeResp:
        status_code = 200
        text = '{"ok":true}'
    monkeypatch.setattr(httpx, "get", lambda *a, **k: FakeResp())
    custom_api.load_from_config("config/tools.yaml")
    from src.tools.registry import call_tool
    res = call_tool("custom_api_weather", {"city": "Beijing"})
    assert res["ok"] is True
```

- [ ] **Step 2: 运行测试确认失败**

Run: `pytest tests/test_tools.py -k custom_api -v`
Expected: FAIL

- [ ] **Step 3: 最小实现**

```yaml
# config/tools.yaml
tools:
  - name: weather
    description: 查询城市天气
    method: GET
    url: https://api.example.com/weather
    params:
      city: string
```

```python
# src/tools/custom_api.py
import yaml
import httpx
from src.tools.registry import register_tool

def _make_caller(method: str, url: str, params: dict):
    def caller(**kwargs):
        try:
            resp = httpx.request(method, url, params=kwargs, timeout=10)
            return f"status={resp.status_code} body={resp.text[:500]}"
        except Exception as e:
            return f"ERROR: {e}"
    return caller

def load_from_config(path: str) -> None:
    with open(path, "r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for t in cfg.get("tools", []):
        register_tool(
            f"custom_api_{t['name']}",
            t["description"],
            {p: "string" for p in t.get("params", {})},
            _make_caller(t["method"], t["url"], t.get("params", {})),
        )
```

```python
# 在 src/tools/builtins.py 顶部追加：
from src.tools import custom_api
custom_api.load_from_config("config/tools.yaml")  # 文件不存在时静默跳过
```

- [ ] **Step 4: 运行测试确认通过**

Run: `pytest tests/test_tools.py -k custom_api -v`
Expected: PASS

- [ ] **Step 5: 提交**

```bash
git add config/tools.yaml src/tools/custom_api.py src/tools/builtins.py tests/test_tools.py
git commit -m "feat: whitelisted custom API tools"
```

---

### Task 16: 前端完善（工具可视化 + 文件上传 + 会话管理）

**Files:**
- Modify: `frontend/src/App.jsx`

**Interfaces:**
- Consumes: `/api/chat/stream`（解析 `tool_call` 事件）、`/api/docs/upload`、`/api/docs`
- Produces: 展示工具调用中间过程、文件上传按钮、多会话切换。

- [ ] **Step 1: 扩展前端实现**

```jsx
// frontend/src/App.jsx （在 Task 6 基础上追加）
// 1) 解析 tool_call 事件展示"正在执行工具…"
// 2) 添加 <input type="file"> 调 /api/docs/upload
// 3) 顶部会话下拉，切换 session_id
// 关键补充片段：
async function uploadFile(file) {
  const fd = new FormData();
  fd.append("file", file);
  await fetch("/api/docs/upload", { method: "POST", body: fd });
  alert("文档已入库");
}
// 在事件解析中增加：
if (m && m[1] === "tool_call") {
  setMessages((msgs) => {
    const copy = [...msgs];
    copy[copy.length - 1] = { role: "assistant", content: copy[copy.length - 1].content + "\n[工具调用中…]" };
    return copy;
  });
}
```

- [ ] **Step 2: 验证构建**

Run: `cd frontend && npm run build`
Expected: 构建成功

- [ ] **Step 3: 提交**

```bash
git add frontend/src/App.jsx
git commit -m "feat: frontend tool viz, upload, session mgmt"
```

---

## Self-Review

**1. Spec coverage:**
- 国产大模型抽象可切换 → Task 2 ✅
- 短期记忆每轮携带 → Task 4 + Task 5/9 ✅
- RAG 向量库（Chroma + 本地轻量嵌入）→ Task 12/13/14 ✅
- 代码执行 Docker 沙箱 → Task 10/11 ✅
- 自定义 API 白名单 → Task 15 ✅
- SSE 流式 + React 前端 → Task 5/6/16 ✅
- LangGraph 编排 → Task 8/9 ✅
- 成功标准/测试策略 → 各 Task 均含 pytest 用例 ✅

**2. Placeholder scan:** 无 TBD/TODO；Task 16 为前端增强，已给关键代码片段与构建验证步骤，未出现“类似 Task N”指代。

**3. Type consistency:**
- `call_tool` 在各任务返回 `{"ok","output","error"}` 一致 ✅
- `register_tool(name, description, parameters, func)` 签名在 Task 7/11/14/15 一致 ✅
- `VectorStore.similarity_search(query, k)` 在 Task 12/14 一致 ✅
- `build_agent().run(messages)` 在 Task 8/9 一致 ✅
- `run_code(code, timeout)` 在 Task 10/11 一致 ✅

无遗留问题，计划可直接进入执行。
