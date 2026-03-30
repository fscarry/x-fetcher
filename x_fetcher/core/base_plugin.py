"""
X Fetcher - 插件化内容抓取框架
"""

from typing import Optional, List
from dataclasses import dataclass, field
from datetime import datetime
from abc import ABC, abstractmethod
import re


@dataclass
class ContentItem:
    """内容项数据类 - 标准化所有数据源的内容格式"""
    id: str
    url: str
    title: Optional[str]
    content: str
    author: str
    username: Optional[str] = None
    content_html: Optional[str] = None
    platform: str = "unknown"
    media_urls: List[str] = field(default_factory=list)
    metadata: dict = field(default_factory=dict)
    created_at: Optional[datetime] = None
    fetched_at: datetime = field(default_factory=datetime.now)
    ai_summary: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    status: str = "pending"  # pending/fetched/processed/archived/error

    def to_dict(self) -> dict:
        """Convert to dict for serialization"""
        return {
            "id": self.id,
            "url": self.url,
            "title": self.title,
            "content": self.content,
            "content_html": self.content_html,
            "author": self.author,
            "username": self.username,
            "platform": self.platform,
            "media_urls": self.media_urls,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "fetched_at": self.fetched_at.isoformat(),
            "ai_summary": self.ai_summary,
            "tags": self.tags,
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ContentItem":
        """Create instance from dict"""
        return cls(
            id=data["id"],
            url=data["url"],
            title=data.get("title"),
            content=data.get("content", ""),
            content_html=data.get("content_html"),
            author=data.get("author", ""),
            username=data.get("username"),
            platform=data.get("platform", "unknown"),
            media_urls=data.get("media_urls", []),
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else None,
            fetched_at=datetime.fromisoformat(data["fetched_at"]) if data.get("fetched_at") else datetime.now(),
            ai_summary=data.get("ai_summary"),
            tags=data.get("tags", []),
            status=data.get("status", "pending"),
        )


class BasePlugin(ABC):
    """
    插件基类 - 所有内容抓取插件必须继承此类

    示例:
        class XTwitterPlugin(BasePlugin):
            name = "x_twitter"
            version = "1.0.0"
            display_name = "X (Twitter)"
            supported_patterns = [
                r"https?://(?:x\.com|twitter\.com)/\w+/status/\d+",
            ]

            def can_handle(self, url: str) -> bool:
                return any(re.match(pattern, url) for pattern in self.supported_patterns)

            def fetch(self, url: str) -> ContentItem:
                # 实现抓取逻辑
                pass

            def fetch_batch(self, cursor: Optional[str] = None) -> tuple[List[ContentItem], Optional[str]]:
                # 实现批量抓取（如书签同步）
                pass
    """

    # 插件元数据
    name: str = ""  # 唯一标识，如 "x_twitter"
    version: str = "1.0.0"
    display_name: str = ""  # 显示名称，如 "X (Twitter)"
    description: str = ""
    supported_patterns: List[str] = []  # URL 匹配正则表达式列表

    # 功能标记
    supports_single_fetch: bool = True  # 支持单条抓取
    supports_batch_fetch: bool = False  # 支持批量抓取（如书签）
    supports_bookmarks: bool = False  # 支持书签同步

    def __init__(self, config: Optional[dict] = None):
        """
        初始化插件

        Args:
            config: 插件配置字典
        """
        self.config = config or {}
        self._session = None  # requests.Session 实例（延迟初始化）

    @abstractmethod
    def can_handle(self, url: str) -> bool:
        """
        判断该插件是否能处理指定的 URL

        Args:
            url: 待抓取的 URL

        Returns:
            True 如果该插件能处理此 URL
        """
        pass

    @abstractmethod
    def fetch(self, url: str) -> ContentItem:
        """
        抓取单个 URL 的内容

        Args:
            url: 待抓取的 URL

        Returns:
            ContentItem 内容项

        Raises:
            PluginError: 抓取失败时抛出
        """
        pass

    def fetch_batch(
        self, cursor: Optional[str] = None, limit: int = 20
    ) -> tuple[List[ContentItem], Optional[str]]:
        """
        批量抓取内容（如书签同步）

        默认实现抛出 NotImplementedError
        支持批量抓取的插件需要重写此方法

        Args:
            cursor: 分页游标
            limit: 每页数量

        Returns:
            (内容项列表, 下一页游标)

        Raises:
            NotImplementedError: 如果不支持批量抓取
        """
        raise NotImplementedError(f"Plugin {self.name} does not support batch fetch")

    def get_session(self):
        """
        获取或创建 requests.Session 实例

        Returns:
            requests.Session 实例
        """
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers.update(self._get_default_headers())
        return self._session

    def _get_default_headers(self) -> dict:
        """
        获取默认 HTTP 请求头

        Returns:
            默认请求头字典
        """
        return {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/html, */*",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
            "Accept-Encoding": "gzip, deflate, br",
        }

    def health_check(self) -> bool:
        """
        检查插件健康状态

        Returns:
            True 如果插件可用
        """
        return True

    def validate_config(self) -> tuple[bool, Optional[str]]:
        """
        验证插件配置

        Returns:
            (是否有效, 错误信息)
        """
        return True, None

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name='{self.name}', version='{self.version}')>"


class PluginError(Exception):
    """插件异常基类"""
    pass


class FetchError(PluginError):
    """抓取失败异常"""
    def __init__(self, message: str, url: Optional[str] = None, status_code: Optional[int] = None):
        super().__init__(message)
        self.url = url
        self.status_code = status_code


class ParseError(PluginError):
    """解析失败异常"""
    pass


class AuthError(PluginError):
    """认证失败异常"""
    pass


class RateLimitError(PluginError):
    """速率限制异常"""
    def __init__(self, message: str, retry_after: Optional[int] = None):
        super().__init__(message)
        self.retry_after = retry_after  # 建议重试等待秒数
