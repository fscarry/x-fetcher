"""
Supabase 客户端封装
处理数据库操作、存储和向量化
"""
from supabase import create_client, Client
from typing import Optional, Dict, Any, List
import json
from app.config import settings


class SupabaseService:
    """Supabase 服务封装"""

    def __init__(self):
        # 后端使用 service_role_key 获得更高权限
        self.client: Client = create_client(
            settings.SUPABASE_URL,
            settings.SUPABASE_SERVICE_ROLE_KEY
        )

    # ============================================
    # 文档操作
    # ============================================

    async def insert_document(self, data: Dict[str, Any]) -> Optional[Dict]:
        """插入文档"""
        try:
            result = self.client.table("documents").insert(data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            print(f"插入文档失败: {e}")
            return None

    async def get_document_by_post_id(self, post_id: str) -> Optional[Dict]:
        """根据 post_id 获取文档"""
        try:
            result = self.client.table("documents") \
                .select("*") \
                .eq("post_id", post_id) \
                .execute()
            return result.data[0] if result.data else None
        except Exception as e:
            print(f"查询文档失败: {e}")
            return None

    async def update_document_embedding(
        self,
        document_id: int,
        embedding: List[float]
    ) -> bool:
        """更新文档向量"""
        try:
            # 将向量转换为字符串格式
            embedding_str = f"[{','.join(map(str, embedding))}]"
            self.client.table("documents") \
                .update({
                    "embedding": embedding_str,
                    "updated_at": "now()"
                }) \
                .eq("id", document_id) \
                .execute()
            return True
        except Exception as e:
            print(f"更新向量失败: {e}")
            return False

    async def search_similar_documents(
        self,
        query_embedding: List[float],
        threshold: float = 0.5,
        limit: int = 10,
        platform: Optional[str] = None,
        author: Optional[str] = None
    ) -> List[Dict]:
        """向量相似度搜索"""
        try:
            # 调用 PostgreSQL 函数
            embedding_str = f"[{','.join(map(str, query_embedding))}]"
            result = self.client.rpc(
                "search_documents",
                {
                    "query_embedding": embedding_str,
                    "match_threshold": threshold,
                    "match_count": limit,
                    "filter_platform": platform,
                    "filter_author": author
                }
            ).execute()
            return result.data if result.data else []
        except Exception as e:
            print(f"向量搜索失败: {e}")
            return []

    # ============================================
    # 书签操作
    # ============================================

    async def insert_bookmark(self, data: Dict[str, Any]) -> Optional[Dict]:
        """插入书签"""
        try:
            result = self.client.table("bookmarks").insert(data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            print(f"插入书签失败: {e}")
            return None

    async def get_unprocessed_bookmarks(self, user_id: str, limit: int = 50) -> List[Dict]:
        """获取未处理的书签"""
        try:
            result = self.client.table("bookmarks") \
                .select("*") \
                .eq("user_id", user_id) \
                .eq("is_processed", False) \
                .limit(limit) \
                .execute()
            return result.data if result.data else []
        except Exception as e:
            print(f"查询书签失败: {e}")
            return []

    async def mark_bookmark_processed(
        self,
        bookmark_id: int,
        document_id: int
    ) -> bool:
        """标记书签已处理"""
        try:
            self.client.table("bookmarks") \
                .update({
                    "is_processed": True,
                    "document_id": document_id
                }) \
                .eq("id", bookmark_id) \
                .execute()
            return True
        except Exception as e:
            print(f"更新书签失败: {e}")
            return False

    # ============================================
    # 任务操作
    # ============================================

    async def create_fetch_job(self, job_id: str, urls: List[str], user_id: str) -> Optional[Dict]:
        """创建抓取任务"""
        try:
            data = {
                "job_id": job_id,
                "urls": json.dumps(urls),
                "total": len(urls),
                "user_id": user_id
            }
            result = self.client.table("fetch_jobs").insert(data).execute()
            return result.data[0] if result.data else None
        except Exception as e:
            print(f"创建任务失败: {e}")
            return None

    async def update_job_progress(
        self,
        job_id: str,
        processed: int,
        success: int,
        failed: int,
        status: str = "processing"
    ) -> bool:
        """更新任务进度"""
        try:
            update_data = {
                "processed": processed,
                "success": success,
                "failed": failed,
                "status": status
            }
            if status in ["completed", "failed"]:
                update_data["completed_at"] = "now()"

            self.client.table("fetch_jobs") \
                .update(update_data) \
                .eq("job_id", job_id) \
                .execute()
            return True
        except Exception as e:
            print(f"更新任务进度失败: {e}")
            return False

    # ============================================
    # 存储操作
    # ============================================

    async def upload_markdown(
        self,
        file_path: str,
        content: str,
        user_id: str
    ) -> Optional[str]:
        """上传 Markdown 文件到 Storage"""
        try:
            # 路径格式: user_id/post_id.md
            storage_path = f"{user_id}/{file_path}"
            content_bytes = content.encode('utf-8')

            result = self.client.storage \
                .from_("markdowns") \
                .upload(storage_path, content_bytes)

            return storage_path if result else None
        except Exception as e:
            print(f"上传 Markdown 失败: {e}")
            return None

    async def upload_image(
        self,
        file_path: str,
        image_data: bytes,
        user_id: str
    ) -> Optional[str]:
        """上传图片到 Storage"""
        try:
            storage_path = f"{user_id}/{file_path}"

            result = self.client.storage \
                .from_("images") \
                .upload(storage_path, image_data)

            return storage_path if result else None
        except Exception as e:
            print(f"上传图片失败: {e}")
            return None

    async def get_file_url(self, bucket: str, file_path: str) -> Optional[str]:
        """获取文件访问 URL"""
        try:
            result = self.client.storage \
                .from_(bucket) \
                .create_signed_url(file_path, 3600)  # 1小时有效期
            return result.get("signedURL")
        except Exception as e:
            print(f"获取文件 URL 失败: {e}")
            return None


# 全局 Supabase 服务实例
supabase_service = SupabaseService()