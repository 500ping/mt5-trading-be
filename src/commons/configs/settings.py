from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DEBUG: bool = False

    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 5000

    MT5_USER: str
    MT5_PASSWORD: str
    MT5_SERVER: str

    TIMEZONE: str = "Asia/Ho_Chi_Minh"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
