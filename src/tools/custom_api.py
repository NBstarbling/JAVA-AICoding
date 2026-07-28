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
