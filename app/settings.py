from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    IP_HOST: str | None
    IP_PORT: int | None
    IP_USERNAME: str | None
    IP_PASSWORD: str | None

    DB_HOST: str | None
    DB_PORT: int | None
    DB_PASSWORD: str | None
    DB_USER: str | None

    SMTP_EMAIL: str | None
    SMTP_PASSWORD: str | None

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()