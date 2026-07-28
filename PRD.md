# PRD：基于 LangChain + Python 的智能体聊天机器人

> 来源：由对话（grill-me 需求澄清 + brainstorming 评审 + writing-plans 实施拆解）综合而成
> 关联文档：`设计文档.md`（v0.2）、`plans/2026-07-27-chatbot-agent-plan.md`
> 状态：待发布至 issue tracker（当前环境未配置 tracker，先以文件沉淀）

---

## Problem Statement

作为个人开发者，我希望在本地拥有一个**真正能干活**的聊天助手，而不只是陪聊：它能基于我的私有文档作答、能自己写代码算数/处理数据、能调用我自己定义的业务接口。市面上的通用聊天产品要么无法安全接入我的本地代码执行，要么不方便挂我的私有知识库。我想要一个**本地单人、可控、可切换国产大模型、带工具调用与 RAG 的智能体**，并且我知道它每一步在干什么。

---

## Solution

构建一个以 **LangChain 生态（LangGraph 编排）** 为核心的智能体聊天机器人：

- **后端**：FastAPI 暴露 REST + SSE 接口；Agent 以 LangGraph 状态图循环「LLM 决策 → 工具调用 → 回灌」；LLM 接入层做国产大模型抽象，运行时可切换供应商。
- **工具**：内置两类——① 代码执行（强制 Docker 沙箱，禁网/限资源/超时强杀/非 root）；② 自定义 API（仅白名单内预定义接口）。
- **知识库**：上传文档经摄入流水线写入 Chroma 向量库，用本地轻量嵌入模型（`bge-small-zh`）离线推理；回答时检索片段并标注来源。
- **记忆**：每轮携带完整对话历史（短期记忆），保证 Agent 连贯决策；超窗口预留摘要压缩。
- **前端**：React/Vue 单页聊天界面，消费 SSE 逐字渲染，可视化工具调用中间过程，支持文件上传与多会话。
- **交付形态**：Web 界面 + HTTP API 双形态。

---

## User Stories

1. As a 个人用户, I want 用自然语言多轮对话, so that 我能连续追问而不必每次重复背景。
2. As a 个人用户, I want 切换不同国产大模型（DeepSeek / 通义 / 智谱）, so that 我能在对比或某家不可用时无缝换模型。
3. As a 个人用户, I want 看到回答逐字流式出现, so that 等待时不焦虑、交互更顺滑。
4. As a 个人用户, I want Agent 自己决定何时写代码算数, so that 我不用手动把计算交给它。
5. As a 个人用户, I want 让 Agent 在 Docker 沙箱里执行 Python, so that 我既能用代码能力又不怕它搞坏本机。
6. As a 个人用户, I want 沙箱代码执行有超时与资源限制, so that 一段死循环不会拖垮我的机器。
7. As a 个人用户, I want 让 Agent 调用我自己定义的业务 API, so that 它能查订单/发通知等真实操作。
8. As a 个人用户, I want 自定义 API 只能调白名单里的地址, so that Agent 不会乱造请求打到任意外网。
9. As a 个人用户, I want 上传 PDF/TXT/MD 文档建知识库, so that 助手能基于我的私有资料作答。
10. As a 个人用户, I want 问答时引用来源文档, so that 我能核对答案依据、防止胡编。
11. As a 个人用户, I want 检索用本地轻量嵌入模型离线跑, so that 不依赖外部网络、资料不出本机。
12. As a 个人用户, I want 前端能展开看工具调用过程, so that 我理解 Agent 每一步在做什么。
13. As a 个人用户, I want 在界面上传文档并看到入库结果, so that 我知道知识库更新成功。
14. As a 个人用户, I want 切换/新建多个会话, so that 不同话题互不干扰。
15. As a 个人用户, I want 即便工具执行出错对话也不崩, so that 一次失败不影响后续交流。
16. As a 个人用户, I want API Key 只存在 .env 不进代码与日志, so that 我的密钥不泄露。
17. As a 个人用户, I want 预留可插拔鉴权接口, so that 将来若要给人用我能补上登录。
18. As a 个人用户, I want 检索层与向量库是可替换的抽象, so that 将来规模上来能切 Qdrant/Milvus 而不改业务。
19. As a 个人用户, I want 对话历史每轮自动带入, so that Agent 决策连贯、不"失忆"。
20. As a 个人用户, I want 有自动化测试覆盖各模块, so that 我改动后不至于悄悄坏掉。

---

## Implementation Decisions

- **形态定位**：智能体（Agent），多步工具编排，非纯对话。采用 **LangGraph** 状态图（优于旧版 AgentExecutor），便于控制循环、中断与可观测。
- **LLM 接入抽象**：定义统一 `BaseLLMClient` 接口（`chat` / `stream`），各国产厂商以兼容 OpenAI 协议实现，由 `LLM_PROVIDER` + `LLM_API_KEY` 运行时注入选择，避免硬编码。
- **工具注册中心**：统一 `register_tool(name, description, parameters, func)` 与 `list_tool_schemas()` / `call_tool(name, arguments)`，工具结果统一结构 `{ok, output, error}`，错误不向 LLM 泄露内部细节。
- **代码执行安全**：**强制 Docker 沙箱**（即便本地单人也不省）——`--network none`、内存限制（`256m`）、超时（`30s`）强杀、非 root、一次性容器。无 Docker 时降级受限解释器（不默认）。
- **自定义 API 工具**：从 `config/tools.yaml` 加载白名单（name/method/url/params），注册为 `custom_api_<name>`，禁止 Agent 任意构造 URL。
- **RAG 检索层**：`VectorStore` 抽象，默认 **Chroma**（`PersistentClient` 本地落盘），可切 Qdrant/Milvus；嵌入默认**本地轻量 `bge-small-zh`**，离线、零网络依赖。
- **摄入流水线**：上传 → 文本提取 → 按 ~500 字切分 → 本地嵌入 → 写入向量库，记录 `source` 元数据用于溯源。
- **短期记忆**：`SessionMemory` 按 `session_id` 维护消息列表，每轮拼入请求；超长预留摘要压缩（保留系统设定 + 最近 N 条）。
- **流式协议**：SSE 事件 `token` / `tool_call` / `done`，前端用 `fetch + ReadableStream` 消费。
- **API 契约**：
  - `POST /api/chat`（非流式兜底）
  - `POST /api/chat/stream`（`{session_id, message}` → SSE）
  - `POST /api/docs/upload`（multipart 文件）
  - `GET /api/docs`（已入库列表）
  - `GET /api/sessions/{id}/history`
  - 预留 `AuthMiddleware`，当前本地单人放行。
- **前端**：React/Vite，开发期代理 `/api` 到 `localhost:8000`；消息流、工具调用可视化、文件上传、会话管理。
- **目录边界**：`llm/`（抽象+厂商）、`agent/`（编排）、`tools/`（注册+沙箱+自定义API）、`rag/`（嵌入+存储+摄入）、`memory/`、`api/`，各司其职、接口清晰。

---

## Testing Decisions

- **好测试的标准**：只测外部行为，不测实现细节（例如测 `call_tool` 的返回结构，而不是内部如何 dispatch）。
- **被测模块**：
  - LLM 接入层：mock 各厂商返回，验证抽象接口、重试/超时/错误处理（无 key 时 skip 真实调用）。
  - 工具层：沙箱跑已知代码片段，验证 stdout/stderr 捕获、超时强杀、网络隔离；自定义 API 用 mock server 验证白名单与参数拼装。
  - RAG 检索：注入已知文档，验证给定问句命中正确片段、top-k 与来源正确。
  - API 集成：用 FastAPI `TestClient` 跑 `/api/chat/stream` 等端点，验证 SSE 事件序列。
  - 端到端冒烟：一条完整多轮 + 工具调用的会话跑通。
- **测试先验（prior art）**：沿用项目内既有的 `tests/` 用例结构（每个任务一个 `test_*.py`，红-绿-提交节奏）；自定义 API 测试以 `monkeypatch` 替换 `httpx` 请求，避免依赖真实外网。

---

## Out of Scope

- 多用户 / 公网部署 / 完整用户体系（仅预留可插拔鉴权）。
- 长期记忆（跨会话持久化用户画像）。
- 语音、多模态输入。
- 本地大模型嵌入（`bge-large-zh` 等重模型）——本期用轻量模型。
- 托管嵌入 API（通义/DeepSeek embedding）——本期默认离线本地嵌入。
- Gradio/Streamlit 替代前端——本期保留 React/Vue。
- 复杂 rerank、混合检索等高级 RAG 优化（仅预留可选）。

---

## Further Notes

- 设计文档 `设计文档.md` v0.2 已含「成功标准/验收条件」与「测试策略」两节，本 PRD 的验收即对应其 §10。
- 实施拆解见 `plans/2026-07-27-chatbot-agent-plan.md`（16 个任务，TDD 步骤，覆盖 M0~M5）。
- 推荐执行方式：**Subagent-Driven**（每任务派子代理 + 两阶段评审），执行完后必须走 **verification-before-completion**（全量 pytest + 逐条核对 §10 验收）再宣称完成。
- 待办：接入 issue tracker 后，本 PRD 需打 `ready-for-agent` triage 标签并发布。
