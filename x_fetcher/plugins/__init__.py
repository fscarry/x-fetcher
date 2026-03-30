"""
X Fetcher - 内置插件集
"""

from .x_twitter import XTwitterPlugin
from .reddit import RedditPlugin

__all__ = [
    "XTwitterPlugin",
    "RedditPlugin",
]