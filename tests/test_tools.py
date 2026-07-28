import pytest
from src.tools.registry import register_tool, list_tool_schemas, call_tool


def _docker_available() -> bool:
    try:
        import docker
        c = docker.from_env()
        c.ping()
        c.images.get("chatbot-sandbox:latest")
        return True
    except Exception:
        return False


def test_run_code_success():
    if not _docker_available():
        pytest.skip("docker daemon or chatbot-sandbox image unavailable")
    from src.tools.code_sandbox import run_code
    res = run_code("print(1+1)")
    assert res["ok"] is True and "2" in res["output"]


def test_run_code_timeout():
    if not _docker_available():
        pytest.skip("docker daemon or chatbot-sandbox image unavailable")
    from src.tools.code_sandbox import run_code
    res = run_code("import time; time.sleep(60)", timeout=2)
    assert res["ok"] is False and "timeout" in res["error"].lower()


def test_python_tool_registered():
    if not _docker_available():
        pytest.skip("docker daemon or chatbot-sandbox image unavailable")
    from src.tools import builtins  # 导入即注册
    from src.tools.registry import call_tool
    res = call_tool("run_python", {"code": "print('hello')"})
    assert res["ok"] is True and "hello" in res["output"]


def test_custom_api_tool(monkeypatch):
    import httpx
    from src.tools import custom_api

    class FakeResp:
        status_code = 200
        text = '{"ok":true}'

    monkeypatch.setattr(httpx, "request", lambda *a, **k: FakeResp())
    custom_api.load_from_config("config/tools.yaml")
    from src.tools.registry import call_tool
    res = call_tool("custom_api_weather", {"city": "Beijing"})
    assert res["ok"] is True


def test_rag_tool_registered():
    from src.tools import builtins
    from src.tools.registry import call_tool
    res = call_tool("rag_search", {"query": "端口"})
    assert "ok" in res


def test_register_and_schema():
    def add(a: int, b: int) -> int:
        return a + b
    register_tool("add", "加法", {"a": "integer", "b": "integer"}, add)
    schemas = list_tool_schemas()
    assert any(t["function"]["name"] == "add" for t in schemas)


def test_call_tool():
    def add(a: int, b: int) -> int:
        return a + b
    register_tool("add", "加法", {"a": "integer", "b": "integer"}, add)
    res = call_tool("add", {"a": 1, "b": 2})
    assert res["ok"] is True and res["output"] == "3"
