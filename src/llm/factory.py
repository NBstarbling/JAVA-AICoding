from src.config import get_settings
from src.llm.base import BaseLLMClient
from src.llm.providers import OpenAICompatibleClient


def get_llm_client() -> BaseLLMClient:
    s = get_settings()
    return OpenAICompatibleClient(provider=s.llm_provider, api_key=s.llm_api_key, base_url=s.llm_base_url)
