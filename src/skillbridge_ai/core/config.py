from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "SkillBridge AI"
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60
    GEMINI_API_KEY: str | None = None
    EMBEDDING_DIM: int = 768

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()