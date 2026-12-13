"""Process settings: secrets and connection details only."""

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NEXUS_", env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://postgres:postgres@127.0.0.1:57322/postgres"

    #: Supabase Auth for sign-in (server deploys). Empty URL: see auth_secret.
    supabase_url: str = ""
    supabase_anon_key: str = ""
    supabase_service_key: SecretStr = SecretStr("")
    supabase_jwt_secret: SecretStr = SecretStr("")
    #: Self-hosted sign-in (32+ chars). Both empty: sign-in is off and everyone is the local user.
    auth_secret: SecretStr = SecretStr("")

    #: Self-hosted Langfuse for AI traces. All three empty: tracing is off.
    langfuse_host: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: SecretStr = SecretStr("")

    #: Docker runtime for code runs: "" (default runc) or "runsc" (gVisor) on a server.
    runner_runtime: str = ""
    runner_concurrency: int = 4
    docker_bin: str = "docker"

    content_dir: Path = ROOT / "content"
    runner_dir: Path = ROOT / "runner"
    web_dist: Path = ROOT / "apps" / "web" / "dist"


@lru_cache
def get_settings() -> Settings:
    return Settings()
