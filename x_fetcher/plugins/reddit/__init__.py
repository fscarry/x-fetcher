"""
Reddit 插件
抓取 Reddit 帖子内容
"""

import re
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime

import requests

from ...core.base_plugin import BasePlugin, ContentItem, FetchError


class RedditPlugin(BasePlugin):
    """Reddit 内容抓取插件"""

    name = "reddit"
    version = "1.0.0"
    display_name = "Reddit"
    description = "抓取 Reddit 帖子、图片和 Gallery"
    supported_patterns = [
        r"https?://(?:www\.)?reddit\.com/r/\w+/comments/[a-z0-9]+",
        r"https?://(?:www\.)?reddit\.com/comments/[a-z0-9]+",
        r"https?://redd\.it/[a-z0-9]+",
    ]

    supports_single_fetch = True
    supports_batch_fetch = False
    supports_bookmarks = False

    def __init__(self, config: Optional[dict] = None):
        """
        初始化 Reddit 插件

        Args:
            config: 配置字典
        """
        super().__init__(config)

    def can_handle(self, url: str) -> bool:
        """检查是否能处理该 URL"""
        return any(re.match(pattern, url) for pattern in self.supported_patterns)

    def fetch(self, url: str) -> ContentItem:
        """
        抓取 Reddit 帖子

        Args:
            url: Reddit 帖子 URL

        Returns:
            ContentItem 内容项

        Raises:
            FetchError: 抓取失败
        """
        post_id = self._extract_post_id(url)
        if not post_id:
            raise FetchError(f"Cannot extract post ID from URL: {url}", url=url)

        # 尝试多种抓取方式
        data = self._fetch_via_json_api(url)
        if data:
            return self._parse_post_data(data, url)

        data = self._fetch_via_old_json(url)
        if data:
            return self._parse_post_data(data, url)

        raise FetchError(f"All fetch methods failed for {url}", url=url)

    def _extract_post_id(self, url: str) -> Optional[str]:
        """从 URL 提取 Reddit 帖子 ID"""
        patterns = [
            r"reddit\.com/r/\w+/comments/([a-z0-9]+)",
            r"reddit\.com/comments/([a-z0-9]+)",
            r"redd\.it/([a-z0-9]+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def _fetch_via_json_api(self, url: str) -> Optional[Dict]:
        """通过 Reddit JSON API 获取帖子"""
        json_url = url.rstrip("/") + ".json"
        headers = {
            "User-Agent": "XFetcher/2.0 (https://github.com/x-fetcher)",
            "Accept": "application/json",
        }

        try:
            resp = requests.get(json_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    return data[0]["data"]["children"][0]["data"]
        except Exception:
            pass
        return None

    def _fetch_via_old_json(self, url: str) -> Optional[Dict]:
        """通过 old.reddit.com JSON API 获取帖子"""
        json_url = url.replace("www.reddit.com", "old.reddit.com").rstrip("/") + ".json"
        headers = {
            "User-Agent": "XFetcher/2.0 (https://github.com/x-fetcher)",
            "Accept": "application/json",
        }

        try:
            resp = requests.get(json_url, headers=headers, timeout=15)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, list) and len(data) > 0:
                    return data[0]["data"]["children"][0]["data"]
        except Exception:
            pass
        return None

    def _parse_post_data(self, data: Dict, url: str) -> ContentItem:
        """解析 Reddit 帖子数据"""
        post_id = data.get("id", "")

        # 提取图片
        media_urls = self._extract_images(data)

        # 解析创建时间 (Unix timestamp)
        created_utc = data.get("created_utc", 0)
        created_at = datetime.fromtimestamp(created_utc) if created_utc else None

        return ContentItem(
            id=post_id,
            url=url,
            title=data.get("title"),
            content=data.get("selftext", ""),
            author=data.get("author", ""),
            username=None,
            platform=self.name,
            media_urls=media_urls,
            metadata={
                "subreddit": data.get("subreddit", ""),
                "score": data.get("score", 0),
                "ups": data.get("ups", 0),
                "downs": data.get("downs", 0),
                "num_comments": data.get("num_comments", 0),
                "is_video": data.get("is_video", False),
                "over_18": data.get("over_18", False),
                "link_flair_text": data.get("link_flair_text", ""),
            },
            created_at=created_at,
        )

    def _extract_images(self, post_data: Dict) -> List[str]:
        """提取 Reddit 图片 URL"""
        images = []

        # 预览图片（单图或多图）
        preview = post_data.get("preview", {}).get("images", [])
        for img in preview:
            url = img.get("source", {}).get("url", "")
            if url:
                # 解码 &amp;
                images.append(url.replace("&amp;", "&"))

        # Gallery 图库
        gallery = post_data.get("gallery_data", {}).get("items", [])
        media_meta = post_data.get("media_metadata", {})
        for item in gallery:
            media_id = item.get("media_id")
            if media_id and media_id in media_meta:
                img_data = media_meta[media_id].get("s", {})
                url = img_data.get("u", "")
                if url:
                    images.append(url.replace("&amp;", "&"))

        # 如果是单张图片链接
        if not images and post_data.get("post_hint") == "image":
            url = post_data.get("url", "")
            if url and any(url.lower().endswith(ext) for ext in [".jpg", ".jpeg", ".png", ".gif", ".webp"]):
                images.append(url)

        return images

    def health_check(self) -> bool:
        """检查插件健康状态"""
        try:
            # 简单测试 Reddit 是否可访问
            resp = requests.head("https://www.reddit.com", timeout=5)
            return resp.status_code == 200
        except Exception:
            return False
