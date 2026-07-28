---
id: ISSUE-003
title: 代码执行工具（Docker 沙箱）
status: todo
labels: [ready-for-agent, tracer-bullet, backend, frontend, security]
blocked_by: [ISSUE-002]
depends_on: [ISSUE-002]
user_stories: [US-4, US-5, US-6, US-12, US-15]
---

## 贯穿层
Docker 沙箱 + 工具注册中心 + `run_python` 工具 + LangGraph 接工具 + 前端工具过程可视化

## 覆盖用户故事
- US-4 自决写码
- US-5 沙箱执行
- US-6 超时/资源限制
- US-12 工具调用过程可视
- US-15 出错不崩

## 验收标准
- Agent 能自主决定调用 `run_python` 工具；前端展示「工具调用中」状态。
- 代码在 Docker 容器内执行：默认禁宿主网络、超时（如 10s）强杀、非 root 用户、资源有限。
- 工具执行失败（代码报错/超时）时 Agent 不崩溃，能向用户返回友好错误并继续对话。

## 实现提示
- `tool_registry`：`register_tool(name, fn, schema)` / `call_tool(name, args)`；每个工具含 JSON schema 供 LLM 决策。
- Docker 沙箱：用 `docker-py` 启动临时容器，挂载代码、加 `--network none`、`--user 1000`、`--memory`/`--cpus` 限制，`timeout` 后 `container.kill()`。
- LangGraph 节点在「是否调用工具」分支里 `call_tool`，把结果回灌上下文继续循环。
- 前端在消息流中插入「工具调用卡片」（工具名 + 入参 + 输出/状态）。
