from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_JWT_SECRET = "change-me-in-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    environment: str = "local"

    database_url: str = "sqlite:///./local.db"
    gemini_api_key: str = ""
    jwt_secret: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    embedding_model: str = "models/gemini-embedding-001"
    generation_model: str = "models/gemini-flash-latest"

    chunk_size: int = 800
    chunk_overlap: int = 100
    top_k: int = 4
    embed_batch_size: int = 50

    max_upload_bytes: int = 5 * 1024 * 1024
    allowed_upload_extensions: tuple[str, ...] = (".txt", ".md", ".pdf")

    @property
    def is_local(self) -> bool:
        return self.environment == "local"

    @model_validator(mode="after")
    def reject_insecure_production_config(self) -> "Settings":
        """Fail fast instead of serving traffic with a publicly known signing key."""
        if self.is_local:
            return self
        if self.jwt_secret == DEFAULT_JWT_SECRET:
            raise ValueError(
                "JWT_SECRET is still the default value. Set a random secret when "
                "ENVIRONMENT is not 'local'."
            )
        if not self.gemini_api_key:
            raise ValueError("GEMINI_API_KEY is required when ENVIRONMENT is not 'local'.")
        return self


settings = Settings()
