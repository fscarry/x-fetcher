"""
X Fetcher - 多平台内容抓取工具 v2.0

新版特性:
- 插件化架构
- 异步任务队列
- 全文搜索
- 现代化 CLI
"""

__version__ = "2.0.0"
__author__ = "X Fetcher Team"

from .core import (
    BasePlugin,
    ContentItem,
    registry,
    Database,
)

__all__ = [
    "__version__",
    "BasePlugin",
    "ContentItem",
    "registry",
    "Database",
]