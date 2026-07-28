from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    llm_provider: str = "deepseek"
    llm_api_key: str = ""
    llm_base_url: str = ""        # 各厂商 base_url 由 factory 填充默认值
    chroma_persist_dir: str = "data/vectors"
    embed_model: str = "BAAI/bge-small-zh"
    sandbox_memory: str = "256m"
    sandbox_timeout: int = 30
    auth_enabled: bool = False


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
