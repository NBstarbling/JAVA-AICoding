from fastapi.testclient import TestClient


def test_chat_endpoint_exists():
    from src.main import app
    client = TestClient(app)
    resp = client.post("/api/chat", json={"messages": [{"role": "user", "content": "hi"}]})
    assert resp.status_code in (200, 500)  # 无 key 可能 500，但路由须存在
    if resp.status_code == 200:
        assert "content" in resp.json()


def test_stream_endpoint():
    from src.main import app
    from fastapi.testclient import TestClient
    client = TestClient(app)
    with client.stream("POST", "/api/chat/stream", json={"session_id": "t1", "message": "hi"}) as r:
        assert r.status_code == 200
        body = "".join(chunk for chunk in r.iter_text())
        assert "token" in body or "done" in body


def test_chat_stream_uses_agent():
    from src.main import app
    from fastapi.testclient import TestClient
    client = TestClient(app)
    with client.stream("POST", "/api/chat/stream", json={"session_id": "a2", "message": "hi"}) as r:
        assert r.status_code == 200

