"""Application settings, read from environment variables."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_SECRET = "dev-only-insecure-secret-change-me"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "Resume Tailor"
    environment: str = "development"

    secret_key: str = DEV_SECRET
    ip_hash_secret: str = "dev-only-ip-salt"

    database_url: str = "sqlite:///./resume_tailor.db"

    session_days: int = 7
    cookie_name: str = "rt_session"
    cookie_secure: bool = False

    # Admin account is created/updated from these on startup. Leave empty to
    # have no admin at all (the admin routes then answer 404 to everyone).
    admin_email: str = ""
    admin_password: str = ""

    github_repo: str = "ar-yan9/resume-tailor"
    max_upload_mb: int = 10

    @property
    def is_production(self) -> bool:
        return self.environment.lower() in {"production", "prod"}

    def check_production_safety(self) -> None:
        if not self.is_production:
            return
        if self.secret_key == DEV_SECRET or len(self.secret_key) < 32:
            raise RuntimeError(
                "SECRET_KEY must be set to a random value of at least 32 characters in production"
            )
        if self.ip_hash_secret.startswith("dev-only"):
            raise RuntimeError("IP_HASH_SECRET must be set in production")


@lru_cache
def get_settings() -> Settings:
    return Settings()
