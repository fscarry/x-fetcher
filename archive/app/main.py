"""
X-Fetcher FastAPI 入口
轻量级后端，主要处理抓取调度和向量搜索
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.config import settings
from app.api import fetch, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理"""
    # 启动时
    print(f"🚀 {settings.APP_NAME} 启动中...")
    print(f"📍 Supabase URL: {settings.SUPABASE_URL}")
    print(f"🤖 OpenAI Model: {settings.OPENAI_EMBEDDING_MODEL}")

    yield

    # 关闭时
    print(f"👋 {settings.APP_NAME} 关闭")


app = FastAPI(
    title=settings.APP_NAME,
    description="抓取 X/Twitter 和 Reddit 帖子内容，支持向量化搜索 (Supabase 版)",
    version="2.0.0",
    lifespan=lifespan
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(fetch.router, prefix=settings.API_V1_PREFIX)
app.include_router(search.router, prefix=settings.API_V1_PREFIX)
from app.api import bookmarks
app.include_router(bookmarks.router, prefix=settings.API_V1_PREFIX)


@app.get("/")
async def root():
    """根路径"""
    return {
        "name": settings.APP_NAME,
        "version": "2.0.0",
        "docs": "/docs",
        "health": "ok"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "healthy"}


@app.get("/info")
async def info():
    """系统信息"""
    return {
        "app_name": settings.APP_NAME,
        "supabase_url": settings.SUPABASE_URL,
        "embedding_model": settings.OPENAI_EMBEDDING_MODEL,
        "api_prefix": settings.API_V1_PREFIX
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )