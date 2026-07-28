---
id: ISSUE-002
title: 流式多轮 + 短期记忆
status: todo
labels: [ready-for-agent, tracer-bullet, backend, frontend]
blocked_by: [ISSUE-001]
depends_on: [ISSUE-001]
user_stories: [US-1, US-3, US-14, US-19]
---

## 贯穿层
SSE 端点 + `SessionMemory` + 前端流式渲染 + 多会话切换

## 覆盖用户故事
- US-1 多轮对话
- US-3 流式输出
- US-14 会话切换
- US-19 对话历史每轮带入

## 验收标准
- 连续多轮对话不丢上下文（Agent 每轮携带完整历史）。
- `/api/chat/stream` 以 SSE 逐字返回，前端逐字渲染，不整段闪烁。
- 可创建/切换多个 session，互不影响历史。

## 实现提示
- `SessionMemory` 以 `session_id -> List[message]` 持久化（本地单人：内存 + JSON 落盘即可，预留可换 SQLite）。
- 后端 `stream_chat` 改为生成器，FastAPI `StreamingResponse` 包成 SSE（`text/event-stream`）。
- 前端用 `fetch` + `ReadableStream` 消费 SSE（POST 场景用 fetch，非 `EventSource`）。
