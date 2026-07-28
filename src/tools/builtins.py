from src.tools.registry import register_tool
from src.tools.code_sandbox import run_code
from src.tools import custom_api

try:
    custom_api.load_from_config("config/tools.yaml")  # 文件不存在时静默跳过
except Exception:
    pass


def _run_python(code: str) -> str:
    res = run_code(code)
    if not res["ok"]:
        return f"ERROR: {res['error']}"
    return res["output"]


register_tool(
    "run_python",
    "在 Docker 沙箱中执行 Python 代码并返stdout/stderr，用于计算、数据处理。禁网络、限资源、超时强杀。",
    {"code": "string"},
    _run_python,
)


from src.rag.store import VectorStore


def _rag_search(query: str) -> str:
    store = VectorStore()
    hits = store.similarity_search(query, k=3)
    if not hits:
        return "未检索到相关内容。"
    return "\n".join(f"[{h['source']}] {h['content']}" for h in hits)


register_tool(
    "rag_search",
    "从私有知识库检索与问题相关的文档片段，返回来源与内容，用于基于文档作答。",
    {"query": "string"},
    _rag_search,
)
