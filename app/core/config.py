from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./local.db"
    gemini_api_key: str = ""
    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    embedding_model: str = "models/gemini-embedding-001"
    generation_model: str = "models/gemini-flash-latest"

    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k: int = 4


settings = Settings()
