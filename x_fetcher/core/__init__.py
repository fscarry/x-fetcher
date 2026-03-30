"""
X Fetcher Core - 插件化内容抓取框架核心模块
"""

from .base_plugin import (
    BasePlugin,
    ContentItem,
    PluginError,
    FetchError,
    ParseError,
    AuthError,
    RateLimitError,
)

from .registry import (
    PluginRegistry,
    registry,
    auto_discover_plugins,
    get_registry,
)

from .database import (
    Database,
    get_db,
)

from .tasks import (
    app as celery_app,
    fetch_content_task,
    process_content_task,
    index_content_task,
    sync_bookmarks_task,
    get_task_status,
    revoke_task,
)

from .search import (
    SearchClient,
    get_search_client,
    search_contents,
    index_content,
)

__all__ = [
    # Base classes
    "BasePlugin",
    "ContentItem",
    # Exceptions
    "PluginError",
    "FetchError",
    "ParseError",
    "AuthError",
    "RateLimitError",
    # Registry
    "PluginRegistry",
    "registry",
    "auto_discover_plugins",
    "get_registry",
    # Database
    "Database",
    "get_db",
    # Tasks (Celery)
    "celery_app",
    "fetch_content_task",
    "process_content_task",
    "index_content_task",
    "sync_bookmarks_task",
    "get_task_status",
    "revoke_task",
    # Search
    "SearchClient",
    "get_search_client",
    "search_contents",
    "index_content",
]