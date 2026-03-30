"""
X Fetcher - 全文搜索模块
支持 Meilisearch 和 SQLite FTS5
"""

import os
import json
import logging
from typing import Optional, List, Dict, Any
from dataclasses import asdict

try:
    import meilisearch
    from meilisearch.errors import MeilisearchApiError
    MEILISEARCH_AVAILABLE = True
except ImportError:
    MEILISEARCH_AVAILABLE = False

from .base_plugin import ContentItem
from .database import get_db

logger = logging.getLogger(__name__)

# 默认配置
MEILISEARCH_URL = os.environ.get("MEILISEARCH_URL", "http://localhost:7700")
MEILISEARCH_KEY = os.environ.get("MEILISEARCH_KEY", "masterKey")
MEILISEARCH_INDEX = os.environ.get("MEILISEARCH_INDEX", "contents")


class SearchClient:
    """
    搜索引擎客户端

    支持 Meilisearch（推荐）和 SQLite FTS5（备用）
    """

    def __init__(self, use_meilisearch: bool = True):
        """
        初始化搜索客户端

        Args:
            use_meilisearch: 是否使用 Meilisearch（如果不可用则自动回退）
        """
        self.use_meilisearch = use_meilisearch and MEILISEARCH_AVAILABLE
        self.meili_client: Optional[meilisearch.Client] = None
        self.meili_index: Optional[meilisearch.index.Index] = None
        self._initialized = False

        if self.use_meilisearch:
            self._init_meilisearch()

    def _init_meilisearch(self) -> bool:
        """初始化 Meilisearch"""
        if not MEILISEARCH_AVAILABLE:
            logger.warning("Meilisearch Python SDK not installed")
            return False

        try:
            self.meili_client = meilisearch.Client(MEILISEARCH_URL, MEILISEARCH_KEY)

            # 检查连接
            health = self.meili_client.health()
            if health.get("status") != "available":
                logger.error("Meilisearch health check failed")
                return False

            # 获取或创建索引
            try:
                self.meili_index = self.meili_client.get_index(MEILISEARCH_INDEX)
            except MeilisearchApiError:
                # 索引不存在，创建它
                task = self.meili_client.create_index(MEILISEARCH_INDEX, {"primaryKey": "id"})
                self.meili_client.wait_for_task(task.task_uid)
                self.meili_index = self.meili_client.get_index(MEILISEARCH_INDEX)

                # 配置索引设置
                self._configure_index()

            self._initialized = True
            logger.info(f"Meilisearch initialized: {MEILISEARCH_URL}")
            return True

        except Exception as e:
            logger.error(f"Failed to initialize Meilisearch: {e}")
            self.use_meilisearch = False
            return False

    def _configure_index(self):
        """配置 Meilisearch 索引设置"""
        if not self.meili_index:
            return

        try:
            # 配置可搜索字段和权重
            self.meili_index.update_settings({
                "searchableAttributes": [
                    "title",
                    "content",
                    "ai_summary",
                    "author",
                    "tags",
                ],
                "searchableAttributesWeights": {
                    "title": 10,        # 标题权重最高
                    "ai_summary": 5,    # AI摘要次之
                    "content": 1,       # 内容基础权重
                    "author": 3,        # 作者中等权重
                    "tags": 8,          # 标签较高权重
                },
                "filterableAttributes": [
                    "platform",
                    "author",
                    "tags",
                    "status",
                    "created_at",
                ],
                "sortableAttributes": [
                    "created_at",
                    "fetched_at",
                ],
                "rankingRules": [
                    "words",
                    "typo",
                    "proximity",
                    "attribute",
                    "exactness",
                    "sort",
                ],
                "typoTolerance": {
                    "enabled": True,
                    "minWordSizeForTypos": {
                        "oneTypo": 4,
                        "twoTypos": 8,
                    },
                },
                "pagination": {
                    "maxTotalHits": 10000,
                },
                "highlightPreTag": "<mark>",
                "highlightPostTag": "</mark>",
            })

            # 配置同义词
            self.meili_index.update_synonyms({
                "AI": ["人工智能", "机器学习", "机器学习", "machine learning"],
                "提示词": ["prompt", "咒语", "指令"],
                "Python": ["py", "python3"],
                "编程": ["coding", "programming", "开发"],
                "教程": ["指南", "guide", "tutorial", "教学"],
            })

            logger.info("Meilisearch index configured")

        except Exception as e:
            logger.error(f"Failed to configure index: {e}")

    def index_content(self, content: ContentItem) -> bool:
        """
        索引单个内容项

        Args:
            content: 内容项

        Returns:
            是否成功
        """
        if self.use_meilisearch and self.meili_index:
            try:
                document = self._content_to_document(content)
                task = self.meili_index.add_documents([document])
                self.meili_client.wait_for_task(task.task_uid)
                return True
            except Exception as e:
                logger.error(f"Failed to index content {content.id}: {e}")
                return False

        # 备用：SQLite FTS5（通过 database.py 自动处理）
        return True

    def index_batch(self, contents: List[ContentItem]) -> bool:
        """
        批量索引内容

        Args:
            contents: 内容项列表

        Returns:
            是否成功
        """
        if not contents:
            return True

        if self.use_meilisearch and self.meili_index:
            try:
                documents = [self._content_to_document(c) for c in contents]
                task = self.meili_index.add_documents(documents)
                self.meili_client.wait_for_task(task.task_uid)
                logger.info(f"Indexed {len(contents)} documents")
                return True
            except Exception as e:
                logger.error(f"Failed to batch index: {e}")
                return False

        return True

    def _content_to_document(self, content: ContentItem) -> Dict[str, Any]:
        """将 ContentItem 转换为搜索文档"""
        return {
            "id": content.id,
            "url": content.url,
            "title": content.title or "",
            "content": content.content[:5000],  # 限制内容长度
            "content_truncated": len(content.content) > 5000,
            "author": content.author,
            "username": content.username or "",
            "platform": content.platform,
            "ai_summary": content.ai_summary or "",
            "tags": content.tags or [],
            "media_count": len(content.media_urls or []),
            "status": content.status,
            "created_at": content.created_at.isoformat() if content.created_at else None,
            "fetched_at": content.fetched_at.isoformat() if content.fetched_at else None,
        }

    def search(
        self,
        query: str,
        filters: Optional[str] = None,
        sort: Optional[List[str]] = None,
        limit: int = 20,
        offset: int = 0,
    ) -> Dict[str, Any]:
        """
        搜索内容

        Args:
            query: 搜索关键词
            filters: 过滤条件
            sort: 排序规则
            limit: 数量限制
            offset: 偏移量

        Returns:
            搜索结果字典
        """
        if self.use_meilisearch and self.meili_index:
            return self._search_meilisearch(query, filters, sort, limit, offset)
        else:
            return self._search_sqlite(query, limit, offset)

    def _search_meilisearch(
        self,
        query: str,
        filters: Optional[str],
        sort: Optional[List[str]],
        limit: int,
        offset: int,
    ) -> Dict[str, Any]:
        """使用 Meilisearch 搜索"""
        try:
            search_params = {
                "limit": limit,
                "offset": offset,
                "attributesToHighlight": ["title", "content", "ai_summary"],
                "highlightPreTag": "<mark>",
                "highlightPostTag": "</mark>",
            }

            if filters:
                search_params["filter"] = filters
            if sort:
                search_params["sort"] = sort

            results = self.meili_index.search(query, search_params)

            # 格式化结果
            formatted_hits = []
            for hit in results.get("hits", []):
                formatted_hit = {
                    "id": hit["id"],
                    "url": hit.get("url"),
                    "title": hit.get("title"),
                    "author": hit.get("author"),
                    "platform": hit.get("platform"),
                    "tags": hit.get("tags", []),
                    "created_at": hit.get("created_at"),
                    "highlight": hit.get("_formatted", {}),
                    "matches": hit.get("_matchesInfo", {}),
                }
                formatted_hits.append(formatted_hit)

            return {
                "hits": formatted_hits,
                "total": results.get("estimatedTotalHits", 0),
                "offset": offset,
                "limit": limit,
                "processing_time_ms": results.get("processingTimeMs", 0),
                "engine": "meilisearch",
            }

        except Exception as e:
            logger.error(f"Meilisearch search failed: {e}")
            # 回退到 SQLite
            return self._search_sqlite(query, limit, offset)

    def _search_sqlite(self, query: str, limit: int, offset: int) -> Dict[str, Any]:
        """使用 SQLite FTS5 搜索（备用）"""
        db = get_db()

        try:
            results = db.search_contents(query, limit=limit, highlight=True)

            formatted_hits = []
            for r in results:
                item = r["item"]
                formatted_hits.append({
                    "id": item.id,
                    "url": item.url,
                    "title": r.get("highlighted_title") or item.title or item.content[:50],
                    "author": item.author,
                    "platform": item.platform,
                    "tags": item.tags,
                    "created_at": item.created_at.isoformat() if item.created_at else None,
                    "highlight": {
                        "title": r.get("highlighted_title", item.title),
                        "content": r.get("highlighted_content", item.content[:200]),
                    },
                })

            return {
                "hits": formatted_hits,
                "total": len(formatted_hits),  # SQLite FTS5 不支持精确计数
                "offset": offset,
                "limit": limit,
                "processing_time_ms": 0,
                "engine": "sqlite_fts5",
            }

        except Exception as e:
            logger.error(f"SQLite search failed: {e}")
            return {
                "hits": [],
                "total": 0,
                "error": str(e),
                "engine": "none",
            }

    def get_document(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """
        根据 ID 获取文档

        Args:
            doc_id: 文档 ID

        Returns:
            文档字典或 None
        """
        if self.use_meilisearch and self.meili_index:
            try:
                return self.meili_index.get_document(doc_id)
            except MeilisearchApiError:
                return None

        # 备用：从数据库获取
        db = get_db()
        content = db.get_content(doc_id)
        if content:
            return self._content_to_document(content)
        return None

    def delete_document(self, doc_id: str) -> bool:
        """
        删除文档

        Args:
            doc_id: 文档 ID

        Returns:
            是否成功
        """
        if self.use_meilisearch and self.meili_index:
            try:
                task = self.meili_index.delete_document(doc_id)
                self.meili_client.wait_for_task(task.task_uid)
                return True
            except Exception as e:
                logger.error(f"Failed to delete document {doc_id}: {e}")
                return False

        return True  # SQLite FTS5 由 database.py 处理

    def update_settings(self, settings: Dict[str, Any]) -> bool:
        """更新搜索设置"""
        if self.use_meilisearch and self.meili_index:
            try:
                self.meili_index.update_settings(settings)
                return True
            except Exception as e:
                logger.error(f"Failed to update settings: {e}")
                return False
        return False

    def get_stats(self) -> Dict[str, Any]:
        """获取搜索统计"""
        stats = {
            "meilisearch_available": self.use_meilisearch and MEILISEARCH_AVAILABLE,
            "meilisearch_initialized": self._initialized,
        }

        if self.use_meilisearch and self.meili_index:
            try:
                index_stats = self.meili_index.get_stats()
                stats.update({
                    "document_count": index_stats.get("numberOfDocuments", 0),
                    "is_indexing": index_stats.get("isIndexing", False),
                    "field_distribution": index_stats.get("fieldDistribution", {}),
                })
            except Exception as e:
                stats["error"] = str(e)

        return stats

    def reindex_all(self) -> bool:
        """
        重新索引所有内容

        Returns:
            是否成功
        """
        if not self.use_meilisearch:
            logger.warning("Meilisearch not available, cannot reindex")
            return False

        try:
            # 清空索引
            task = self.meili_index.delete_all_documents()
            self.meili_client.wait_for_task(task.task_uid)

            # 从数据库获取所有内容
            db = get_db()
            contents = db.get_contents(limit=10000)  # 最多10000条

            # 批量索引
            if contents:
                return self.index_batch(contents)

            return True

        except Exception as e:
            logger.error(f"Failed to reindex: {e}")
            return False


# 全局搜索客户端实例
_search_client: Optional[SearchClient] = None


def get_search_client(use_meilisearch: bool = True) -> SearchClient:
    """获取搜索客户端单例"""
    global _search_client
    if _search_client is None:
        _search_client = SearchClient(use_meilisearch=use_meilisearch)
    return _search_client


def reset_search_client():
    """重置搜索客户端（用于测试）"""
    global _search_client
    _search_client = None


# 便捷函数

def search_contents(
    query: str,
    filters: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
) -> Dict[str, Any]:
    """
    便捷搜索函数

    Args:
        query: 搜索关键词
        filters: 过滤条件
        limit: 数量限制
        offset: 偏移量

    Returns:
        搜索结果
    """
    client = get_search_client()
    return client.search(query, filters=filters, limit=limit, offset=offset)


def index_content(content: ContentItem) -> bool:
    """便捷索引函数"""
    client = get_search_client()
    return client.index_content(content)


def index_contents(contents: List[ContentItem]) -> bool:
    """便捷批量索引函数"""
    client = get_search_client()
    return client.index_batch(contents)


# Meilisearch 部署指南
"""
# 使用 Docker 部署 Meilisearch

## 1. 启动 Meilisearch
docker run -it --rm \
    -p 7700:7700 \
    -e MEILI_MASTER_KEY='masterKey' \
    -v $(pwd)/meili_data:/meili_data \
    getmeili/meilisearch:v1.6

## 2. 设置环境变量
export MEILISEARCH_URL=http://localhost:7700
export MEILISEARCH_KEY=masterKey

## 3. 测试连接
curl http://localhost:7700/health

## 4. Python 中使用
from x_fetcher.core.search import get_search_client

client = get_search_client()
results = client.search("AI 提示词")
print(results)
"""