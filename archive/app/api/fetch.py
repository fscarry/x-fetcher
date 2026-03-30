"""
抓取 API 路由
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel, HttpUrl
from typing import Optional, List, Dict, Any
import uuid

from app.services.fetcher import fetcher_service
from app.supabase_client import supabase_service

router = APIRouter(prefix="/fetch", tags=["fetch"])


class FetchRequest(BaseModel):
    """单个抓取请求"""
    url: str
    download_images: bool = True
    generate_markdown: bool = True
    vectorize: bool = True


class FetchResponse(BaseModel):
    """抓取响应"""
    success: bool
    document_id: Optional[int] = None
    platform: Optional[str] = None
    post_id: Optional[str] = None
    title: Optional[str] = None
    content_preview: Optional[str] = None
    storage_paths: Optional[List[str]] = None
    vectorized: bool = False
    error: Optional[str] = None


class BatchFetchRequest(BaseModel):
    """批量抓取请求"""
    urls: List[str]
    options: Optional[Dict[str, Any]] = {
        "download_images": True,
        "generate_markdown": True,
        "vectorize": True
    }


class BatchFetchResponse(BaseModel):
    """批量抓取响应"""
    job_id: str
    total: int
    status: str


# 模拟用户认证 (实际应该使用 JWT)
async def get_current_user() -> str:
    """获取当前用户 ID"""
    # 实际实现应该从 JWT token 解析
    # 这里返回测试用户 ID
    return "00000000-0000-0000-0000-000000000000"


@router.post("", response_model=FetchResponse)
async def fetch_single(
    request: FetchRequest,
    user_id: str = Depends(get_current_user)
):
    """
    抓取单个 URL

    - 支持 X/Twitter 和 Reddit
    - 自动下载图片 (可选)
    - 生成 Markdown (可选)
    - 向量化存储 (可选)
    """
    result = await fetcher_service.fetch_and_store(
        url=request.url,
        user_id=user_id,
        download_images=request.download_images,
        generate_md=request.generate_markdown,
        vectorize=request.vectorize
    )

    return FetchResponse(**result)


@router.post("/batch", response_model=BatchFetchResponse)
async def fetch_batch(
    request: BatchFetchRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user)
):
    """
    批量抓取 (异步)

    返回 job_id，可通过 /jobs/{job_id} 查询进度
    """
    job_id = str(uuid.uuid4())
    total = len(request.urls)

    # 创建任务记录
    job = await supabase_service.create_fetch_job(
        job_id=job_id,
        urls=request.urls,
        user_id=user_id
    )

    if not job:
        raise HTTPException(status_code=500, detail="创建任务失败")

    # 后台执行抓取
    background_tasks.add_task(
        fetcher_service.fetch_batch,
        urls=request.urls,
        user_id=user_id,
        job_id=job_id,
        options=request.options or {}
    )

    return BatchFetchResponse(
        job_id=job_id,
        total=total,
        status="processing"
    )


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str, user_id: str = Depends(get_current_user)):
    """查询批量任务状态"""
    # 从 Supabase 查询任务
    # 这里简化处理，实际需要查询 fetch_jobs 表
    return {
        "job_id": job_id,
        "status": "processing",
        "message": "使用 Supabase Realtime 或查询 fetch_jobs 表获取进度"
    }