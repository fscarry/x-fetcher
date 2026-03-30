"""
抓取服务封装
复用 fetch_x.py 和 bookmarks.py 的核心逻辑
"""
import sys
import os
import json
from typing import Optional, Dict, Any, List
from datetime import datetime
import asyncio

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

# 复用现有模块
from fetch_x import (
    fetch_tweet,
    fetch_reddit_post,
    is_reddit_url,
    extract_tweet_id,
    extract_reddit_post_id,
    generate_markdown,
    download_image,
)

from app.services.embedder import embedding_service
from app.supabase_client import supabase_service


class FetcherService:
    """抓取服务"""

    def __init__(self):
        pass

    async def fetch_and_store(
        self,
        url: str,
        user_id: str,
        download_images: bool = True,
        generate_md: bool = True,
        vectorize: bool = True
    ) -> Dict[str, Any]:
        """
        抓取 URL 并存储到 Supabase

        Returns:
            {
                "success": bool,
                "document_id": Optional[int],
                "error": Optional[str]
            }
        """
        try:
            # 1. 判断平台并抓取
            if is_reddit_url(url):
                result = fetch_reddit_post(url)
                platform = "reddit"
                post_id = result.get("post_id") or extract_reddit_post_id(url)
            else:
                result = fetch_tweet(url)
                platform = "x"
                post_id = result.get("tweet_id") or extract_tweet_id(url)

            if not result.get("success"):
                return {
                    "success": False,
                    "error": result.get("error", "抓取失败")
                }

            content = result.get("content", {})

            # 2. 准备文档数据
            document_data = {
                "platform": platform,
                "post_id": post_id,
                "url": url,
                "author": content.get("author", ""),
                "username": content.get("username", ""),
                "title": content.get("title", ""),
                "content": content.get("full_text") or content.get("text") or content.get("title", ""),
                "content_preview": self._generate_preview(content),
                "raw_data": result,
                "likes": content.get("likes", 0),
                "retweets": content.get("retweets", 0),
                "views": content.get("views", 0),
                "bookmarks": content.get("bookmarks", 0),
                "comments": content.get("replies") or content.get("num_comments", 0),
                "media_count": len(content.get("media", [])),
                "media_urls": content.get("media", []),
                "user_id": user_id
            }

            # 3. 插入文档
            doc = await supabase_service.insert_document(document_data)
            if not doc:
                return {
                    "success": False,
                    "error": "保存文档失败"
                }

            document_id = doc["id"]
            storage_paths = []

            # 4. 下载图片到 Storage
            if download_images:
                media_urls = content.get("media", [])
                for idx, media_url in enumerate(media_urls):
                    try:
                        # 下载图片
                        ext = media_url.split(".")[-1].split("?")[0]
                        if ext not in ["jpg", "jpeg", "png", "gif", "webp"]:
                            ext = "jpg"

                        file_path = f"{post_id}_{idx}.{ext}"

                        # 这里简化处理，实际应该下载图片数据
                        # image_data = await self._download_image_data(media_url)
                        # if image_data:
                        #     storage_path = await supabase_service.upload_image(
                        #         file_path, image_data, user_id
                        #     )
                        #     if storage_path:
                        #         storage_paths.append(storage_path)

                    except Exception as e:
                        print(f"下载图片失败 {media_url}: {e}")

            # 5. 生成 Markdown 并上传
            if generate_md:
                try:
                    md_content = generate_markdown(result, post_id, ".")
                    md_path = f"{post_id}.md"
                    storage_path = await supabase_service.upload_markdown(
                        md_path, md_content, user_id
                    )
                    if storage_path:
                        storage_paths.append(storage_path)
                except Exception as e:
                    print(f"生成 Markdown 失败: {e}")

            # 6. 向量化
            embedding = None
            if vectorize:
                text_for_embedding = document_data["content"]
                if document_data["title"]:
                    text_for_embedding = f"{document_data['title']}\n\n{text_for_embedding}"

                embedding = await embedding_service.generate_embedding(
                    text_for_embedding
                )

                if embedding:
                    await supabase_service.update_document_embedding(
                        document_id, embedding
                    )

            return {
                "success": True,
                "document_id": document_id,
                "platform": platform,
                "post_id": post_id,
                "title": document_data["title"],
                "content_preview": document_data["content_preview"],
                "storage_paths": storage_paths,
                "vectorized": embedding is not None
            }

        except Exception as e:
            return {
                "success": False,
                "error": f"抓取异常: {str(e)}"
            }

    def _generate_preview(self, content: Dict, max_length: int = 500) -> str:
        """生成内容预览"""
        text = content.get("full_text") or content.get("text") or content.get("title", "")
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."

    async def fetch_batch(
        self,
        urls: List[str],
        user_id: str,
        job_id: str,
        options: Dict[str, Any]
    ) -> None:
        """
        批量抓取 (后台任务)

        通过 asyncio 并发处理多个 URL
        """
        total = len(urls)
        processed = 0
        success = 0
        failed = 0

        # 并发控制
        semaphore = asyncio.Semaphore(3)  # 最多 3 个并发

        async def fetch_one(url):
            nonlocal processed, success, failed
            async with semaphore:
                try:
                    result = await self.fetch_and_store(
                        url=url,
                        user_id=user_id,
                        download_images=options.get("download_images", True),
                        generate_md=options.get("generate_markdown", True),
                        vectorize=options.get("vectorize", True)
                    )

                    processed += 1
                    if result["success"]:
                        success += 1
                    else:
                        failed += 1

                except Exception as e:
                    processed += 1
                    failed += 1
                    print(f"批量抓取失败 {url}: {e}")

                # 更新进度
                await supabase_service.update_job_progress(
                    job_id=job_id,
                    processed=processed,
                    success=success,
                    failed=failed,
                    status="processing" if processed < total else "completed"
                )

        # 创建所有任务
        tasks = [fetch_one(url) for url in urls]

        # 等待所有任务完成
        await asyncio.gather(*tasks)

        # 标记任务完成
        await supabase_service.update_job_progress(
            job_id=job_id,
            processed=processed,
            success=success,
            failed=failed,
            status="completed" if failed == 0 else "completed_with_errors"
        )


# 全局抓取服务实例
fetcher_service = FetcherService()