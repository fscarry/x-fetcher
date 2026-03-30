#!/usr/bin/env python3
"""
X/Twitter 和 Reddit 帖子内容抓取工具
支持平台:
  - X/Twitter: 普通推文、X Article 长文章
  - Reddit: 帖子内容、图片、Gallery
用法: python fetch_x.py <url> [--md] [--output dir]
"""

import sys
import re
import json
import os
import time
import requests
from urllib.parse import urlparse

# 注入代理设置以便网络连通
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

def extract_tweet_id(url):
    """从 URL 提取 tweet ID"""
    patterns = [
        r'(?:x\.com|twitter\.com)/\w+/status/(\d+)',
        r'(?:x\.com|twitter\.com)/\w+/statuses/(\d+)',
        r'(?:x\.com|twitter\.com)//status/(\d+)',  # 支持缺失用户名的 URL
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def extract_username(url):
    """从 URL 提取用户名"""
    match = re.search(r'(?:x\.com|twitter\.com)/(\w+)/status', url)
    return match.group(1) if match else None

def fetch_via_fxtwitter(url):
    """通过 fxtwitter API 获取内容"""
    api_url = re.sub(r'(x\.com|twitter\.com)', 'api.fxtwitter.com', url)
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    try:
        resp = requests.get(api_url, headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"  fxtwitter 错误: {e}", file=sys.stderr)
    return None

def fetch_via_syndication(tweet_id):
    """通过 X 的 syndication API 获取内容"""
    url = f"https://cdn.syndication.twimg.com/tweet-result?id={tweet_id}&token=0"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    try:
        resp = requests.get(url, headers=headers, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"  syndication 错误: {e}", file=sys.stderr)
    return None

def fetch_via_v1_api(tweet_id):
    """通过 X 的官方 v1.1 API 获取推文（需要本地浏览器登录凭证）"""
    from bookmarks import get_browser_cookies, TWITTER_BEARER_TOKEN
    import json
    
    cookies = get_browser_cookies()
    if not cookies:
        print("  ❌ v1.1 API: 未获取到有效的浏览器身份凭证", file=sys.stderr)
        return None
        
    url = f"https://api.twitter.com/1.1/statuses/show.json?id={tweet_id}&tweet_mode=extended"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "x-twitter-active-user": "yes",
    }
    
    try:
        resp = requests.get(url, headers=headers, cookies=cookies, timeout=15)
        if resp.status_code == 200:
            return resp.json()
        print(f"  ❌ v1.1 API 请求失败，状态码: {resp.status_code}，响应: {resp.text[:300]}", file=sys.stderr)
    except Exception as e:
        print(f"  ❌ v1.1 API 请求异常: {e}", file=sys.stderr)
    return None

def extract_article_content(article):
    """从 X Article 中提取完整内容"""
    if not article:
        return None

    content_blocks = article.get("content", {}).get("blocks", [])

    # 拼接所有文本块
    paragraphs = []
    for block in content_blocks:
        text = block.get("text", "").strip()
        block_type = block.get("type", "unstyled")

        if text:
            # 根据类型添加格式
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

def format_output(data, source):
    """格式化输出"""
    result = {
        "source": source,
        "success": True,
        "type": "tweet",
        "content": {}
    }

    if source == "fxtwitter":
        tweet = data.get("tweet", {})
        article = tweet.get("article")

        if article:
            # X Article 长文章
            # 提取内嵌图片
            media_entities = article.get("media_entities", [])
            embedded_images = []
            for m in media_entities:
                media_info = m.get("media_info", {})
                url = media_info.get("original_img_url") or media_info.get("url", "")
                if url:
                    embedded_images.append({
                        "media_id": m.get("media_id", ""),
                        "url": url
                    })

            result["type"] = "article"
            result["content"] = {
                "title": article.get("title", ""),
                "preview": article.get("preview_text", ""),
                "full_text": extract_article_content(article),
                "cover_image": article.get("cover_media", {}).get("media_info", {}).get("original_img_url"),
                "embedded_images": embedded_images,  # 新增：内嵌图片列表
                "author": tweet.get("author", {}).get("name", ""),
                "username": tweet.get("author", {}).get("screen_name", ""),
                "created_at": article.get("created_at", ""),
                "modified_at": article.get("modified_at", ""),
                "likes": tweet.get("likes", 0),
                "retweets": tweet.get("retweets", 0),
                "views": tweet.get("views", 0),
                "bookmarks": tweet.get("bookmarks", 0)
            }
        else:
            # 普通推文
            result["content"] = {
                "text": tweet.get("text", ""),
                "author": tweet.get("author", {}).get("name", ""),
                "username": tweet.get("author", {}).get("screen_name", ""),
                "created_at": tweet.get("created_at", ""),
                "likes": tweet.get("likes", 0),
                "retweets": tweet.get("retweets", 0),
                "views": tweet.get("views", 0),
                "media": [m.get("url") for m in tweet.get("media", {}).get("all", []) if m.get("url")],
                "replies": tweet.get("replies", 0)
            }

    elif source == "syndication":
        result["content"] = {
            "text": data.get("text", ""),
            "author": data.get("user", {}).get("name", ""),
            "username": data.get("user", {}).get("screen_name", ""),
            "created_at": data.get("created_at", ""),
            "likes": data.get("favorite_count", 0),
            "retweets": data.get("retweet_count", 0),
            "media": [m.get("media_url_https") for m in data.get("mediaDetails", []) if m.get("media_url_https")]
        }

    return result

def format_v1_output(data):
    """格式化 v1.1 API 响应"""
    return {
        "source": "official_v1",
        "success": True,
        "type": "tweet",
        "content": {
            "text": data.get("full_text", "") or data.get("text", ""),
            "author": data.get("user", {}).get("name", ""),
            "username": data.get("user", {}).get("screen_name", ""),
            "created_at": data.get("created_at", ""),
            "likes": data.get("favorite_count", 0),
            "retweets": data.get("retweet_count", 0),
            "views": 0, # v1.1 无 views 数据
            "media": [m.get("media_url_https") for m in data.get("extended_entities", {}).get("media", []) if m.get("media_url_https")]
        }
    }

# ============== Reddit 支持函数 ==============

def is_reddit_url(url):
    """判断是否为 Reddit URL"""
    patterns = [
        r'reddit\.com',
        r'redd\.it',
    ]
    for pattern in patterns:
        if re.search(pattern, url):
            return True
    return False

def extract_reddit_post_id(url):
    """从 Reddit URL 提取帖子 ID"""
    patterns = [
        r'reddit\.com/r/\w+/comments/([a-z0-9]+)',
        r'reddit\.com/comments/([a-z0-9]+)',
        r'redd\.it/([a-z0-9]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def extract_reddit_images(post_data):
    """提取 Reddit 图片 URL 列表"""
    images = []

    # 预览图片（单图或多图）
    preview = post_data.get('preview', {}).get('images', [])
    for img in preview:
        url = img.get('source', {}).get('url', '')
        if url:
            # Reddit 图片 URL 中的 &amp; 需要解码
            images.append(url.replace('&amp;', '&'))

    # Gallery 图库
    gallery = post_data.get('gallery_data', {}).get('items', [])
    media_meta = post_data.get('media_metadata', {})
    for item in gallery:
        media_id = item.get('media_id')
        if media_id and media_id in media_meta:
            img_data = media_meta[media_id].get('s', {})
            url = img_data.get('u', '')
            if url:
                images.append(url.replace('&amp;', '&'))

    # 如果是单张图片链接且没有预览
    if not images and post_data.get('post_hint') == 'image':
        url = post_data.get('url', '')
        if url and any(url.endswith(ext) for ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp']):
            images.append(url)

    return images

def fetch_reddit_json(url):
    """通过 Reddit JSON API 获取帖子"""
    json_url = url.rstrip('/') + '.json'
    headers = {
        'User-Agent': 'RedditFetcher/1.0 (https://github.com/x-fetcher)'
    }
    try:
        resp = requests.get(json_url, headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"  Reddit API 错误: {e}", file=sys.stderr)
    return None

def fetch_reddit_old_json(url):
    """通过 old.reddit.com 备选获取"""
    json_url = url.replace('www.reddit.com', 'old.reddit.com').rstrip('/') + '.json'
    headers = {
        'User-Agent': 'RedditFetcher/1.0 (https://github.com/x-fetcher)'
    }
    try:
        resp = requests.get(json_url, headers=headers, timeout=15)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        print(f"  old.reddit 错误: {e}", file=sys.stderr)
    return None

def format_reddit_output(post_data):
    """格式化 Reddit 输出"""
    return {
        "success": True,
        "source": "reddit_json",
        "type": "post",
        "platform": "reddit",
        "content": {
            "title": post_data.get("title", ""),
            "text": post_data.get("selftext", ""),
            "author": post_data.get("author", ""),
            "subreddit": post_data.get("subreddit", ""),
            "url": post_data.get("url", ""),
            "created_at": post_data.get("created_utc", 0),
            "ups": post_data.get("ups", 0),
            "downs": post_data.get("downs", 0),
            "score": post_data.get("score", 0),
            "num_comments": post_data.get("num_comments", 0),
            "media": extract_reddit_images(post_data),
            "link_flair_text": post_data.get("link_flair_text", ""),
            "is_video": post_data.get("is_video", False),
            "over_18": post_data.get("over_18", False)
        }
    }

def fetch_reddit_post(url):
    """主函数：获取 Reddit 帖子内容"""
    post_id = extract_reddit_post_id(url)

    if not post_id:
        return {"success": False, "error": "无法从 URL 提取 Reddit 帖子 ID"}

    print(f"📍 Reddit Post ID: {post_id}", file=sys.stderr)
    print(f"🔍 正在抓取...", file=sys.stderr)

    # 方法1: www.reddit.com .json
    print("  尝试 Reddit JSON API...", file=sys.stderr)
    data = fetch_reddit_json(url)
    if data and isinstance(data, list) and len(data) > 0:
        try:
            post_data = data[0]['data']['children'][0]['data']
            print("  ✅ Reddit API 成功", file=sys.stderr)
            result = format_reddit_output(post_data)
            result["post_id"] = post_id
            return result
        except (KeyError, IndexError) as e:
            print(f"  解析错误: {e}", file=sys.stderr)

    # 方法2: old.reddit.com (备选)
    print("  尝试 old.reddit.com...", file=sys.stderr)
    data = fetch_reddit_old_json(url)
    if data and isinstance(data, list) and len(data) > 0:
        try:
            post_data = data[0]['data']['children'][0]['data']
            print("  ✅ old.reddit 成功", file=sys.stderr)
            result = format_reddit_output(post_data)
            result["post_id"] = post_id
            return result
        except (KeyError, IndexError) as e:
            print(f"  解析错误: {e}", file=sys.stderr)

    return {"success": False, "error": "所有 Reddit 抓取方式均失败"}

def download_image(url, save_dir, filename):
    """下载单张图片到本地"""
    os.makedirs(save_dir, exist_ok=True)
    filepath = os.path.join(save_dir, filename)

    # 避免重复下载
    if os.path.exists(filepath):
        return filepath

    headers = {
        'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
    }
    try:
        resp = requests.get(url, headers=headers, timeout=30)
        if resp.status_code == 200:
            with open(filepath, 'wb') as f:
                f.write(resp.content)
            return filepath
    except Exception as e:
        print(f"  下载图片失败: {e}", file=sys.stderr)
    return None

def download_all_images(media_urls, tweet_id, output_dir):
    """批量下载图片，返回本地路径列表"""
    img_dir = os.path.join(output_dir, "images")
    local_paths = []
    for i, url in enumerate(media_urls):
        # 提取扩展名
        ext = url.split('.')[-1].split('?')[0] or 'jpg'
        if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
            ext = 'jpg'
        filename = f"{tweet_id}_{i+1}.{ext}"
        local_path = download_image(url, img_dir, filename)
        if local_path:
            local_paths.append(local_path)
            print(f"  📥 下载图片: {filename}", file=sys.stderr)
    return local_paths

def sanitize_filename(name, max_length=50):
    """清理文件名，移除非法字符"""
    # 移除 Windows/Linux 不允许的字符
    illegal_chars = r'[<>:"/\\|?*\n\r\t]'
    name = re.sub(illegal_chars, '', name)
    # 替换多个空格为单个空格
    name = re.sub(r'\s+', ' ', name).strip()
    # 截断长度
    if len(name) > max_length:
        name = name[:max_length].strip()
    # 如果为空，使用默认名
    return name if name else "untitled"

def generate_markdown(data, post_id, output_dir="output"):
    """基于 JSON 生成 Markdown 文件"""
    if not data.get("success"):
        return None

    content = data.get("content", {})
    content_type = data.get("type", "tweet")
    platform = data.get("platform", "x")  # x 或 reddit

    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    img_dir = os.path.join(output_dir, "images")

    md_lines = []

    # 1. 标题和文件名
    if content_type == "article":
        title = content.get("title", "Untitled Article")
        md_lines.append(f"# {title}\n")
        filename = sanitize_filename(title)
    elif content_type == "post" and platform == "reddit":
        # Reddit 帖子
        title = content.get("title", "Untitled Post")
        md_lines.append(f"# {title}\n")
        filename = sanitize_filename(title)
    else:
        # 普通推文
        text = content.get("text", "")
        title_preview = text[:30].replace('\n', ' ') if text else "推文"
        md_lines.append(f"# {title_preview}...\n")
        filename = sanitize_filename(title_preview, max_length=30)

    # 2. 元信息
    md_lines.append("---")
    if platform == "reddit":
        md_lines.append(f"**作者**: u/{content.get('author', '')}")
        md_lines.append(f"**子版块**: r/{content.get('subreddit', '')}")
        md_lines.append(f"**发布时间**: {content.get('created_at', '')}")
        md_lines.append(f"**互动**: ⬆️ {content.get('ups', 0)} | ⬇️ {content.get('downs', 0)} | 💬 {content.get('num_comments', 0)}")
        if content.get('over_18'):
            md_lines.append("**⚠️ NSFW 内容**")
    else:
        md_lines.append(f"**作者**: {content.get('author', '')} (@{content.get('username', '')})")
        md_lines.append(f"**发布时间**: {content.get('created_at', '')}")
        interaction = f"**互动**: 👍 {content.get('likes', 0)} | 🔄 {content.get('retweets', 0)}"
        if content.get('views'):
            interaction += f" | 👁 {content.get('views', 0)}"
        md_lines.append(interaction)
    md_lines.append("---\n")

    # 3. 正文内容
    if content_type == "article":
        # X Article: 使用 full_text
        full_text = content.get("full_text", "")
        md_lines.append(full_text)
        # 封面图
        cover_url = content.get("cover_image")
        if cover_url:
            local_path = download_image(cover_url, img_dir, f"{post_id}_cover.jpg")
            if local_path:
                md_lines.append(f"\n![封面图](images/{os.path.basename(local_path)})")
        # 内嵌图片
        embedded_images = content.get("embedded_images", [])
        if embedded_images:
            md_lines.append("\n## 内嵌图片\n")
            for i, img in enumerate(embedded_images):
                img_url = img.get("url", "")
                if img_url:
                    ext = img_url.split('.')[-1].split('?')[0] or 'jpg'
                    if ext not in ['jpg', 'jpeg', 'png', 'gif', 'webp']:
                        ext = 'jpg'
                    img_filename = f"{post_id}_embed_{i+1}.{ext}"
                    local_path = download_image(img_url, img_dir, img_filename)
                    if local_path:
                        print(f"  📥 下载内嵌图片: {img_filename}", file=sys.stderr)
                        md_lines.append(f"![图片{i+1}](images/{os.path.basename(local_path)})")
    else:
        # 普通推文或 Reddit 帖子
        md_lines.append(content.get("text", ""))

    # 4. 图片本地化
    media_urls = content.get("media", [])
    if media_urls:
        md_lines.append("\n## 媒体图片\n")
        local_paths = download_all_images(media_urls, post_id, output_dir)
        for path in local_paths:
            md_lines.append(f"![图片](images/{os.path.basename(path)})")

    # 5. 写入文件
    md_content = "\n".join(md_lines)
    md_file = os.path.join(output_dir, f"{filename}.md")
    with open(md_file, 'w', encoding='utf-8') as f:
        f.write(md_content)

    return md_file

def fetch_tweet(url):
    """主函数：尝试多种方式获取帖子内容"""
    tweet_id = extract_tweet_id(url)
    username = extract_username(url)

    if not tweet_id:
        return {"success": False, "error": "无法从 URL 提取 tweet ID"}

    print(f"📍 Tweet ID: {tweet_id}", file=sys.stderr)
    print(f"📍 Username: {username}", file=sys.stderr)
    print(f"🔍 正在抓取...", file=sys.stderr)
    
    # 方法0: 通过读取你本地 Firefox 浏览器的硬核提取 Cookie，直接调用最稳妥的老版接口
    print("  尝试 Official v1.1 API (with Firefox Native SQLite Cookie)...", file=sys.stderr)
    data = fetch_via_v1_api(tweet_id)
    if data:
        if data.get("full_text") or data.get("text"):
            print("  ✅ Official v1.1 成功！", file=sys.stderr)
            return format_v1_output(data)
        else:
            print(f"  ❌ v1.1 抓取非预期结果: {json.dumps(data, ensure_ascii=False)[:300]}", file=sys.stderr)

    # 方法1: fxtwitter API (作为前置失效后的备选)
    print("  尝试 fxtwitter API...", file=sys.stderr)
    data = fetch_via_fxtwitter(url)
    if data and data.get("tweet"):
        print("  ✅ fxtwitter 成功", file=sys.stderr)
        return format_output(data, "fxtwitter")

    # 方法2: syndication API
    print("  尝试 syndication API...", file=sys.stderr)
    data = fetch_via_syndication(tweet_id)
    if data and data.get("text"):
        print("  ✅ syndication 成功", file=sys.stderr)
        return format_output(data, "syndication")

    return {"success": False, "error": "所有抓取方式均失败。请重点检查你的 Chrome 浏览器是否已登录 X (Twitter)。"}

def load_processed_ids(output_dir):
    """加载已处理的书签 ID 列表"""
    record_file = os.path.join(output_dir, ".processed_ids")
    if os.path.exists(record_file):
        try:
            with open(record_file, 'r', encoding='utf-8') as f:
                return set(line.strip() for line in f if line.strip())
        except:
            pass
    return set()


def save_processed_id(output_dir, post_id, lock=None):
    """保存已处理的书签 ID"""
    record_file = os.path.join(output_dir, ".processed_ids")

    def _save():
        with open(record_file, 'a', encoding='utf-8') as f:
            f.write(post_id + '\n')

    if lock:
        with lock:
            _save()
    else:
        _save()


def process_bookmarks(output_dir, gen_md, urls_only, incremental=False, max_pages=None, workers=3):
    """批量处理书签"""
    from bookmarks import fetch_all_bookmarks, get_browser_cookies
    from concurrent.futures import ThreadPoolExecutor, as_completed
    import threading

    # 获取 Cookie
    cookies = get_browser_cookies()
    if not cookies:
        print("❌ 无法获取 Twitter Cookie", file=sys.stderr)
        return

    # 获取书签列表
    print("📚 正在获取书签列表...", file=sys.stderr)
    bookmarks = fetch_all_bookmarks(cookies, max_pages)

    if not bookmarks:
        print("❌ 未获取到任何书签", file=sys.stderr)
        return

    total = len(bookmarks)
    print(f"✅ 共获取 {total} 条书签", file=sys.stderr)

    # 仅导出 URL 列表
    if urls_only:
        output_file = os.path.join(output_dir, "bookmark_urls.txt")
        os.makedirs(output_dir, exist_ok=True)
        with open(output_file, 'w', encoding='utf-8') as f:
            for b in bookmarks:
                f.write(b['url'] + '\n')
        print(f"📄 URL 列表已导出到: {output_file}", file=sys.stderr)
        return

    # 批量生成 Markdown
    if gen_md:
        os.makedirs(output_dir, exist_ok=True)

        # 增量模式：加载已处理的 ID
        processed_ids = set()
        if incremental:
            processed_ids = load_processed_ids(output_dir)
            if processed_ids:
                print(f"📋 增量模式: 已处理 {len(processed_ids)} 条，跳过重复项", file=sys.stderr)

        success_count = 0
        fail_count = 0
        skip_count = 0
        completed_count = 0
        lock = threading.Lock()
        id_lock = threading.Lock()

        # 过滤已处理的书签
        pending_bookmarks = []
        for b in bookmarks:
            post_id = extract_tweet_id(b['url']) or b.get('id')
            if post_id in processed_ids:
                skip_count += 1
            else:
                pending_bookmarks.append(b)

        if skip_count > 0:
            print(f"⏭️ 跳过已处理: {skip_count} 条", file=sys.stderr)

        if not pending_bookmarks:
            print("✅ 无新书签需要处理", file=sys.stderr)
            return

        pending_total = len(pending_bookmarks)
        print(f"📝 待处理: {pending_total} 条", file=sys.stderr)

        def process_single(bookmark):
            """处理单条书签"""
            nonlocal success_count, fail_count
            url = bookmark['url']
            post_id = extract_tweet_id(url) or bookmark.get('id')
            try:
                result = fetch_tweet(url)
                if result.get("success"):
                    result["tweet_id"] = post_id
                    md_file = generate_markdown(result, post_id, output_dir)
                    if md_file:
                        save_processed_id(output_dir, post_id, id_lock)
                        with lock:
                            success_count += 1
                        return True
            except Exception as e:
                pass
            with lock:
                fail_count += 1
            return False

        print(f"🚀 使用 {workers} 个线程并发处理...", file=sys.stderr)

        with ThreadPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(process_single, b): b for b in pending_bookmarks}

            for future in as_completed(futures):
                with lock:
                    completed_count += 1
                    current = completed_count
                # 每 10 条输出一次进度
                if current % 10 == 0 or current == pending_total:
                    print(f"  进度: [{current}/{pending_total}] {current*100//pending_total}%", file=sys.stderr)

        print(f"\n📊 处理完成: ✅ 成功 {success_count} | ❌ 失败 {fail_count} | ⏭️ 跳过 {skip_count}", file=sys.stderr)
    else:
        # 仅输出 JSON
        print(json.dumps({"bookmarks": bookmarks}, ensure_ascii=False, indent=2))


def main():
    import time

    if len(sys.argv) < 2:
        print("用法:")
        print("  单条抓取: python fetch_x.py <url> [--md] [--output dir]")
        print("  批量书签: python fetch_x.py bookmarks [--md] [--incremental] [--urls-only]")
        print("            [--output dir] [--max-pages N] [--workers N]")
        print("  设置ID:   python fetch_x.py bookmarks --set-query-id <query_id>")
        print("")
        print("支持的平台:")
        print("  X/Twitter: https://x.com/user/status/123 或 https://twitter.com/user/status/123")
        print("  Reddit:    https://www.reddit.com/r/subreddit/comments/abc123/...")
        print("")
        print("参数说明:")
        print("  --md           生成 Markdown 文件")
        print("  --incremental  增量模式，跳过已处理的书签")
        print("  --urls-only    仅导出 URL 列表")
        print("  --output       输出目录 (默认: output)")
        print("  --max-pages    最大获取页数")
        print("  --workers      并发线程数 (默认: 3)")
        print("")
        print("示例:")
        print("  python fetch_x.py https://x.com/elonmusk/status/123456789")
        print("  python fetch_x.py https://x.com/user/status/123 --md")
        print("  python fetch_x.py bookmarks --md --output ./my_bookmarks")
        print("  python fetch_x.py bookmarks --md --incremental  # 增量处理")
        print("  python fetch_x.py bookmarks --md --workers 5    # 5线程并发")
        sys.exit(1)

    # 解析参数
    gen_md = "--md" in sys.argv
    urls_only = "--urls-only" in sys.argv
    incremental = "--incremental" in sys.argv
    output_dir = "output"
    max_pages = None
    workers = 3  # 默认 3 个线程

    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        output_dir = sys.argv[idx + 1] if idx + 1 < len(sys.argv) else "output"

    if "--max-pages" in sys.argv:
        idx = sys.argv.index("--max-pages")
        max_pages = int(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) else None

    if "--workers" in sys.argv:
        idx = sys.argv.index("--workers")
        workers = int(sys.argv[idx + 1]) if idx + 1 < len(sys.argv) else 3

    # 书签子命令
    if sys.argv[1] == "bookmarks":
        # 设置 Query ID
        if "--set-query-id" in sys.argv:
            idx = sys.argv.index("--set-query-id")
            if idx + 1 < len(sys.argv):
                from bookmarks import set_query_id
                set_query_id(sys.argv[idx + 1])
                return

        process_bookmarks(output_dir, gen_md, urls_only, incremental, max_pages, workers)
        return

    url = sys.argv[1]

    # 检测平台并获取数据
    if is_reddit_url(url):
        result = fetch_reddit_post(url)
        post_id = result.get("post_id", extract_reddit_post_id(url))
    else:
        result = fetch_tweet(url)
        post_id = extract_tweet_id(url)
        result["tweet_id"] = post_id

    # 输出 JSON 结果
    print(json.dumps(result, ensure_ascii=False, indent=2))

    # 生成 Markdown
    if gen_md and result.get("success"):
        md_file = generate_markdown(result, post_id, output_dir)
        if md_file:
            print(f"\n📄 Markdown 已生成: {md_file}", file=sys.stderr)

if __name__ == "__main__":
    main()
