# core/config.py
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str
    jwt_secret: str
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_user: str
    smtp_password: str
    debug: bool
    access_token_expire_minutes: int = 1440  # Mặc định 1 ngày
    frontend_url: str = "http://localhost:5173"  # Hoặc 3000 tùy frontend của bạn

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
