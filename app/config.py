"""应用配置：从环境变量 / .env 读取。"""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+psycopg://reelvend:password@localhost:5432/reelvend"
    redis_url: str = "redis://localhost:6379/0"

    jwt_secret: str = "change-me-in-prod"
    jwt_expire_minutes: int = 10080

    s3_bucket: str = "reelvend-assets"
    s3_region: str = "us-east-1"
    cdn_base_url: str = "https://cdn.reelvend.com"

    # 模型供应商路由（stage -> provider key）
    llm_vision_provider: str = "doubao_vl"
    llm_text_provider: str = "gpt"
    video_provider: str = "kling"
    tts_provider: str = "volc"


settings = Settings()
