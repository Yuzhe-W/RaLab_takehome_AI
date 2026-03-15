from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


ROOT_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-4o-mini", alias="OPENAI_MODEL")
    use_model_agents: bool = Field(default=False, alias="USE_MODEL_AGENTS")
    agno_debug: bool = Field(default=False, alias="AGNO_DEBUG")
    examples_dir: Path = ROOT_DIR / "examples"
    demo_dir: Path = ROOT_DIR / "demo"
    tmp_dir: Path = ROOT_DIR / "tmp"
    prompt_dir: Path = ROOT_DIR / "app" / "prompts"
    db_path: Path = ROOT_DIR / "tmp" / "revops_workflow.db"
    log_path: Path = ROOT_DIR / "demo" / "run_logs.jsonl"
    json_output_path: Path = ROOT_DIR / "demo" / "latest_run.json"
    markdown_output_path: Path = ROOT_DIR / "demo" / "latest_run.md"
    retry_limit: int = 1

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def model_agents_enabled(self) -> bool:
        return self.use_model_agents and bool(self.openai_api_key)


def get_settings() -> Settings:
    return Settings()

