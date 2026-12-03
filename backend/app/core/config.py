from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
class Settings(BaseSettings):
    data_dir: Path = Path("storage")
    database_url: str | None = None
    max_upload_mb: int = 25
    cors_origins: str = "http://localhost:5173"
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    @property
    def database_uri(self):
        return self.database_url or f"sqlite:///{(self.data_dir / 'modelbench.db').resolve().as_posix()}"
settings = Settings()
