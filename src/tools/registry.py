from typing import Callable, Dict, List


_TOOLS: Dict[str, dict] = {}


def register_tool(name: str, description: str, parameters: dict, func: Callable) -> None:
    _TOOLS[name] = {"name": name, "description": description, "parameters": parameters, "func": func}


def list_tool_schemas() -> List[dict]:
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": {
                    "type": "object",
                    "properties": t["parameters"],
                    "required": list(t["parameters"].keys()),
                },
            },
        }
        for t in _TOOLS.values()
    ]


def call_tool(name: str, arguments: dict) -> dict:
    tool = _TOOLS.get(name)
    if not tool:
        return {"ok": False, "output": "", "error": f"unknown tool: {name}"}
    try:
        result = tool["func"](**arguments)
        return {"ok": True, "output": str(result), "error": ""}
    except Exception as e:
        return {"ok": False, "output": "", "error": str(e)}
