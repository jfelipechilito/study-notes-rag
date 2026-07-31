import pytest

from app.core.config import DEFAULT_JWT_SECRET, Settings


@pytest.mark.parametrize(
    "given",
    [
        "postgresql://user:pass@host/db",
        "postgres://user:pass@host/db",
    ],
)
def test_provider_postgres_urls_are_pointed_at_psycopg3(given):
    settings = Settings(database_url=given, _env_file=None)

    assert settings.database_url == "postgresql+psycopg://user:pass@host/db"


def test_query_parameters_survive_the_rewrite():
    settings = Settings(
        database_url="postgresql://u:p@host/db?sslmode=require&channel_binding=require",
        _env_file=None,
    )

    assert settings.database_url.endswith("?sslmode=require&channel_binding=require")
    assert settings.database_url.startswith("postgresql+psycopg://")


def test_an_explicit_driver_is_left_alone():
    settings = Settings(database_url="postgresql+psycopg://user:pass@host/db", _env_file=None)

    assert settings.database_url == "postgresql+psycopg://user:pass@host/db"


def test_sqlite_urls_are_left_alone():
    settings = Settings(database_url="sqlite:///./local.db", _env_file=None)

    assert settings.database_url == "sqlite:///./local.db"


def test_production_refuses_to_start_with_the_default_signing_key():
    with pytest.raises(ValueError, match="JWT_SECRET"):
        Settings(
            environment="production",
            jwt_secret=DEFAULT_JWT_SECRET,
            gemini_api_key="present",
            _env_file=None,
        )


def test_production_refuses_to_start_without_an_api_key():
    with pytest.raises(ValueError, match="GEMINI_API_KEY"):
        Settings(
            environment="production",
            jwt_secret="a-real-secret",
            gemini_api_key="",
            _env_file=None,
        )


def test_local_tolerates_the_defaults():
    settings = Settings(environment="local", jwt_secret=DEFAULT_JWT_SECRET, _env_file=None)

    assert settings.is_local
