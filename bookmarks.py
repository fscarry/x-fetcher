#!/usr/bin/env python3
"""
Twitter/X 书签导出模块
从 Firefox 读取 Cookie，调用 GraphQL API 获取书签列表

注意：Twitter 的 GraphQL Query ID 会定期更新。
如果遇到 404 错误，请从浏览器开发者工具获取最新的 Query ID。
"""

import sys
import json
import time
import os
import requests

# 注入代理设置以便网络连通
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"


# Twitter GraphQL API 常量
TWITTER_BEARER_TOKEN = "Bearer AAAAAAAAAAAAAAAAAAAAANRILgAAAAAAnNwIzUejRCOuH5E6I8xnZz4puTs%3D1Zv7ttfk8LF81IUq16cHjhLTvJu4FA33AGWWjCpTnA"

# 默认 Query ID（可能需要更新）
DEFAULT_BOOKMARKS_QUERY_ID = "j5KExFXtSWj8HjRui17ydA"
DEFAULT_TWEET_RESULT_QUERY_ID = "sBoAB5nqJTOyR9sZ5qVLsw" # 用于获取长文章全文

# 配置文件路径
CONFIG_FILE = os.path.join(os.path.dirname(__file__), "bookmarks_config.json")


def load_config():
    """加载配置文件"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            pass
    return {}


def save_config(config):
    """保存配置文件"""
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2)


def get_query_id():
    """获取 Bookmarks Query ID"""
    config = load_config()
    return config.get("bookmarks_query_id", DEFAULT_BOOKMARKS_QUERY_ID)


def set_query_id(query_id):
    """设置 Bookmarks Query ID"""
    config = load_config()
    config["bookmarks_query_id"] = query_id
    save_config(config)
    print(f"✅ 已保存 Query ID: {query_id}", file=sys.stderr)


def get_browser_cookies():
    """纯手工硬提取 Firefox Cookie (100% 成功率规避文件锁死和第三方库解析漏洞)"""
    import os
    import glob
    import sqlite3
    import tempfile
    import shutil
    import sys

    print("  [系统底层] 正在执行硬核 Firefox SQLite 数据提取...", file=sys.stderr)
    appdata = os.getenv('APPDATA', '')
    if not appdata:
        print("  ❌ 找不到系统的 APPDATA 环境变量", file=sys.stderr)
        return None
    
    profiles_path = os.path.join(appdata, 'Mozilla', 'Firefox', 'Profiles')
    cookie_files = glob.glob(os.path.join(profiles_path, '*', 'cookies.sqlite'))
    
    if not cookie_files:
        print("  ❌ 未能在系统中查找到任何 Firefox 的 cookies.sqlite 数据文件", file=sys.stderr)
        return None

    cookie_dict = {}
    
    for db_path in cookie_files:
        try:
            # Firefox 运行时会深度锁死 cookies.sqlite，必须将其热拷贝到系统临时目录再读取
            temp_db = tempfile.mktemp(suffix=".sqlite")
            shutil.copy2(db_path, temp_db)
            
            conn = sqlite3.connect(temp_db)
            cursor = conn.cursor()
            # 宽泛匹配，一网打尽所有相关的会话
            cursor.execute("SELECT name, value FROM moz_cookies WHERE host LIKE '%x.com' OR host LIKE '%twitter.com'")
            for row in cursor.fetchall():
                cookie_dict[row[0]] = row[1]
                
            conn.close()
            os.remove(temp_db)
        except Exception as e:
            continue
            
    if 'auth_token' in cookie_dict and 'ct0' in cookie_dict:
        print("  ✅ 成功从 Firefox 底层硬核提取到有效身份凭证 (auth_token & ct0)！", file=sys.stderr)
        return cookie_dict
    else:
        print("  ❌ 深度扫描了你所有的 Firefox 配置文件，确信其中不存在完整的 Twitter 登录状态。", file=sys.stderr)
        print("     (请确保在网页上刷新一下 x.com，确认账号当前是在线状态)", file=sys.stderr)
        return None


def fetch_bookmarks_page(cookies, cursor=None, max_retries=3):
    """获取一页书签数据，支持重试"""
    query_id = get_query_id()
    url = f"https://x.com/i/api/graphql/{query_id}/Bookmarks"

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:147.0) Gecko/20100101 Firefox/147.0",
        "Accept": "*/*",
        "Referer": "https://x.com/i/bookmarks",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "x-twitter-auth-type": "OAuth2Session",
        "x-twitter-client-language": "zh-cn",
        "x-twitter-active-user": "yes",
        "content-type": "application/json",
    }

    variables = {
        "count": 20,
        "includePromotedContent": True,
    }
    if cursor:
        variables["cursor"] = cursor

    # 完整的 features 参数（必须完整，否则返回 400）
    features = {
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
        "responsive_web_enhance_cards_enabled": False
    }

    params = {
        "variables": json.dumps(variables),
        "features": json.dumps(features),
    }

    last_error = None
    for attempt in range(max_retries):
        try:
            resp = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=30)
            if resp.status_code == 200:
                return resp.json()
            elif resp.status_code == 400:
                print(f"❌ 请求参数错误 (400)", file=sys.stderr)
                try:
                    err = resp.json()
                    if 'errors' in err:
                        for e in err['errors'][:2]:
                            print(f"   {e.get('message', e)}", file=sys.stderr)
                except:
                    pass
                return None  # 参数错误不重试
            elif resp.status_code == 401 or resp.status_code == 403:
                print(f"❌ 认证失败 ({resp.status_code})，Cookie 可能已过期", file=sys.stderr)
                return None  # 认证错误不重试
            elif resp.status_code == 404:
                print(f"❌ API 端点不存在 (404)，Query ID 可能已过期", file=sys.stderr)
                print(f"   当前 Query ID: {query_id}", file=sys.stderr)
                print(f"   设置方法: python fetch_x.py bookmarks --set-query-id <NEW_ID>", file=sys.stderr)
                return None  # 404 不重试
            elif resp.status_code == 429:
                # Rate limit，等待后重试
                wait_time = 60 * (attempt + 1)
                print(f"⚠️ 触发速率限制 (429)，等待 {wait_time} 秒后重试...", file=sys.stderr)
                time.sleep(wait_time)
                continue
            else:
                last_error = f"HTTP {resp.status_code}"
                if attempt < max_retries - 1:
                    wait_time = 2 ** attempt  # 指数退避: 1, 2, 4 秒
                    print(f"⚠️ 请求失败 ({resp.status_code})，{wait_time} 秒后重试 ({attempt + 1}/{max_retries})...", file=sys.stderr)
                    time.sleep(wait_time)
        except Exception as e:
            last_error = str(e)
            if attempt < max_retries - 1:
                wait_time = 2 ** attempt  # 指数退避
                print(f"⚠️ 请求错误: {e}，{wait_time} 秒后重试 ({attempt + 1}/{max_retries})...", file=sys.stderr)
                time.sleep(wait_time)

    print(f"❌ 请求失败 (已重试 {max_retries} 次): {last_error}", file=sys.stderr)
    return None


def fetch_article_content(cookies, tweet_id):
    """专门用于获取 X 长文章的全文 (Article/Note Tweet)"""
    query_id = DEFAULT_TWEET_RESULT_QUERY_ID
    url = f"https://x.com/i/api/graphql/{query_id}/TweetResultByRestId"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:147.0) Gecko/20100101 Firefox/147.0",
        "authorization": TWITTER_BEARER_TOKEN,
        "x-csrf-token": cookies.get("ct0", ""),
        "content-type": "application/json",
    }
    
    params = {
        "variables": json.dumps({
            "tweetId": tweet_id,
            "withCommunity": False,
            "includePromotedContent": False,
            "withVoice": False
        }),
        "features": json.dumps({
            "articles_preview_enabled": True,
            "withArticleRichContentState": True,
            "responsive_web_graphql_timeline_navigation_enabled": True,
            "longform_notetweets_consumption_enabled": True
        })
    }
    
    try:
        resp = requests.get(url, headers=headers, cookies=cookies, params=params, timeout=20)
        if resp.status_code == 200:
            res_json = resp.json()
            # 这里的路径较深，通常藏在 data.tweetResult.result.article.article_results.result.content_state
            # 或者 data.tweetResult.result.note_tweet.note_tweet_results.result.text
            result = res_json.get("data", {}).get("tweetResult", {}).get("result", {})
            
            # 情况 A: 新版 X Article
            article = result.get("article", {}).get("article_results", {}).get("result", {})
            if article:
                # 这里可以提取更多富文本
                state = article.get("content_state", {})
                blocks = state.get("blocks", [])
                full_text = "\n\n".join([b.get("text", "") for b in blocks if b.get("text")])
                return full_text
            
            # 情况 B: Note Tweet (也是长文的一种)
            note = result.get("note_tweet", {}).get("note_tweet_results", {}).get("result", {})
            if note:
                return note.get("text", "")
                
            return None
    except Exception as e:
        print(f"  ❌ 尝试获取全文失败: {e}", file=sys.stderr)
    return None


def parse_bookmark_entry(entry):
    """解析单条书签数据"""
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
        
        # 强制检查用户名和昵称 (增加更多兼容路径)
        user_name = user_legacy.get("name", "")
        screen_name = user_legacy.get("screen_name", "")
        
        if not user_name or not screen_name:
            # 路径 2: 深入 core.user_results
            alt_user_results = tweet_results.get("core", {}).get("user_results", {}).get("result", {})
            alt_user_legacy = alt_user_results.get("legacy", {})
            user_name = user_name or alt_user_legacy.get("name", "")
            screen_name = screen_name or alt_user_legacy.get("screen_name", "")
            
        if not user_name or not screen_name:
            # 路径 3: 尝试针对某些特殊情况的 author 路径
            alt_author = tweet_results.get("author", {}).get("legacy", {})
            user_name = user_name or alt_author.get("name", "")
            screen_name = screen_name or alt_author.get("screen_name", "")

        # 抽取富媒体链接 (图片/视频)
        media_urls = []
        # 优先从 extended_entities 获取 (支持多图/视频)
        media_container = legacy.get("extended_entities", legacy.get("entities", {}))
        if "media" in media_container:
            for m in media_container["media"]:
                m_url = m.get("media_url_https")
                if m_url and m_url not in media_urls:
                    media_urls.append(m_url)
                    
        # 兜底检查：有时是在 tweet_results 的非 legacy 路径
        if not media_urls:
            media_list = tweet_results.get("entities", {}).get("media", [])
            for m in media_list:
                m_url = m.get("media_url_https")
                if m_url and m_url not in media_urls:
                    media_urls.append(m_url)

        # 是否是长文章
        is_article = False
        # 检查是否包含 article 或 note_tweet 标记
        if "article" in tweet_results or "article" in legacy:
            is_article = True
        elif tweet_results.get("note_tweet") or legacy.get("note_tweet"):
            is_article = True
        elif tweet_results.get("is_note_tweet"):
            is_article = True
            
        # 兜底检测：如果文本全是短链接且没有其他内容，极有可能是 Article
        text = legacy.get("full_text", "")
        if not is_article and text.strip().startswith("https://t.co/") and len(text.strip().split()) == 1:
            is_article = True

        return {
            "id": tweet_id,
            "url": f"https://x.com/{screen_name}/status/{tweet_id}" if screen_name else f"https://x.com/i/status/{tweet_id}",
            "text": text,
            "author": user_name,
            "username": screen_name,
            "created_at": legacy.get("created_at", ""),
            "bookmark_time": entry.get("content", {}).get("metaData", {}).get("bookmarkTimestamp"),
            "likes": legacy.get("favorite_count", 0),
            "retweets": legacy.get("retweet_count", 0),
            "views": tweet_results.get("views", {}).get("count", "0"),
            "media": media_urls,
            "is_article": is_article
        }
    except Exception as e:
        print(f"  解析书签失败: {e}", file=sys.stderr)
        return None


def parse_bookmarks_response(data):
    """解析书签 API 响应"""
    bookmarks = []
    next_cursor = None

    try:
        instructions = data.get("data", {}).get("bookmark_timeline_v2", {}).get("timeline", {}).get("instructions", [])

        for instruction in instructions:
            if instruction.get("type") == "TimelineAddEntries":
                entries = instruction.get("entries", [])
                for entry in entries:
                    entry_id = entry.get("entryId", "")

                    # 跳过光标和分隔符
                    if entry_id.startswith("cursor-"):
                        # 提取 cursor-bottom 作为下一页光标
                        if entry_id.startswith("cursor-bottom-"):
                            content = entry.get("content", {})
                            next_cursor = content.get("value")
                        continue
                    if entry_id.startswith("separator-"):
                        continue

                    bookmark = parse_bookmark_entry(entry)
                    if bookmark:
                        bookmarks.append(bookmark)

            elif instruction.get("type") == "TimelineAddToModule":
                # 处理追加的条目
                module_items = instruction.get("moduleItems", [])
                for item in module_items:
                    bookmark = parse_bookmark_entry(item)
                    if bookmark:
                        bookmarks.append(bookmark)

    except Exception as e:
        print(f"  解析响应失败: {e}", file=sys.stderr)

    return bookmarks, next_cursor


def get_bookmarks_generator(cookies, max_pages=None):
    """书签生成器：按页获取书签并逐条产出 (支持懒加载和提前中断)"""
    cursor = None
    page = 0
    empty_pages = 0

    while True:
        page += 1
        # print(f"  正在获取第 {page} 页 (Cursor: {cursor})...", file=sys.stderr)

        data = fetch_bookmarks_page(cookies, cursor)
        if not data:
            break

        bookmarks, next_cursor = parse_bookmarks_response(data)
        
        if len(bookmarks) == 0:
            empty_pages += 1
            if empty_pages >= 2:
                break
        else:
            empty_pages = 0
            for b in bookmarks:
                yield b

        if not next_cursor:
            break

        cursor = next_cursor
        if max_pages and page >= max_pages:
            break
        
        time.sleep(1)


def export_bookmarks(output_file=None, max_pages=None):
    """导出书签主函数 (维护向后兼容性)"""
    print("📖 正在读取本地浏览器 Cookie...", file=sys.stderr)
    cookies = get_browser_cookies()
    if not cookies:
        return None

    print("📚 正在同步书签列表...", file=sys.stderr)
    all_bookmarks = []
    for b in get_bookmarks_generator(cookies, max_pages):
        all_bookmarks.append(b)
    
    print(f"✅ 共获取 {len(all_bookmarks)} 条书签", file=sys.stderr)
    if output_file:
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump({"bookmarks": all_bookmarks}, f, ensure_ascii=False, indent=2)
    return all_bookmarks


if __name__ == "__main__":
    # 测试用
    bookmarks = export_bookmarks("bookmarks.json")
    if bookmarks:
        print(f"\n书签列表 ({len(bookmarks)} 条):")
        for b in bookmarks[:5]:
            print(f"  - {b['url']}")
        if len(bookmarks) > 5:
            print(f"  ... 还有 {len(bookmarks) - 5} 条")