"""
X Fetcher - 数据库管理模块
支持 SQLite 数据库操作和迁移
"""

import sqlite3
import json
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime
import logging

from .base_plugin import ContentItem

logger = logging.getLogger(__name__)


class Database:
    """
    数据库管理类

    提供内容存储、检索、搜索等功能

    示例:
        db = Database("knowledge.db")
        db.init_schema()

        # 保存内容
        db.save_content(content_item)

        # 查询内容
        items = db.get_contents(limit=10)
    """

    def __init__(self, db_path: str = "knowledge.db"):
        """
        初始化数据库连接

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self._connection: Optional[sqlite3.Connection] = None

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection (lazy connection)"""
        if self._connection is None:
            self._connection = sqlite3.connect(
                self.db_path,
                check_same_thread=False,
            )
            self._connection.row_factory = sqlite3.Row
            # Enable foreign keys
            self._connection.execute("PRAGMA foreign_keys = ON")
        return self._connection

    def close(self) -> None:
        """关闭数据库连接"""
        if self._connection:
            self._connection.close()
            self._connection = None

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()

    def init_schema(self) -> None:
        """初始化数据库表结构"""
        conn = self._get_connection()
        cursor = conn.cursor()

        # 内容主表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS contents (
                id TEXT PRIMARY KEY,
                platform TEXT NOT NULL,
                url TEXT UNIQUE NOT NULL,
                title TEXT,
                content TEXT,
                content_html TEXT,
                author TEXT,
                username TEXT,
                media_urls JSON,
                metadata JSON,
                ai_summary TEXT,
                tags JSON,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP,
                fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 全文搜索索引表 (SQLite FTS5)
        cursor.execute("""
            CREATE VIRTUAL TABLE IF NOT EXISTS contents_fts USING fts5(
                title,
                content,
                ai_summary,
                content_id UNINDEXED
            )
        """)

        # 插件配置表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS plugin_configs (
                plugin_name TEXT PRIMARY KEY,
                config JSON,
                enabled BOOLEAN DEFAULT 1,
                last_sync_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # 任务状态表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS task_status (
                task_id TEXT PRIMARY KEY,
                content_id TEXT,
                task_type TEXT NOT NULL,
                status TEXT NOT NULL,
                result JSON,
                error_message TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (content_id) REFERENCES contents(id)
            )
        """)

        # 创建索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contents_platform
            ON contents(platform)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contents_status
            ON contents(status)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contents_author
            ON contents(author)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_contents_created
            ON contents(created_at)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_task_status
            ON task_status(content_id, task_type)
        """)

        conn.commit()
        logger.info("Database schema initialized")

    def migrate_from_v1(self, old_db_path: Optional[str] = None) -> int:
        """
        从旧版数据库迁移

        Args:
            old_db_path: 旧数据库路径，默认使用 self.db_path

        Returns:
            迁移的记录数
        """
        old_path = old_db_path or self.db_path
        if not Path(old_path).exists():
            logger.info("No old database found to migrate")
            return 0

        try:
            old_conn = sqlite3.connect(old_path)
            old_conn.row_factory = sqlite3.Row
            old_cursor = old_conn.cursor()

            # 检查旧表结构
            old_cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='documents'")
            if not old_cursor.fetchone():
                logger.info("Old table 'documents' not found")
                return 0

            # 读取旧数据
            old_cursor.execute("SELECT * FROM documents")
            rows = old_cursor.fetchall()

            # 迁移到新表
            conn = self._get_connection()
            cursor = conn.cursor()
            count = 0

            for row in rows:
                try:
                    # 解析旧数据
                    raw_data = json.loads(row["raw_data"] or "{}")

                    # 提取 media_urls
                    media_urls = raw_data.get("media", [])
                    if not isinstance(media_urls, list):
                        media_urls = []

                    content_item = ContentItem(
                        id=row["post_id"],
                        url=row["url"],
                        title=row.get("title"),
                        content=row["content"] or "",
                        author=row["author"] or "",
                        username=row["username"],
                        platform="x_twitter",  # 旧版只有X/Twitter
                        media_urls=media_urls,
                        metadata=raw_data,
                        ai_summary=row["ai_summary"],
                        status="processed" if row["ai_summary"] else "pending",
                    )

                    self.save_content(content_item)
                    count += 1
                except Exception as e:
                    logger.error(f"Failed to migrate row {row.get('post_id')}: {e}")
                    continue

            old_conn.close()
            logger.info(f"Migrated {count} records from old database")
            return count

        except Exception as e:
            logger.error(f"Migration failed: {e}")
            return 0

    def save_content(self, item: ContentItem) -> bool:
        """
        保存或更新内容项

        Args:
            item: 内容项

        Returns:
            是否成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 转换数据
            media_urls_json = json.dumps(item.media_urls, ensure_ascii=False)
            metadata_json = json.dumps(item.metadata, ensure_ascii=False)
            tags_json = json.dumps(item.tags, ensure_ascii=False)

            cursor.execute("""
                INSERT OR REPLACE INTO contents (
                    id, platform, url, title, content, content_html,
                    author, username, media_urls, metadata,
                    ai_summary, tags, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            """, (
                item.id,
                item.platform,
                item.url,
                item.title,
                item.content,
                item.content_html,
                item.author,
                item.username,
                media_urls_json,
                metadata_json,
                item.ai_summary,
                tags_json,
                item.status,
                item.created_at.isoformat() if item.created_at else None,
            ))

            # 更新全文搜索索引
            cursor.execute("""
                INSERT OR REPLACE INTO contents_fts (content_id, title, content, ai_summary)
                VALUES (?, ?, ?, ?)
            """, (item.id, item.title, item.content, item.ai_summary))

            conn.commit()
            logger.debug(f"Saved content: {item.id}")
            return True

        except Exception as e:
            logger.error(f"Failed to save content {item.id}: {e}")
            return False

    def get_content(self, content_id: str) -> Optional[ContentItem]:
        """
        根据 ID 获取内容项

        Args:
            content_id: 内容 ID

        Returns:
            内容项，如果不存在返回 None
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM contents WHERE id = ?", (content_id,))
        row = cursor.fetchone()

        if row:
            return self._row_to_content_item(row)
        return None

    def get_contents(
        self,
        platform: Optional[str] = None,
        status: Optional[str] = None,
        author: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
        order_by: str = "fetched_at DESC",
    ) -> List[ContentItem]:
        """
        获取内容列表

        Args:
            platform: 平台筛选
            status: 状态筛选
            author: 作者筛选
            limit: 数量限制
            offset: 偏移量
            order_by: 排序方式

        Returns:
            内容项列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        where_clauses = []
        params = []

        if platform:
            where_clauses.append("platform = ?")
            params.append(platform)
        if status:
            where_clauses.append("status = ?")
            params.append(status)
        if author:
            where_clauses.append("author = ?")
            params.append(author)

        where_sql = ""
        if where_clauses:
            where_sql = "WHERE " + " AND ".join(where_clauses)

        query = f"""
            SELECT * FROM contents
            {where_sql}
            ORDER BY {order_by}
            LIMIT ? OFFSET ?
        """
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [self._row_to_content_item(row) for row in rows]

    def search_contents(
        self,
        query: str,
        limit: int = 20,
        highlight: bool = True,
    ) -> List[Dict[str, Any]]:
        """
        全文搜索内容 (使用 SQLite FTS5)

        Args:
            query: 搜索关键词
            limit: 数量限制
            highlight: 是否高亮匹配结果

        Returns:
            搜索结果列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        # FTS5 搜索
        if highlight:
            cursor.execute("""
                SELECT
                    c.*,
                    snippet(contents_fts, 0, '<mark>', '</mark>', '...', 20) as highlighted_title,
                    snippet(contents_fts, 1, '<mark>', '</mark>', '...', 40) as highlighted_content
                FROM contents_fts
                JOIN contents c ON contents_fts.content_id = c.id
                WHERE contents_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (query, limit))
        else:
            cursor.execute("""
                SELECT c.*
                FROM contents_fts
                JOIN contents c ON contents_fts.content_id = c.id
                WHERE contents_fts MATCH ?
                ORDER BY rank
                LIMIT ?
            """, (query, limit))

        rows = cursor.fetchall()

        results = []
        for row in rows:
            item = self._row_to_content_item(row)
            result = {
                "item": item,
                "highlighted_title": row["highlighted_title"] if highlight else None,
                "highlighted_content": row["highlighted_content"] if highlight else None,
            }
            results.append(result)

        return results

    def update_status(self, content_id: str, status: str, ai_summary: Optional[str] = None) -> bool:
        """
        更新内容状态

        Args:
            content_id: 内容 ID
            status: 新状态
            ai_summary: AI 摘要（可选）

        Returns:
            是否成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            if ai_summary:
                cursor.execute("""
                    UPDATE contents
                    SET status = ?, ai_summary = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (status, ai_summary, content_id))

                # 更新全文搜索索引
                cursor.execute("""
                    UPDATE contents_fts
                    SET ai_summary = ?
                    WHERE content_id = ?
                """, (ai_summary, content_id))
            else:
                cursor.execute("""
                    UPDATE contents
                    SET status = ?, updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                """, (status, content_id))

            conn.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to update status {content_id}: {e}")
            return False

    def delete_content(self, content_id: str) -> bool:
        """
        删除内容

        Args:
            content_id: 内容 ID

        Returns:
            是否成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        try:
            # 先删除 FTS 索引
            cursor.execute("DELETE FROM contents_fts WHERE content_id = ?", (content_id,))
            # 再删除主记录
            cursor.execute("DELETE FROM contents WHERE id = ?", (content_id,))
            conn.commit()
            return True
        except Exception as e:
            logger.error(f"Failed to delete content {content_id}: {e}")
            return False

    def get_stats(self) -> Dict[str, Any]:
        """
        获取统计信息

        Returns:
            统计数据字典
        """
        conn = self._get_connection()
        cursor = conn.cursor()

        stats = {}

        # 总数量
        cursor.execute("SELECT COUNT(*) FROM contents")
        stats["total"] = cursor.fetchone()[0]

        # 按平台统计
        cursor.execute("SELECT platform, COUNT(*) FROM contents GROUP BY platform")
        stats["by_platform"] = dict(cursor.fetchall())

        # 按状态统计
        cursor.execute("SELECT status, COUNT(*) FROM contents GROUP BY status")
        stats["by_status"] = dict(cursor.fetchall())

        # 最近7天新增
        cursor.execute("""
            SELECT DATE(fetched_at), COUNT(*)
            FROM contents
            WHERE fetched_at >= date('now', '-7 days')
            GROUP BY DATE(fetched_at)
        """)
        stats["recent"] = dict(cursor.fetchall())

        return stats

    def _row_to_content_item(self, row: sqlite3.Row) -> ContentItem:
        """Convert database row to ContentItem"""
        return ContentItem(
            id=row["id"],
            url=row["url"],
            title=row["title"],
            content=row["content"] or "",
            content_html=row["content_html"] if "content_html" in row.keys() else None,
            author=row["author"] or "",
            username=row["username"],
            platform=row["platform"],
            media_urls=json.loads(row["media_urls"] or "[]"),
            metadata=json.loads(row["metadata"] or "{}"),
            ai_summary=row["ai_summary"],
            tags=json.loads(row["tags"] or "[]"),
            status=row["status"],
            created_at=datetime.fromisoformat(row["created_at"]) if row["created_at"] else None,
            fetched_at=datetime.fromisoformat(row["fetched_at"]) if row["fetched_at"] else datetime.now(),
        )


# 全局数据库实例
def get_db(db_path: str = "knowledge.db") -> Database:
    """获取数据库实例"""
    return Database(db_path)
