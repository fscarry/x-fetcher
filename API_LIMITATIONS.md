# X Fetcher v2.0 - 外部 API 限制说明

## 概述

X Fetcher 依赖第三方 API 和网站来获取内容。由于这些平台的限制，部分功能可能受限。

---

## 1. X (Twitter) 抓取限制

### 问题描述

**错误信息:**
```
FetchError: All fetch methods failed for https://x.com/...
```

**根本原因:**
X (Twitter) 已停止公开 API 访问，现有方法受限：

| 方法 | 状态 | 说明 |
|------|------|------|
| **fxtwitter API** | 不稳定 | 第三方服务，可能限制或失效 |
| **syndication API** | 有限 | 仅支持部分公开推文 |
| **v1.1 API** | 需要认证 | 需要 OAuth 和开发者账号 |
| **GraphQL API** | 需要 Cookie | 仅登录用户可用 |

### 解决方案

#### 方案 A: 使用浏览器 Cookie（推荐）

**适用场景:** 抓取自己的书签或已登录可访问内容

**实现方式:**
```python
from x_fetcher.plugins.x_twitter import XTwitterPlugin

plugin = XTwitterPlugin({
    "bookmarks_query_id": "your_query_id"
})

# 从 Firefox 自动获取 Cookie
# 确保已在浏览器登录 x.com
items, cursor = plugin.fetch_batch(limit=20)
```

**限制:**
- 需要保持浏览器登录状态
- Query ID 可能过期，需要更新
- 受速率限制

#### 方案 B: 使用 Twitter API v2

**适用场景:** 生产环境、大量数据抓取

**实现方式:**
```python
import tweepy

client = tweepy.Client(
    bearer_token="YOUR_BEARER_TOKEN",
    consumer_key="YOUR_API_KEY",
    consumer_secret="YOUR_API_SECRET"
)

# 获取推文
tweet = client.get_tweet(id="1898699310151278884")
```

**限制:**
- 需要 Twitter Developer Account
- 有 API 调用限额（免费版：1500/月）
- 需要申请权限

#### 方案 C: 使用第三方服务

**服务列表:**

| 服务 | 价格 | 稳定性 |
|------|------|--------|
| **TweetPik** | 免费/付费 | 中等 |
| **SocialData** | 付费 | 高 |
| **RapidAPI Twitter** | 免费/付费 | 中等 |

**实现方式:**
```python
import requests

# 使用 RapidAPI
headers = {
    "X-RapidAPI-Key": "your_key",
    "X-RapidAPI-Host": "twitter154.p.rapidapi.com"
}

url = "https://twitter154.p.rapidapi.com/tweet/details"
query = {"tweet_id": "1898699310151278884"}

response = requests.get(url, headers=headers, params=query)
data = response.json()
```

---

## 2. Reddit 抓取限制

### 问题描述

**错误信息:**
```
FetchError: All fetch methods failed
Reddit API: 403 Forbidden
```

**根本原因:**
Reddit 在 2023 年后加强了反爬虫措施：

| 方法 | 状态 | 说明 |
|------|------|------|
| **JSON API (.json)** | 受限 | 需要特殊请求头 |
| **old.reddit.com** | 受限 | 部分可用 |
| **PRAW** | 可用 | 官方 Python 库，有限额 |
| **Reddit API** | 需要认证 | OAuth 应用 |

### 解决方案

#### 方案 A: 使用 PRAW（推荐）

**安装:**
```bash
pip install praw
```

**使用:**
```python
import praw

reddit = praw.Reddit(
    client_id="your_client_id",
    client_secret="your_client_secret",
    user_agent="XFetcher/2.0"
)

# 获取帖子
submission = reddit.submission(url="https://www.reddit.com/r/learnpython/comments/...")
print(submission.title)
print(submission.selftext)
```

**限制:**
- 需要 Reddit 应用注册
- API 限额：60/分钟（读取）

#### 方案 B: 修改请求头

**当前代码:**
```python
headers = {
    "User-Agent": "XFetcher/2.0"
}
```

**建议修改:**
```python
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "DNT": "1",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}

# 使用 Session 保持 cookies
session = requests.Session()
response = session.get(url, headers=headers)
```

**成功率:** 约 60%，仍可能被拦截

#### 方案 C: 使用 Reddit 数据集

**适用场景:** 不需要实时数据

**来源:**
- Pushshift API（现在受限）
- Academic datasets
- Monthly dumps

---

## 3. 通用解决方案

### 代理配置

```python
# 在代码中设置代理
import os
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

# 或在 .env 文件中
# HTTP_PROXY=http://127.0.0.1:10808
# HTTPS_PROXY=http://127.0.0.1:10808
```

### 速率限制处理

```python
from x_fetcher.core.tasks import fetch_content_task

# 使用异步任务队列，自动重试
fetch_content_task.apply_async(
    args=[url],
    countdown=60,  # 延迟60秒
    retry_policy={
        "max_retries": 3,
        "interval_start": 60,
        "interval_step": 60,
        "interval_max": 300,
    }
)
```

### 备用抓取策略

```python
class FallbackFetcher:
    def fetch(self, url):
        # 方法1: 主 API
        try:
            return self.fetch_primary(url)
        except:
            pass

        # 方法2: 备用 API
        try:
            return self.fetch_backup(url)
        except:
            pass

        # 方法3: 使用 Archive.org
        try:
            return self.fetch_archive(url)
        except:
            pass

        raise FetchError("All methods failed")
```

---

## 4. 推荐方案总结

| 平台 | 推荐方案 | 复杂度 | 稳定性 |
|------|----------|--------|--------|
| **X/Twitter** | 浏览器 Cookie + GraphQL | 中 | 高 |
| **X/Twitter** | Twitter API v2 | 高 | 高 |
| **Reddit** | PRAW + OAuth | 中 | 高 |
| **Reddit** | 修改请求头 | 低 | 中 |
| **通用** | 代理 + 重试 | 低 | 中 |

---

## 5. 实施计划

### 短期（1周内）

1. **更新 Reddit 插件**
   ```python
   # 修改 plugins/reddit/__init__.py
   headers = {
       "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
       # ... 更多头信息
   }
   ```

2. **添加 PRAW 支持**
   ```bash
   pip install praw
   ```

3. **配置代理**
   ```bash
   # 在 .env 中配置
   HTTP_PROXY=http://127.0.0.1:10808
   HTTPS_PROXY=http://127.0.0.1:10808
   ```

### 中期（1个月内）

1. **实现 Twitter API v2 支持**
   - 注册开发者账号
   - 添加 OAuth 认证流程

2. **添加更多数据源**
   - YouTube (youtube-dl)
   - Substack (RSS)
   - Medium (API)

### 长期（3个月内）

1. **开发通用抓取框架**
   - 自动重试机制
   - 多代理轮换
   - 验证码处理

2. **Web UI 管理**
   - API 密钥配置
   - 抓取任务管理
   - 状态监控

---

## 6. 当前建议

### 对于个人用户

1. **使用浏览器 Cookie 方式**
   - 登录 x.com 和 Reddit
   - 运行书签同步功能
   - 大多数内容可正常获取

2. **定期更新**
   - Query ID 可能过期
   - Cookie 可能失效

### 对于开发者

1. **申请官方 API**
   - Twitter Developer Account
   - Reddit App Registration

2. **使用代理池**
   - 避免 IP 被封
   - 提高成功率

---

## 7. 相关资源

- **Twitter Developer:** https://developer.twitter.com
- **Reddit Apps:** https://www.reddit.com/prefs/apps
- **PRAW 文档:** https://praw.readthedocs.io/
- **Requests 代理:** https://requests.readthedocs.io/

---

## 8. 代码示例

### 完整的 Reddit 抓取（使用 PRAW）

```python
# x_fetcher/plugins/reddit_praw.py
import praw
from x_fetcher.core import BasePlugin, ContentItem

class RedditPrawPlugin(BasePlugin):
    name = "reddit_praw"
    display_name = "Reddit (PRAW)"

    def __init__(self, config):
        super().__init__(config)
        self.reddit = praw.Reddit(
            client_id=config.get("client_id"),
            client_secret=config.get("client_secret"),
            user_agent="XFetcher/2.0"
        )

    def fetch(self, url):
        submission = self.reddit.submission(url=url)
        return ContentItem(
            id=submission.id,
            url=url,
            title=submission.title,
            content=submission.selftext,
            author=submission.author.name if submission.author else "deleted",
            platform="reddit",
            media_urls=[submission.url] if not submission.is_self else [],
        )
```

### 使用方式

```python
from x_fetcher.core import registry
from x_fetcher.plugins.reddit_praw import RedditPrawPlugin

# 注册插件
registry.register(RedditPrawPlugin({
    "client_id": "your_id",
    "client_secret": "your_secret"
}))

# 抓取
plugin = registry.get_plugin("reddit_praw")
content = plugin.fetch("https://www.reddit.com/r/...")
```
