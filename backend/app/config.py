# App settings — loaded from environment variables via Pydantic BaseSettings
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://banhoc:banhoc123@db:5432/banhoctoan"
    anthropic_api_key: str = ""
    cors_origins: str = "http://localhost:3000"

    # Auth
    secret_key: str = "change-me-in-production"
    teacher_token_expire_days: int = 7
    student_token_expire_hours: int = 24

    # AI
    mock_ai: bool = False
    ai_evaluate_timeout: float = 10.0
    ai_personality_timeout: float = 10.0

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


settings = Settings()
