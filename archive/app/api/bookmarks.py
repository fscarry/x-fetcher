"""
书签同步 API 路由
集成 bookmarks.py 功能
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks, Depends
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import uuid
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from app.supabase_client import supabase_service
from app.services.fetcher import fetcher_service

router = APIRouter(prefix="/bookmarks", tags=["bookmarks"])


class BookmarkSyncRequest(BaseModel):
    """书签同步请求"""
    max_pages: int = 10
    incremental: bool = True  # 跳过已处理的
    auto_fetch: bool = True   # 同步后立即抓取内容


class BookmarkSyncResponse(BaseModel):
    """书签同步响应"""
    job_id: str
    total_bookmarks: int
    status: str
    message: str


# 模拟用户认证
async def get_current_user() -> str:
    return "00000000-0000-0000-0000-000000000000"


@router.post("/sync", response_model=BookmarkSyncResponse)
async def sync_bookmarks(
    request: BookmarkSyncRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user)
):
    """
    同步 Twitter 书签

    从浏览器 Cookie 读取 Twitter 登录状态，获取书签列表
    可选择自动抓取每个书签的内容
    """
    job_id = str(uuid.uuid4())

    # 启动后台任务
    background_tasks.add_task(
        _sync_bookmarks_task,
        job_id=job_id,
        user_id=user_id,
        max_pages=request.max_pages,
        incremental=request.incremental,
        auto_fetch=request.auto_fetch
    )

    return BookmarkSyncResponse(
        job_id=job_id,
        total_bookmarks=0,  # 实际数量在任务开始后获取
        status="processing",
        message="书签同步任务已启动，使用 /fetch/jobs/{job_id} 查询进度"
    )


async def _sync_bookmarks_task(
    job_id: str,
    user_id: str,
    max_pages: int,
    incremental: bool,
    auto_fetch: bool
):
    """后台同步书签任务"""
    try:
        from bookmarks import get_firefox_cookies, fetch_all_bookmarks

        # 1. 获取 Firefox Cookie
        cookies = get_firefox_cookies()
        if not cookies:
            print("未能获取 Firefox Cookie，请确保已登录 Twitter")
            await supabase_service.create_fetch_job(
                job_id=job_id,
                urls=[],
                user_id=user_id
            )
            await supabase_service.update_job_progress(
                job_id=job_id,
                processed=0,
                success=0,
                failed=1,
                status="failed"
            )
            return

        # 2. 获取书签列表
        bookmarks = fetch_all_bookmarks(cookies, max_pages=max_pages)
        total = len(bookmarks)

        print(f"获取到 {total} 个书签")

        # 3. 创建任务记录
        urls = [b["url"] for b in bookmarks]
        await supabase_service.create_fetch_job(
            job_id=job_id,
            urls=urls,
            user_id=user_id
        )

        # 4. 保存书签到数据库
        new_count = 0
        for bookmark in bookmarks:
            try:
                # 检查是否已存在
                if incremental:
                    existing = await supabase_service.client.table("bookmarks") \
                        .select("id") \
                        .eq("tweet_id", bookmark["tweet_id"]) \
                        .eq("user_id", user_id) \
                        .execute()

                    if existing.data:
                        continue

                # 插入新书签
                await supabase_service.insert_bookmark({
                    "tweet_id": bookmark["tweet_id"],
                    "url": bookmark["url"],
                    "author": bookmark.get("author", ""),
                    "username": bookmark.get("username", ""),
                    "text_preview": bookmark.get("text_preview", "")[:500],
                    "bookmark_time": bookmark.get("bookmark_time"),
                    "user_id": user_id
                })
                new_count += 1

            except Exception as e:
                print(f"保存书签失败 {bookmark.get('tweet_id')}: {e}")

        print(f"新增 {new_count} 个书签")

        # 5. 自动抓取 (可选)
        if auto_fetch and new_count > 0:
            unprocessed = await supabase_service.get_unprocessed_bookmarks(
                user_id=user_id,
                limit=50
            )

            print(f"开始自动抓取 {len(unprocessed)} 个书签")

            processed = 0
            success = 0
            failed = 0

            for bookmark in unprocessed:
                try:
                    result = await fetcher_service.fetch_and_store(
                        url=bookmark["url"],
                        user_id=user_id,
                        download_images=True,
                        generate_md=True,
                        vectorize=True
                    )

                    if result["success"]:
                        await supabase_service.mark_bookmark_processed(
                            bookmark_id=bookmark["id"],
                            document_id=result["document_id"]
                        )
                        success += 1
                    else:
                        failed += 1

                    processed += 1

                    # 更新进度
                    await supabase_service.update_job_progress(
                        job_id=job_id,
                        processed=processed,
                        success=success,
                        failed=failed,
                        status="processing"
                    )

                except Exception as e:
                    print(f"抓取书签失败 {bookmark['url']}: {e}")
                    failed += 1
                    processed += 1

            await supabase_service.update_job_progress(
                job_id=job_id,
                processed=processed,
                success=success,
                failed=failed,
                status="completed"
            )
        else:
            await supabase_service.update_job_progress(
                job_id=job_id,
                processed=0,
                success=0,
                failed=0,
                status="completed"
            )

    except Exception as e:
        print(f"书签同步任务失败: {e}")
        await supabase_service.update_job_progress(
            job_id=job_id,
            processed=0,
            success=0,
            failed=1,
            status="failed"
        )


@router.get("/list")
async def list_bookmarks(
    is_processed: Optional[bool] = None,
    limit: int = 50,
    user_id: str = Depends(get_current_user)
):
    """获取书签列表"""
    try:
        query = supabase_service.client.table("bookmarks") \
            .select("*") \
            .eq("user_id", user_id) \
            .order("fetched_at", desc=True) \
            .limit(limit)

        if is_processed is not None:
            query = query.eq("is_processed", is_processed)

        result = query.execute()

        return {
            "total": len(result.data) if result.data else 0,
            "bookmarks": result.data if result.data else []
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取书签失败: {str(e)}")


@router.post("/fetch-unprocessed")
async def fetch_unprocessed_bookmarks(
    background_tasks: BackgroundTasks,
    limit: int = 50,
    user_id: str = Depends(get_current_user)
):
    """抓取未处理的书签"""
    job_id = str(uuid.uuid4())

    background_tasks.add_task(
        _fetch_unprocessed_task,
        job_id=job_id,
        user_id=user_id,
        limit=limit
    )

    return {
        "job_id": job_id,
        "status": "processing",
        "message": "开始抓取未处理的书签"
    }


async def _fetch_unprocessed_task(job_id: str, user_id: str, limit: int):
    """后台抓取未处理书签"""
    try:
        unprocessed = await supabase_service.get_unprocessed_bookmarks(
            user_id=user_id,
            limit=limit
        )

        if not unprocessed:
            await supabase_service.create_fetch_job(
                job_id=job_id,
                urls=[],
                user_id=user_id
            )
            await supabase_service.update_job_progress(
                job_id=job_id,
                processed=0,
                success=0,
                failed=0,
                status="completed"
            )
            return

        # 创建任务记录
        urls = [b["url"] for b in unprocessed]
        await supabase_service.create_fetch_job(
            job_id=job_id,
            urls=urls,
            user_id=user_id
        )

        # 抓取
        processed = 0
        success = 0
        failed = 0

        for bookmark in unprocessed:
            try:
                result = await fetcher_service.fetch_and_store(
                    url=bookmark["url"],
                    user_id=user_id
                )

                if result["success"]:
                    await supabase_service.mark_bookmark_processed(
                        bookmark_id=bookmark["id"],
                        document_id=result["document_id"]
                    )
                    success += 1
                else:
                    failed += 1

                processed += 1

                await supabase_service.update_job_progress(
                    job_id=job_id,
                    processed=processed,
                    success=success,
                    failed=failed,
                    status="processing"
                )

            except Exception as e:
                print(f"抓取失败 {bookmark['url']}: {e}")
                failed += 1
                processed += 1

        await supabase_service.update_job_progress(
            job_id=job_id,
            processed=processed,
            success=success,
            failed=failed,
            status="completed"
        )

    except Exception as e:
        print(f"抓取任务失败: {e}")
        await supabase_service.update_job_progress(
            job_id=job_id,
            processed=0,
            success=0,
            failed=1,
            status="failed"
        )
