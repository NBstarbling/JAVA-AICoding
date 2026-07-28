from src.config import get_settings


def test_settings_loads_defaults():
    s = get_settings()
    assert s.llm_provider in {"deepseek", "qwen", "zhipu"}
    assert s.chroma_persist_dir.endswith("vectors")
