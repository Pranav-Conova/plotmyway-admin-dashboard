from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_SECRET = "change-me-local-only"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"  # local | test | production
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:54329/itinerary"
    db_ssl: bool = False
    secret_key: str = LOCAL_SECRET
    admin_emails: str = ""  # separated by commas
    google_oauth_client_id: str | None = None
    google_oauth_client_secret: str | None = None
    public_origin: str = "http://localhost:5174"
    # The main API (Itinerary-builder-BE), which holds the payment keys.
    main_api_url: str = "http://localhost:8000"
    admin_api_secret: str | None = None

    @property
    def admins(self) -> set[str]:
        return {e.strip().lower() for e in self.admin_emails.split(",") if e.strip()}

    @property
    def is_local(self) -> bool:
        return self.app_env in ("local", "test")

    @model_validator(mode="after")
    def _safe_in_production(self):
        if not self.is_local and (self.secret_key == LOCAL_SECRET or len(self.secret_key) < 32):
            raise ValueError("Set SECRET_KEY to a long random value")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
