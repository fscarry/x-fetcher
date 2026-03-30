"""
X (Twitter) 插件
抓取 X/Twitter 推文和书签
"""

import re
import os
import json
import time
import tempfile
import shutil
import sqlite3
import glob
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime

import requests

from ...core.base_plugin import BasePlugin, ContentItem, FetchError, AuthError, RateLimitError


class XTwitterPlugin(BasePlugin):
    """X (Twitter) 内容抓取插件"""

    name = "x_twitter"
    version = "2.0.0"
    display_name = "X (Twitter)"
    description = "抓取 X/Twitter 推文、长文章和书签"
    supported_patterns = [
        r"https?://(?:x\.com|twitter\.com)/\w+/status/\d+",
        r"https?://(?:x\.com|twitter\.com)/i/status/\d+",
    ]

    supports_single_fetch = True
    supports_batch_fetch = True
    supports_bookmarks = True

    # Twitter API 常量
    TWITTER_BEARER_TOKEN = "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"
    DEFAULT_BOOKMARKS_QUERY_ID = "j5KExFXtSWj8HjRui17ydA"
    DEFAULT_TWEET_RESULT_QUERY_ID = "sBoAB5nqJTOyR9sZ5qVLsw"

    def __init__(self, config: Optional[dict] = None):
        """
        初始化 X/Twitter 插件

        Args:
            config: 配置字典，可包含:
                - bookmarks_query_id: 书签 Query ID
                - proxy: 代理设置
        """
        super().__init__(config)
        self.bookmarks_query_id = config.get("bookmarks_query_id", self.DEFAULT_BOOKMARKS_QUERY_ID) if config else self.DEFAULT_BOOKMARKS_QUERY_ID
        self.proxy = config.get("proxy") if config else None
        self._cookies: Optional[Dict[str, str]] = None

    def can_handle(self, url: str) -> bool:
        """检查是否能处理该 URL"""
        return any(re.match(pattern, url) for pattern in self.supported_patterns)

    def fetch(self, url: str) -> ContentItem:
        """
        抓取单条推文

        Args:
            url: 推文 URL

        Returns:
            ContentItem 内容项

        Raises:
            FetchError: 抓取失败
        """
        tweet_id = self._extract_tweet_id(url)
        if not tweet_id:
            raise FetchError(f"Cannot extract tweet ID from URL: {url}", url=url)

        # 尝试多种抓取方式
        data = self._fetch_via_v1_api(tweet_id)
        if data:
            return self._parse_v1_response(data, url)

        data = self._fetch_via_fxtwitter(url)
        if data:
            return self._parse_fxtwitter_response(data, url)

        data = self._fetch_via_syndication(tweet_id)
        if data:
            return self._parse_syndication_response(data, url)

        raise FetchError(f"All fetch methods failed for {url}", url=url)

    def fetch_batch(
        self, cursor: Optional[str] = None, limit: int = 20
    ) -> Tuple[List[ContentItem], Optional[str]]:
        """
        批量抓取书签

        Args:
            cursor: 分页游标
            limit: 每页数量

        Returns:
            (内容项列表, 下一页游标)
        """
        cookies = self._get_browser_cookies()
        if not cookies:
            raise AuthError("Failed to get browser cookies. Please ensure you are logged in to x.com")

        items = []
        next_cursor = None

        url = f"https://x.com/i/api/graphql/{self.bookmarks_query_id}/Bookmarks"

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:147.0) Gecko/20100101 Firefox/147.0",
            "Accept": "*/*",
            "Referer": "https://x.com/i/bookmarks",
            "authorization": self.TWITTER_BEARER_TOKEN,
            "x-csrf-token": cookies.get("ct0", ""),
            "x-twitter-auth-type": "OAuth2Session",
            "x-twitter-client-language": "zh-cn",
            "x-twitter-active-user": "yes",
            "content-type": "application/json",
        }

        variables = {"count": limit, "includePromotedContent": True}
        if cursor:
            variables["cursor"] = cursor

        features = self._get_features()

        params = {
            "variables": json.dumps(variables),
            "features": json.dumps(features),
        }

        try:
            resp = requests.get(
                url, headers=headers, cookies=cookies, params=params,
                timeout=30, proxies=self._get_proxies()
            )

            if resp.status_code == 429:
                raise RateLimitError("Rate limited by Twitter API", retry_after=60)
            if resp.status_code == 404:
                raise FetchError(f"Bookmarks API 404 - Query ID may be expired: {self.bookmarks_query_id}")
            if resp.status_code == 401 or resp.status_code == 403:
                raise AuthError("Authentication failed - cookies may be expired")

            resp.raise_for_status()
            data = resp.json()

            # 解析书签数据
            items, next_cursor = self._parse_bookmarks_response(data)

        except requests.exceptions.RequestException as e:
            raise FetchError(f"Request failed: {e}")

        return items, next_cursor

    def _extract_tweet_id(self, url: str) -> Optional[str]:
        """从 URL 提取 tweet ID"""
        patterns = [
            r"(?:x\.com|twitter\.com)/\w+/status/(\d+)",
            r"(?:x\.com|twitter\.com)/\w+/statuses/(\d+)",
            r"(?:x\.com|twitter\.com)/i/status/(\d+)",
        ]
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        return None

    def _extract_username(self, url: str) -> Optional[str]:
        """从 URL 提取用户名"""
        match = re.search(r"(?:x\.com|twitter\.com)/(\w+)/status", url)
        return match.group(1) if match else None

    def _get_browser_cookies(self) -> Dict[str, str]:
        """从 Firefox 浏览器获取 Cookie"""
        if self._cookies:
            return self._cookies

        appdata = os.getenv("APPDATA", "")
        if not appdata:
            return {}

        profiles_path = os.path.join(appdata, "Mozilla", "Firefox", "Profiles")
        cookie_files = glob.glob(os.path.join(profiles_path, "*", "cookies.sqlite"))

        cookie_dict = {}

        for db_path in cookie_files:
            try:
                temp_db = tempfile.mktemp(suffix=".sqlite")
                shutil.copy2(db_path, temp_db)

                conn = sqlite3.connect(temp_db)
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT name, value FROM moz_cookies WHERE host LIKE '%x.com' OR host LIKE '%twitter.com'"
                )
                for row in cursor.fetchall():
                    cookie_dict[row[0]] = row[1]

                conn.close()
                os.remove(temp_db)
            except Exception:
                continue

        if "auth_token" in cookie_dict and "ct0" in cookie_dict:
            self._cookies = cookie_dict
            return cookie_dict

        return {}

    def _get_proxies(self) -> Optional[Dict[str, str]]:
        """获取代理设置"""
        if self.proxy:
            return {"http": self.proxy, "https": self.proxy}
        # 使用环境变量代理
        http_proxy = os.environ.get("http_proxy") or os.environ.get("HTTP_PROXY")
        https_proxy = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
        if http_proxy or https_proxy:
            return {"http": http_proxy, "https": https_proxy}
        return None

    def _get_features(self) -> Dict[str, Any]:
        """获取完整的 features 参数"""
        return {
            "rweb_video_screen_enabled": False,
            "profile_label_improvements_pcf_label_in_post_enabled": True,
            "responsive_web_profile_redirect_enabled": False,
            "rweb_tipjar_consumption_enabled": False,
            "verified_phone_label_enabled": False,
            "creator_subscriptions_tweet_preview_api_enabled": True,
            "responsive_web_graphql_timeline_navigation_enabled": True,
            "responsive_web_graphql_skip_user_profile_image_extensions_enabled": False,
            "premium_content_api_read_enabled": False,
            "communities_web_enable_tweet_community_results_fetch": True,
            "c9s_tweet_anatomy_moderator_badge_enabled": True,
            "responsive_web_grok_analyze_button_fetch_trends_enabled": False,
            "responsive_web_grok_analyze_post_followups_enabled": True,
            "responsive_web_jetfuel_frame": True,
            "responsive_web_grok_share_attachment_enabled": True,
            "responsive_web_grok_annotations_enabled": True,
            "articles_preview_enabled": True,
            "responsive_web_edit_tweet_api_enabled": True,
            "graphql_is_translatable_rweb_tweet_is_translatable_enabled": True,
            "view_counts_everywhere_api_enabled": True,
            "longform_notetweets_consumption_enabled": True,
            "responsive_web_twitter_article_tweet_consumption_enabled": True,
            "tweet_awards_web_tipping_enabled": False,
            "responsive_web_grok_show_grok_translated_post": False,
            "responsive_web_grok_analysis_button_from_backend": True,
            "post_ctas_fetch_enabled": False,
            "freedom_of_speech_not_reach_fetch_enabled": True,
            "standardized_nudges_misinfo": True,
            "tweet_with_visibility_results_prefer_gql_limited_actions_policy_enabled": True,
            "longform_notetweets_rich_text_read_enabled": True,
            "longform_notetweets_inline_media_enabled": True,
            "responsive_web_grok_image_annotation_enabled": True,
            "responsive_web_grok_imagine_annotation_enabled": True,
            "responsive_web_grok_community_note_auto_translation_is_enabled": False,
            "responsive_web_enhance_cards_enabled": False,
        }

    def _fetch_via_v1_api(self, tweet_id: str) -> Optional[Dict]:
        """通过 v1.1 API 获取推文"""
        cookies = self._get_browser_cookies()
        if not cookies:
            return None

        url = f"https://api.twitter.com/1.1/statuses/show.json?id={tweet_id}&tweet_mode=extended"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "authorization": self.TWITTER_BEARER_TOKEN,
            "x-csrf-token": cookies.get("ct0", ""),
            "x-twitter-active-user": "yes",
        }

        try:
            resp = requests.get(url, headers=headers, cookies=cookies, timeout=15, proxies=self._get_proxies())
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return None

    def _fetch_via_fxtwitter(self, url: str) -> Optional[Dict]:
        """通过 fxtwitter API 获取推文"""
        api_url = re.sub(r"(x\.com|twitter\.com)", "api.fxtwitter.com", url)
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

        try:
            resp = requests.get(api_url, headers=headers, timeout=15, proxies=self._get_proxies())
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return None

    def _fetch_via_syndication(self, tweet_id: str) -> Optional[Dict]:
        """通过 syndication API 获取推文"""
        url = f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&token=0"
        headers = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}

        try:
            resp = requests.get(url, headers=headers, timeout=10, proxies=self._get_proxies())
            if resp.status_code == 200:
                return resp.json()
        except Exception:
            pass
        return None

    def _parse_v1_response(self, data: Dict, url: str) -> ContentItem:
        """解析 v1.1 API 响应"""
        tweet_id = str(data.get("id"))
        user = data.get("user", {})
        media_list = data.get("extended_entities", {}).get("media", [])

        return ContentItem(
            id=tweet_id,
            url=url,
            title=None,
            content=data.get("full_text", "") or data.get("text", ""),
            author=user.get("name", ""),
            username=user.get("screen_name", ""),
            platform=self.name,
            media_urls=[m.get("media_url_https") for m in media_list if m.get("media_url_https")],
            metadata={"source": "official_v1", "raw": data},
            created_at=self._parse_twitter_date(user.get("created_at", "")),
        )

    def _parse_fxtwitter_response(self, data: Dict, url: str) -> ContentItem:
        """解析 fxtwitter API 响应"""
        tweet = data.get("tweet", {})
        article = tweet.get("article")
        author = tweet.get("author", {})
        tweet_id = str(tweet.get("id", ""))

        if article:
            # 长文章
            content = self._extract_article_content(article)
            return ContentItem(
                id=tweet_id,
                url=url,
                title=article.get("title"),
                content=content,
                author=author.get("name", ""),
                username=author.get("screen_name", ""),
                platform=self.name,
                media_urls=[article.get("cover_media", {}).get("media_info", {}).get("original_img_url")] if article.get("cover_media") else [],
                metadata={
                    "source": "fxtwitter",
                    "type": "article",
                    "likes": tweet.get("likes"),
                    "retweets": tweet.get("retweets"),
                    "views": tweet.get("views"),
                    "bookmarks": tweet.get("bookmarks"),
                },
                created_at=self._parse_twitter_date(article.get("created_at", "")),
            )
        else:
            # 普通推文
            return ContentItem(
                id=tweet_id,
                url=url,
                title=None,
                content=tweet.get("text", ""),
                author=author.get("name", ""),
                username=author.get("screen_name", ""),
                platform=self.name,
                media_urls=[m.get("url") for m in tweet.get("media", {}).get("all", []) if m.get("url")],
                metadata={
                    "source": "fxtwitter",
                    "type": "tweet",
                    "likes": tweet.get("likes"),
                    "retweets": tweet.get("retweets"),
                    "views": tweet.get("views"),
                },
                created_at=self._parse_twitter_date(tweet.get("created_at", "")),
            )

    def _parse_syndication_response(self, data: Dict, url: str) -> ContentItem:
        """解析 syndication API 响应"""
        tweet_id = str(data.get("id", ""))
        user = data.get("user", {})

        return ContentItem(
            id=tweet_id,
            url=url,
            title=None,
            content=data.get("text", ""),
            author=user.get("name", ""),
            username=user.get("screen_name", ""),
            platform=self.name,
            media_urls=[m.get("media_url_https") for m in data.get("mediaDetails", []) if m.get("media_url_https")],
            metadata={"source": "syndication", "raw": data},
            created_at=self._parse_twitter_date(data.get("created_at", "")),
        )

    def _parse_bookmarks_response(self, data: Dict) -> Tuple[List[ContentItem], Optional[str]]:
        """解析书签 API 响应"""
        items = []
        next_cursor = None

        try:
            instructions = (
                data.get("data", {})
                .get("bookmark_timeline_v2", {})
                .get("timeline", {})
                .get("instructions", [])
            )

            for instruction in instructions:
                if instruction.get("type") == "TimelineAddEntries":
                    entries = instruction.get("entries", [])
                    for entry in entries:
                        entry_id = entry.get("entryId", "")

                        if entry_id.startswith("cursor-bottom-"):
                            content = entry.get("content", {})
                            next_cursor = content.get("value")
                            continue
                        if entry_id.startswith("cursor-") or entry_id.startswith("separator-"):
                            continue

                        item = self._parse_bookmark_entry(entry)
                        if item:
                            items.append(item)

                elif instruction.get("type") == "TimelineAddToModule":
                    module_items = instruction.get("moduleItems", [])
                    for item in module_items:
                        entry = {"content": {"itemContent": item.get("item", {})}}
                        parsed = self._parse_bookmark_entry(entry)
                        if parsed:
                            items.append(parsed)

        except Exception:
            pass

        return items, next_cursor

    def _parse_bookmark_entry(self, entry: Dict) -> Optional[ContentItem]:
        """解析单条书签条目"""
        try:
            item_content = entry.get("content", {}).get("itemContent", {})
            tweet_results = item_content.get("tweet_results", {}).get("result", {})

            # 处理 retweet 情况
            if tweet_results.get("__typename") == "TweetWithVisibilityResults":
                tweet_results = tweet_results.get("tweet", {})

            core = tweet_results.get("core", {})
            user_results = core.get("user_results", {}).get("result", {})
            legacy = tweet_results.get("legacy", {})
            user_legacy = user_results.get("legacy", {})

            tweet_id = legacy.get("id_str") or tweet_results.get("rest_id")
            user_name = user_legacy.get("name", "")
            screen_name = user_legacy.get("screen_name", "")

            # 备用路径查找用户名
            if not user_name or not screen_name:
                alt_user_results = tweet_results.get("core", {}).get("user_results", {}).get("result", {})
                alt_user_legacy = alt_user_results.get("legacy", {})
                user_name = user_name or alt_user_legacy.get("name", "")
                screen_name = screen_name or alt_user_legacy.get("screen_name", "")

            # 提取媒体
            media_urls = []
            media_container = legacy.get("extended_entities", legacy.get("entities", {}))
            if "media" in media_container:
                for m in media_container["media"]:
                    m_url = m.get("media_url_https")
                    if m_url and m_url not in media_urls:
                        media_urls.append(m_url)

            # 检查是否是长文章
            is_article = bool(
                "article" in tweet_results
                or tweet_results.get("note_tweet")
                or tweet_results.get("is_note_tweet")
            )

            return ContentItem(
                id=str(tweet_id),
                url=f"https://x.com/{screen_name}/status/{tweet_id}" if screen_name else f"https://x.com/i/status/{tweet_id}",
                title=None,
                content=legacy.get("full_text", ""),
                author=user_name,
                username=screen_name,
                platform=self.name,
                media_urls=media_urls,
                metadata={
                    "is_article": is_article,
                    "likes": legacy.get("favorite_count", 0),
                    "retweets": legacy.get("retweet_count", 0),
                    "views": tweet_results.get("views", {}).get("count", "0"),
                },
                created_at=self._parse_twitter_date(legacy.get("created_at", "")),
            )

        except Exception:
            return None

    def _extract_article_content(self, article: Dict) -> str:
        """从长文章中提取内容"""
        content_blocks = article.get("content", {}).get("blocks", [])
        paragraphs = []

        for block in content_blocks:
            text = block.get("text", "").strip()
            block_type = block.get("type", "unstyled")

            if text:
                if block_type == "header-one":
                    paragraphs.append(f"# {text}")
                elif block_type == "header-two":
                    paragraphs.append(f"## {text}")
                elif block_type == "header-three":
                    paragraphs.append(f"### {text}")
                elif block_type == "blockquote":
                    paragraphs.append(f"> {text}")
                elif block_type == "unordered-list-item":
                    paragraphs.append(f"- {text}")
                elif block_type == "ordered-list-item":
                    paragraphs.append(f"1. {text}")
                else:
                    paragraphs.append(text)

        return "\n\n".join(paragraphs)

    def _parse_twitter_date(self, date_str: str) -> Optional[datetime]:
        """解析 Twitter 日期格式"""
        if not date_str:
            return None
        try:
            # Twitter 日期格式: "Mon Dec 25 12:30:00 +0000 2023"
            return datetime.strptime(date_str, "%a %b %d %H:%M:%S +0000 %Y")
        except ValueError:
            try:
                # ISO 格式
                return datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except ValueError:
                return None

    def health_check(self) -> bool:
        """检查插件健康状态"""
        try:
            cookies = self._get_browser_cookies()
            return "auth_token" in cookies and "ct0" in cookies
        except Exception:
            return False
