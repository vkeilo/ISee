from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    project_root: Path = Path(__file__).resolve().parents[1]
    app_name: str = "ISee Portal Monitor"
    database_path: Path = project_root / "data" / "isee.sqlite"
    evidence_root: Path = project_root / "data" / "evidence"
    logs_root: Path = project_root / "data" / "logs"
    import_root: Path = project_root / "data" / "imports"
    default_timezone: str = "Asia/Shanghai"
    browser_timeout_ms: int = 20000
    browser_wait_ms: int = 1500
    viewport_width: int = 1440
    viewport_height: int = 1200
    keep_monitoring_snapshots: int = 20
    scheduler_hour: int = 9
    scheduler_minute: int = 0

    model_config = SettingsConfigDict(env_prefix="ISEE_", env_file=".env", extra="ignore")

    @property
    def database_url(self) -> str:
        return f"sqlite:///{self.database_path}"


settings = Settings()


def ensure_data_dirs() -> None:
    for path in (
        settings.database_path.parent,
        settings.evidence_root,
        settings.logs_root,
        settings.import_root,
    ):
        path.mkdir(parents=True, exist_ok=True)
