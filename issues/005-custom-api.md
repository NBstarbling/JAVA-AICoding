---
id: ISSUE-005
title: 自定义 API 工具（白名单）
status: todo
labels: [ready-for-agent, tracer-bullet, backend, frontend, security]
blocked_by: [ISSUE-003]
depends_on: [ISSUE-003]
user_stories: [US-7, US-8]
---

> 注：本 issue 不强依赖 Docker 沙箱本身，复用 ISSUE-003 的工具注册中心与 LangGraph 接入。若优先做业务 API，也可改由 ISSUE-002 直接派生（届时更新 blocked_by）。

## 贯穿层
`config/tools.yaml` + `custom_api` 加载/注册 + 接 Agent + 前端可选展示

## 覆盖用户故事
- US-7 调用我自己的业务 API
- US-8 仅限白名单

## 验收标准
- 仅能调用 `config/tools.yaml` 内预定义的 HTTP 接口（固定 method/url/参数 schema）。
- Agent 不能自行构造任意 URL 或访问白名单外地址（安全边界）。
- 调用结果回灌 Agent 上下文，支撑多步任务编排。

## 实现提示
- `tools.yaml` 每项：`name, description, method, url, headers, params_schema`，启动时加载为 `custom_api` 工具注册进 `tool_registry`。
- 工具内部用 `httpx` 发请求，URL 与参数严格来自配置，禁止拼接用户输入成任意地址。
- 与 ISSUE-003 共用工具可视化卡片，可展示「调用外部 API：<name>」。
