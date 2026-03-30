"""
X-Fetcher Configuration
支持本地 Supabase 开发和云端生产
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """应用配置"""

    # 应用信息
    APP_NAME: str = "X-Fetcher"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    # Supabase 配置
    # 本地开发: http://localhost:54321
    # 云端生产: https://your-project.supabase.co
    SUPABASE_URL: str = "http://localhost:54321"
    SUPABASE_ANON_KEY: str = ""  # 前端使用
    SUPABASE_SERVICE_ROLE_KEY: str = ""  # 后端专用 (更高权限)

    # OpenAI 配置 (后端专用)
    OPENAI_API_KEY: str = ""
    OPENAI_EMBEDDING_MODEL: str = "text-embedding-3-small"  # 1536维

    # API 配置
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]

    # 书签配置 (可选)
    TWITTER_AUTH_TOKEN: Optional[str] = None
    TWITTER_CT0: Optional[str] = None

    # 抓取配置
    MAX_RETRIES: int = 3
    REQUEST_TIMEOUT: int = 30

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


# 全局配置实例
settings = Settings()