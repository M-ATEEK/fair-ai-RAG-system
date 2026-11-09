from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    upstream_base_url: str = "http://193.166.24.186:7000"
    upstream_timeout_s: float = 20
    snapshot_dir: str = "data/snapshots"
    database_url: str = "sqlite:///data/ledger.db"
    openai_api_key: str = ""
    openai_base_url: str = ""
    openai_model: str = "gpt-4.1-mini"
    judge_model: str = "gpt-4.1"
    nli_enabled: bool = False
    nli_model: str = "roberta-large-mnli"
    admin_token: str = ""
    default_preset: str = "fair"
    git_commit: str = "unknown"


settings = Settings()
