---
id: ISSUE-001
title: 端到端最小对话闭环
status: todo
labels: [ready-for-agent, tracer-bullet, backend, frontend]
blocked_by: []
depends_on: []
user_stories: [US-2, US-17]
---

## 贯穿层
scaffold + `BaseLLMClient` 抽象/工厂 + 单轮 `POST /api/chat` + 最简 React 聊天页

## 覆盖用户故事
- US-2 切换国产模型
- US-17 密钥仅存 `.env`

## 验收标准
- `pip install -e .` 后可启动 `uvicorn`，打开网页发一条消息，能得到模型回复。
- 无 API key 时，单测中真实 LLM 调用以 `@skip` 处理，其余测试全绿。
- `get_llm_client()` 按环境变量（如 `LLM_PROVIDER=deepseek|qwen|glm`）返回对应厂商客户端；新增厂商只需实现一个 `BaseLLMClient` 子类并注册到工厂，不动调用方。

## 实现提示
- `BaseLLMClient` 暴露 `chat(messages) -> str` 与 `stream_chat(messages) -> Iterator[str]`（M1 才用流式，此处先实现非流式）。
- 厂商接入用兼容 OpenAI 协议的 SDK（`openai` 包 + `base_url`/`api_key` 配置），覆盖 deepseek/qwen/glm 三家。
- 密钥读取统一走 `python-dotenv` + `.env`（`.env` 进 `.gitignore`），不写入代码。
- 前端先放一个最小 `App.tsx`：输入框 + 消息列表 + 发请求到 `/api/chat`。
