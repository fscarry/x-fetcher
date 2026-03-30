# Twitter (X) API v2 申请完整指南

## 概述

Twitter (现称为 X) 提供多个层级的 API 访问，从免费的基础版到付费的企业版。

## 申请流程概览

```
1. 创建 Twitter 账号 → 2. 申请 Developer Account → 3. 创建 App → 4. 获取密钥 → 5. 开始使用
```

---

## 第一步：准备工作

### 1.1 账号要求

| 项目 | 要求 |
|------|------|
| **Twitter 账号** | 必须是真实账号，建议使用个人主账号 |
| **邮箱验证** | 需要验证邮箱 |
| **手机号验证** | 需要绑定手机号 |
| **账号年龄** | 建议至少 30 天以上 |
| **资料完整** | 头像、简介、封面图 |
| **活跃度** | 有历史推文活动 |

### 1.2 提高通过率的建议

**账号优化：**
- 使用真实头像（真人照片）
- 填写详细的个人简介
- 发布一些推文（至少 5-10 条）
- 关注一些技术账号
- 绑定 GitHub/网站链接

**申请理由准备（英文）：**
- 说明你的项目目的
- 强调遵守 Twitter 政策
- 说明数据使用方式
- 强调不会滥用 API

---

## 第二步：申请 Developer Account

### 2.1 访问申请页面

```
网址: https://developer.twitter.com/en/portal/products/essential
```

### 2.2 选择 API 层级

Twitter 提供以下几种层级：

| 层级 | 价格 | 每月限额 | 适用场景 |
|------|------|----------|----------|
| **Essential** | 免费 | 1500 tweets/month | 个人学习、小规模项目 |
| **Elevated** | 免费 | 3000 tweets/month | 中等规模应用 |
| **Basic** | $100/month | 10000 tweets/month | 商业应用 |
| **Pro** | $5000/month | 1M tweets/month | 大规模应用 |

**建议：** 从 **Essential** 开始申请，通过后可升级到 Elevated。

### 2.3 填写申请表

**表单字段示例：**

```
**What is your use case?** (使用场景)

I am building a personal knowledge management tool that allows users
to bookmark and organize tweets for later reading. The app will:
- Fetch tweet content for personal bookmarking only
- Store data locally on user's device
- Not redistribute or publicly display tweet data
- Comply with all Twitter API policies and guidelines
- Use API only for authenticated user's own content

**How will you analyze Twitter data?** (数据分析方式)

The application will:
- Extract tweet text and metadata for personal organization
- Generate AI summaries using local LLM models
- Allow full-text search within user's own bookmarks
- Categorize tweets using local machine learning
- All processing happens on user's local machine

**Will your app analyze Twitter data?** (是否分析数据)

Yes, for personal use only. The analysis includes:
- Content summarization (local AI)
- Tag categorization (local ML)
- Sentiment analysis (optional, local processing)
- All data remains on user's device

**What countries will your app be available in?** (应用地区)

Initially: United States, United Kingdom, Canada, Australia, Germany, France

**Terms of Service compliance:**

✓ I agree to Twitter's Developer Agreement and Policy
✓ I understand API rate limits and usage restrictions
✓ I will not use API to spam or harass users
✓ I will implement proper error handling and retry logic
```

---

## 第三步：审核流程

### 3.1 审核时间

| 情况 | 时间 |
|------|------|
| **自动通过** | 即时 - 几分钟 |
| **人工审核** | 1-3 个工作日 |
| **需要补充材料** | 3-7 个工作日 |
| **被拒绝申诉** | 额外 3-5 个工作日 |

### 3.2 审核状态查看

```
登录地址: https://developer.twitter.com/en/portal/dashboard
```

状态包括：
- `Pending` - 审核中
- `Approved` - 已通过
- `Needs Review` - 需要补充材料
- `Rejected` - 被拒绝

### 3.3 常见被拒绝原因

| 原因 | 解决方法 |
|------|----------|
| 账号太新 | 等 30 天后重新申请 |
| 资料不完整 | 完善个人资料后重新申请 |
| 使用场景不清晰 | 提供更详细的英文说明 |
| 涉及敏感用途 | 修改使用场景描述 |
| 地区限制 | 检查你所在地区是否支持 |

---

## 第四步：创建 App

### 4.1 创建项目

```
Dashboard → Projects & Apps → Create Project
```

**项目信息：**
- **Project Name**: `XFetcher-Personal`
- **Description**: `Personal bookmark management tool`
- **Use Case**: `Personal use / Learning`

### 4.2 创建 App

```
Project → Create App
```

**App 设置：**

```yaml
App Name: "XFetcher-v2"
Description: "Personal X content bookmarking tool"
Website URL: "https://github.com/yourusername/x-fetcher"
Callback URLs:
  - http://localhost:8000/callback  # 本地开发
  - http://127.0.0.1:8000/callback
Terms of Service: "https://yourdomain.com/terms"
Privacy Policy: "https://yourdomain.com/privacy"
```

### 4.3 获取 API 密钥

创建后会获得：

```python
# 保存这些密钥！只能查看一次

API_KEY = "your_api_key_here"
API_KEY_SECRET = "your_api_secret_here"
BEARER_TOKEN = "your_bearer_token_here"

# OAuth 2.0 (如果需要用户授权)
CLIENT_ID = "your_client_id"
CLIENT_SECRET = "your_client_secret"
```

---

## 第五步：使用 API

### 5.1 Python 示例代码

```python
import tweepy

# 认证
client = tweepy.Client(
    bearer_token="YOUR_BEARER_TOKEN",
    consumer_key="YOUR_API_KEY",
    consumer_secret="YOUR_API_SECRET",
    wait_on_rate_limit=True  # 自动等待速率限制
)

# 获取单条推文
tweet = client.get_tweet(
    id="1898699310151278884",
    tweet_fields=["created_at", "author_id", "public_metrics", "text"]
)

print(f"Content: {tweet.data.text}")
print(f"Author: {tweet.data.author_id}")
print(f"Created: {tweet.data.created_at}")
print(f"Metrics: {tweet.data.public_metrics}")

# 获取用户时间线
user = client.get_user(username="elonmusk")
tweets = client.get_users_tweets(
    id=user.data.id,
    max_results=10,  # 最多 100
    tweet_fields=["created_at", "text"]
)

for tweet in tweets.data:
    print(f"{tweet.created_at}: {tweet.text[:50]}...")
```

### 5.2 速率限制

| 端点 | Essential | Elevated |
|------|-----------|----------|
| `GET /2/tweets/:id` | 25/15min | 900/15min |
| `GET /2/users/:id/tweets` | 25/15min | 1500/15min |
| `GET /2/tweets/search/recent` | 25/15min | 450/15min |

### 5.3 升级到 Elevated

Essential 通过后，可以申请 Elevated：

```
Dashboard → Products → Elevated → Apply
```

**升级理由示例：**

```
I need Elevated access to:
- Support more active users (increased from testing phase)
- Access full archive search capability
- Implement user authentication flows
- Build more comprehensive bookmark features

Current Essential limits (1500/month) are not sufficient
for personal use with moderate bookmark activity.
```

---

## 第六步：集成到 X Fetcher

### 6.1 添加配置文件

创建 `.env` 文件：

```bash
# Twitter API v2
TWITTER_BEARER_TOKEN=your_bearer_token
TWITTER_API_KEY=your_api_key
TWITTER_API_SECRET=your_api_secret
TWITTER_CLIENT_ID=your_client_id
TWITTER_CLIENT_SECRET=your_client_secret
```

### 6.2 创建 Twitter API 插件

```python
# x_fetcher/plugins/twitter_api.py
import tweepy
from x_fetcher.core import BasePlugin, ContentItem
from datetime import datetime

class TwitterAPIPlugin(BasePlugin):
    name = "twitter_api"
    version = "2.0.0"
    display_name = "Twitter API v2"
    description = "Fetch tweets using official Twitter API v2"
    supported_patterns = [
        r"https?://(?:x\.com|twitter\.com)/\w+/status/(\d+)",
    ]

    supports_single_fetch = True
    supports_batch_fetch = True
    supports_bookmarks = False

    def __init__(self, config):
        super().__init__(config)
        self.client = tweepy.Client(
            bearer_token=config.get("bearer_token"),
            consumer_key=config.get("api_key"),
            consumer_secret=config.get("api_secret"),
            wait_on_rate_limit=True
        )

    def can_handle(self, url: str) -> bool:
        return any(re.match(pattern, url) for pattern in self.supported_patterns)

    def fetch(self, url: str) -> ContentItem:
        """Fetch single tweet"""
        # Extract tweet ID
        match = re.search(r"/status/(\d+)", url)
        if not match:
            raise FetchError(f"Cannot extract tweet ID from {url}")

        tweet_id = match.group(1)

        # Fetch from API
        tweet = self.client.get_tweet(
            id=tweet_id,
            tweet_fields=["created_at", "author_id", "public_metrics",
                         "text", "attachments", "entities"],
            expansions=["author_id"],
            user_fields=["username", "name"]
        )

        if not tweet or not tweet.data:
            raise FetchError(f"Tweet not found: {tweet_id}")

        # Get author info
        author = None
        if tweet.includes and "users" in tweet.includes:
            author = tweet.includes["users"][0]

        # Extract media URLs
        media_urls = []
        if tweet.data.attachments and "media_keys" in tweet.data.attachments:
            # Media fetching would require additional API calls
            pass

        return ContentItem(
            id=str(tweet.data.id),
            url=url,
            title=None,
            content=tweet.data.text,
            author=author.name if author else "Unknown",
            username=author.username if author else "unknown",
            platform=self.name,
            media_urls=media_urls,
            metadata={
                "metrics": tweet.data.public_metrics,
                "entities": tweet.data.entities,
            },
            created_at=tweet.data.created_at,
        )

    def fetch_batch(self, cursor=None, limit=100):
        """Fetch user's timeline (requires user auth)"""
        # Implementation for fetching timeline
        pass
```

### 6.3 注册插件

```python
from x_fetcher.core import registry
from x_fetcher.plugins.twitter_api import TwitterAPIPlugin

# Load config from env
import os
from dotenv import load_dotenv

load_dotenv()

# Register plugin
registry.register(TwitterAPIPlugin({
    "bearer_token": os.getenv("TWITTER_BEARER_TOKEN"),
    "api_key": os.getenv("TWITTER_API_KEY"),
    "api_secret": os.getenv("TWITTER_API_SECRET"),
}))
```

---

## 第七步：常见问题

### Q: 申请被拒绝怎么办？

**A:** 可以重新申请，注意：
1. 等待至少 7 天
2. 完善账号资料
3. 修改使用场景描述
4. 使用英文填写

### Q: 如何提高通过率？

**A:**
1. 使用真实个人账号
2. 账号有历史活动
3. 使用场景具体、合理
4. 强调个人/学习用途
5. 承诺遵守政策

### Q: Essential 不够用怎么办？

**A:**
1. 申请 Elevated（免费）
2. 优化代码减少 API 调用
3. 实现本地缓存
4. 考虑 Basic 付费版

### Q: API 调用超限怎么办？

**A:**
1. 实现请求队列
2. 添加缓存机制
3. 升级 API 层级
4. 使用多个账号（需遵守规则）

---

## 第八步：遵守规则

### Twitter API 使用限制

**禁止行为：**
- ❌ 抓取非公开内容
- ❌ 绕过速率限制
- ❌ 分享 API 密钥
- ❌ 用于垃圾邮件
- ❌ 出售数据
- ❌ 实时监控大规模用户

**允许行为：**
- ✅ 抓取公开推文
- ✅ 个人学习和研究
- ✅ 分析自己账号数据
- ✅ 书签和归档（个人使用）

### 最佳实践

1. **实现指数退避**
   ```python
   import time

   def fetch_with_retry(func, max_retries=3):
       for i in range(max_retries):
           try:
               return func()
           except tweepy.TooManyRequests:
               wait = 2 ** i * 60  # 1min, 2min, 4min
               time.sleep(wait)
       raise Exception("Max retries exceeded")
   ```

2. **本地缓存**
   ```python
   # Cache results to reduce API calls
   cache = {}

   def get_tweet_cached(tweet_id):
       if tweet_id in cache:
           return cache[tweet_id]

       tweet = client.get_tweet(tweet_id)
       cache[tweet_id] = tweet
       return tweet
   ```

3. **错误处理**
   ```python
   try:
       tweet = client.get_tweet(id)
   except tweepy.NotFoundError:
       # Tweet deleted or private
       return None
   except tweepy.ForbiddenError:
       # Suspended or protected
       return None
   except tweepy.TooManyRequests:
       # Rate limited
       time.sleep(900)  # Wait 15 minutes
   ```

---

## 资源链接

- **Twitter Developer Portal**: https://developer.twitter.com
- **API Documentation**: https://developer.twitter.com/en/docs/twitter-api
- **Tweepy Docs**: https://docs.tweepy.org/
- **Community Forum**: https://twittercommunity.com/

---

## 总结

申请 Twitter Developer Account 的关键点：

1. **准备真实账号** - 完善资料，有历史活动
2. **清晰的使用场景** - 英文描述，强调个人用途
3. **遵守规则** - 不滥用，不违反政策
4. **耐心等待** - 审核可能需要几天
5. **从 Essential 开始** - 通过后再申请 Elevated

**预计时间：**
- 账号准备：1-3 天
- 申请提交：10 分钟
- 审核等待：1-7 天
- 总计：约 1-2 周

Good luck! 🚀
