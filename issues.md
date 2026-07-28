# Issues — langchain-chatbot 垂直切片实施清单

> 本文件是 `设计文档.md`（spec）与 `plans/2026-07-27-chatbot-agent-plan.md`（横向 M0~M5）的**纵向补充视图**。
> 采用 tracer bullet（垂直切片）思路：每个 issue 都纵向贯穿所有层（后端 → 工具/RAG → API → 前端 → 测试），独立可抓取、可演示，而非按层横向推进。
> 用户故事编号对应 `PRD.md`。
>
> 状态说明：当前环境未配置 issue tracker，故先以本文件沉淀。配置 tracker 后，本清单可批量发布为带 `ready-for-agent` 标签的 issue，按依赖顺序排期。

---

## 依赖关系

```
① 端到端最小对话闭环
        │
        ▼
② 流式多轮 + 短期记忆
        │
        ├──────────────┬──────────────┐
        ▼              ▼              │
③ 代码执行工具     ④ RAG 知识库问答  │
   (Docker 沙箱)                       │
        │                             │
        ▼                             │
⑤ 自定义 API 工具 (白名单)  ◄─────────┘ (可选：也可由②直接派生，见下)
```

- `① → ②`：记忆与流式必须在单轮闭环跑通后再加。
- `② → {③, ④}`：代码执行与 RAG 均依赖已具备记忆/流式的 Agent 基座；③ 与 ④ 可并行。
- `③ → ⑤`：自定义 API 工具复用 ③ 的工具注册中心与 LangGraph 接入，故排在 ③ 之后。**（注：⑤ 不强依赖 Docker 沙箱本身，若优先做业务 API，也可由 ② 直接派生，视实现时排期灵活调整。）**

---

## ① 端到端最小对话闭环

- **依赖**：无（可立即开始）
- **贯穿层**：scaffold + `BaseLLMClient` 抽象/工厂 + 单轮 `POST /api/chat` + 最简 React 聊天页
- **覆盖用户故事**：#2 切换国产模型、#17 密钥仅存 `.env`
- **验收标准**：
  - `pip install -e .` 后可启动 `uvicorn`，打开网页发一条消息，能得到模型回复。
  - 无 API key 时，单测中真实 LLM 调用以 `@skip` 处理，其余测试全绿。
  - `get_llm_client()` 按环境变量（如 `LLM_PROVIDER=deepseek|qwen|glm`）返回对应厂商客户端；新增厂商只需实现一个 `BaseLLMClient` 子类并注册到工厂，不动调用方。
- **实现提示**：
  - `BaseLLMClient` 暴露 `chat(messages) -> str` 与 `stream_chat(messages) -> Iterator[str]`（M1 才用流式，此处先实现非流式）。
  - 厂商接入用兼容 OpenAI 协议的 SDK（`openai` 包 + `base_url`/`api_key` 配置），覆盖 deepseek/qwen/glm 三家。
  - 密钥读取统一走 `python-dotenv` + `.env`（`.env` 已进 `.gitignore`），不写入代码。
  - 前端先放一个最小 `App.tsx`：一个输入框 + 消息列表 + 发请求到 `/api/chat`。

---

## ② 流式多轮 + 短期记忆

- **依赖**：①
- **贯穿层**：SSE 端点 + `SessionMemory` + 前端流式渲染 + 多会话切换
- **覆盖用户故事**：#1 多轮对话、#3 流式输出、#14 会话切换、#19 对话历史每轮带入
- **验收标准**：
  - 连续多轮对话不丢上下文（Agent 每轮携带完整历史）。
  - `/api/chat/stream` 以 SSE 逐字返回，前端逐字渲染，不整段闪烁。
  - 可创建/切换多个 session，互不影响历史。
- **实现提示**：
  - `SessionMemory` 以 `session_id -> List[message]` 持久化（本地单人：用内存 + JSON 落盘即可，预留可换 SQLite）。
  - 后端 `stream_chat` 改为生成器，FastAPI `StreamingResponse` 包成 SSE（`text/event-stream`）。
  - 前端用 `fetch` + `ReadableStream` 消费 SSE，或轻量 `EventSource`（注意 POST 场景用 fetch）。

---

## ③ 代码执行工具（Docker 沙箱）

- **依赖**：②
- **贯穿层**：Docker 沙箱 + 工具注册中心 + `run_python` 工具 + LangGraph 接工具 + 前端工具过程可视化
- **覆盖用户故事**：#4 自决写码、#5 沙箱执行、#6 超时/资源限制、#12 工具调用过程可视、#15 出错不崩
- **验收标准**：
  - Agent 能自主决定调用 `run_python` 工具；前端展示「工具调用中」状态。
  - 代码在 Docker 容器内执行：默认禁宿主网络、超时（如 10s）强杀、非 root 用户、资源有限。
  - 工具执行失败（如代码报错/超时）时 Agent 不崩溃，能向用户返回友好错误并继续对话。
- **实现提示**：
  - `tool_registry`：`register_tool(name, fn, schema)` / `call_tool(name, args)`；每个工具含 JSON schema 供 LLM 决策。
  - Docker 沙箱：用 `docker-py` 启动临时容器，挂载代码、加 `--network none`、`--user 1000`、`--memory`/`--cpus` 限制，`timeout` 后 `container.kill()`。
  - LangGraph 节点在「是否调用工具」分支里 `call_tool`，把结果回灌上下文继续循环。
  - 前端在消息流中插入「工具调用卡片」（工具名 + 入参 + 输出/状态）。

---

## ④ RAG 知识库问答

- **依赖**：②（可与 ③ 并行）
- **贯穿层**：本地轻量嵌入 + Chroma 存储 + 摄入流水线/上传 API + `rag_search` 工具 + 前端上传与来源展示
- **覆盖用户故事**：#9 上传文档建库、#10 来源引用、#11 离线嵌入、#13 上传可视化
- **验收标准**：
  - 上传文档（txt/md/pdf）后建立本地 Chroma 库，可被语义检索。
  - 检索结果在回复中标注 `[source: 文件名#片段]`；对知识库无关的问题，Agent 不编造来源。
  - 嵌入模型本地轻量（`bge-small-zh` / `multilingual-e5-small`），全程离线、零网络依赖。
- **实现提示**：
  - 嵌入层抽象 `EmbeddingClient`，默认本地 `sentence-transformers` 模型；检索层抽象 `VectorStore`，默认 Chroma `PersistentClient`。
  - 摄入流水线：上传 → 文本抽取 → 切块（按 token/字符滑动窗口 + 重叠）→ 嵌入 → 入库。
  - 工具 `rag_search(query) -> List[{text, source}]`，Prompt 中要求引用来源。
  - 前端提供上传入口与「来源」标签展示。

---

## ⑤ 自定义 API 工具（白名单）

- **依赖**：③（复用工具注册中心；不强依赖沙箱，可由 ② 直接派生）
- **贯穿层**：`config/tools.yaml` + `custom_api` 加载/注册 + 接 Agent + 前端可选展示
- **覆盖用户故事**：#7 调用我自己的业务 API、#8 仅限白名单
- **验收标准**：
  - 仅能调用 `config/tools.yaml` 内预定义的 HTTP 接口（固定 method/url/参数 schema）。
  - Agent 不能自行构造任意 URL 或访问白名单外地址（安全边界）。
  - 调用结果回灌 Agent 上下文，支撑多步任务编排。
- **实现提示**：
  - `tools.yaml` 每项：`name, description, method, url, headers, params_schema`，启动时加载为 `custom_api` 工具注册进 `tool_registry`。
  - 工具内部用 `httpx` 发请求，URL 与参数严格来自配置，禁止拼接用户输入成任意地址。
  - 与 ③ 共用工具可视化卡片，可展示「调用外部 API：<name>」。

---

## 发布到 tracker 的待办

- [ ] 配置 issue tracker（`/setup-matt-pocock-skills`）。
- [ ] 将上述 5 个 issue 按依赖顺序发布，打 `ready-for-agent` 标签。
- [ ] ⑤ 的依赖若在实现时改为「由 ② 直接派生」，同步更新 tracker 中的 blocked-by 关系。
