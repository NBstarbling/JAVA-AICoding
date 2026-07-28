import React, { useState } from "react";

export default function App() {
  const [sessions, setSessions] = useState({});
  const [sessionId, setSessionId] = useState("sess-" + Date.now());
  const [input, setInput] = useState("");

  const messages = sessions[sessionId] || [];

  function setSessionMessages(id, updater) {
    setSessions((prev) => {
      const cur = prev[id] || [];
      const next = typeof updater === "function" ? updater(cur) : updater;
      return { ...prev, [id]: next };
    });
  }

  function newSession() {
    setSessionId("sess-" + Date.now());
    setInput("");
  }

  async function uploadFile(file) {
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    await fetch("/api/docs/upload", { method: "POST", body: fd });
    alert("文档已入库");
  }

  async function send() {
    if (!input.trim()) return;
    const userText = input;
    setInput("");
    setSessionMessages(sessionId, (m) => [
      ...m,
      { role: "user", content: userText },
      { role: "assistant", content: "", tool: false },
    ]);

    const res = await fetch("/api/chat/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: sessionId, message: userText }),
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
        if (!m) return;
        if (m[1] === "token") {
          setSessionMessages(sessionId, (msgs) => {
            const copy = [...msgs];
            const last = copy[copy.length - 1];
            copy[copy.length - 1] = { ...last, content: last.content + m[2] };
            return copy;
          });
        } else if (m[1] === "tool_call") {
          setSessionMessages(sessionId, (msgs) => {
            const copy = [...msgs];
            const last = copy[copy.length - 1];
            copy[copy.length - 1] = { ...last, tool: true, content: last.content + "\n[工具调用中…]" };
            return copy;
          });
        }
      });
    }
  }

  return (
    <div style={{ maxWidth: 820, margin: "40px auto", fontFamily: "sans-serif" }}>
      <h2>智能体聊天机器人</h2>
      <div style={{ marginBottom: 12, display: "flex", gap: 8, alignItems: "center" }}>
        <select value={sessionId} onChange={(e) => setSessionId(e.target.value)}>
          {Object.keys(sessions).map((id) => (
            <option key={id} value={id}>{id}</option>
          ))}
          <option value={sessionId}>{sessionId}</option>
        </select>
        <button onClick={newSession}>新建会话</button>
        <input type="file" onChange={(e) => uploadFile(e.target.files[0])} />
      </div>
      {messages.map((m, i) => (
        <p key={i}>
          <b>{m.role}:</b> {m.content}
          {m.tool && <span style={{ color: "#888" }}> ⚙</span>}
        </p>
      ))}
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        style={{ width: "80%" }}
        onKeyDown={(e) => e.key === "Enter" && send()}
      />
      <button onClick={send}>发送</button>
    </div>
  );
}
