#!/usr/bin/env python3
"""
🚀 X-Fetcher Local-First Pipeline (SQLite + Ollama + Markdown)
架构升级：
1. Sync: 极速元数据同步
2. Process: AI 萃取 + 长文章原文深度补全
3. Archive: Markdown 归档 + 图片素材本地化
"""

import os
import sys
import json
import sqlite3
import argparse
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

# 导入自定义模块
from downloader import MediaDownloader
from exporter import MarkdownExporter

# --- 配置区 ---
DB_PATH = "knowledge.db"
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "nemotron-3-nano:4b"

def init_db():
    """初始化知识库数据库"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id TEXT UNIQUE,
            url TEXT,
            author TEXT,
            username TEXT,
            title TEXT,
            content TEXT,
            ai_summary TEXT,
            raw_data TEXT,
            is_article INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    # 检查是否需要迁移旧数据库（增加 is_article 列）
    cursor.execute("PRAGMA table_info(documents)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'is_article' not in columns:
        print("   🔧 正在升级数据库结构，增加 is_article 字段...")
        cursor.execute("ALTER TABLE documents ADD COLUMN is_article INTEGER DEFAULT 0")
    
    conn.commit()
    return conn

def ask_ollama(text: str) -> str:
    """调用本地 Ollama 提炼摘要 (增强型指令遵循 Prompt)"""
    if not text or not text.strip():
        return "无文本内容可处理"
        
    # 针对 nemotron-3-nano:4b 的强力 [INST] 指令集建模，严禁废话复读
    prompt = f"[INST] 你是一个精悍的摘要助理。请直接用中文输出下文的精炼摘要（100字内）。禁止输出任何自我介绍、说明或复述指令。 [/INST]\n原文内容：\n{text}"
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "num_predict": 256,
            "temperature": 0.3
        }
    }
    
    try:
        proxies = {"http": None, "https": None}
        resp = requests.post(OLLAMA_URL, json=payload, proxies=proxies, timeout=120)
        resp.raise_for_status()
        summary = resp.json().get("response", "").strip()
        
        # 二次逻辑过滤
        for junk in ["The user asks:", "The user wants:", "本段内容的摘要是：", "Here is a summary:"]:
            if summary.startswith(junk):
                summary = summary[len(junk):].strip()
        return summary
    except Exception as e:
        print(f"   ⚠️  AI 萃取单条异常: {e}", file=sys.stderr)
        return f"AI 处理失败 ({str(e)[:50]})"

def sync_bookmarks():
    """【阶段 1】极速同步：将 X 的书签元数据同步进本地 SQLite"""
    print("\n🔗 启动书签数据同步 (Phase 1: Sync)...")
    
    try:
        from bookmarks import get_bookmarks_generator, get_browser_cookies
    except ImportError:
        print("❌ 找不到 bookmarks 模块。")
        sys.exit(1)
        
    cookies = get_browser_cookies()
    if not cookies:
        print("❌ 未能提取浏览器 Cookie。")
        sys.exit(1)

    print("▶️  正在拉取书签历史 (增量同步模式)...")
    conn = init_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT post_id FROM documents")
    existing_ids = {row[0] for row in cursor.fetchall()}
    
    new_bms = []
    found_duplicate = False
    
    for b in get_bookmarks_generator(cookies):
        if b["id"] in existing_ids:
            found_duplicate = True
            break
        new_bms.append(b)
    
    if not new_bms:
        print("   ✅ 本地库已是最新状态。")
        conn.close()
        return

    print(f"   📊 探测到 {len(new_bms)} 条增量书签")
    
    try:
        for b in reversed(new_bms):
            cursor.execute('''
                INSERT OR IGNORE INTO documents 
                (post_id, url, author, username, content, raw_data, ai_summary, is_article)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                b.get("id"), b.get("url"), b.get("author", ""), 
                b.get("username", ""), b.get("text", ""), 
                json.dumps(b, ensure_ascii=False),
                None,
                1 if b.get("is_article") else 0
            ))
        conn.commit()
        print(f"   ✅ 同步完成！{len(new_bms)} 条原文元数据已存入数据库。")
    except Exception as e:
        print(f"   ❌ 数据库写入异常: {e}")
    finally:
        conn.close()

def process_summaries():
    """【阶段 2】认知萃取 + 长文章补全"""
    print("\n🤖 启动 AI 认知萃取与深度补全 (Phase 2: Process)...")
    
    conn = init_db()
    cursor = conn.cursor()
    
    # 1. 优先补全长文章内容
    cursor.execute("SELECT id, post_id, author FROM documents WHERE is_article = 1 AND (content LIKE 'http%' OR content = '')")
    article_tasks = cursor.fetchall()
    
    if article_tasks:
        print(f"   📝 发现 {len(article_tasks)} 篇长文章需要抓取全文内容...")
        from bookmarks import fetch_article_content, get_browser_cookies
        cookies = get_browser_cookies()
        if cookies:
            for tid, pid, author in article_tasks:
                print(f"      ⏳ 正在抓取文章全文 [{author}]: {pid}...")
                full_text = fetch_article_content(cookies, pid)
                if full_text:
                    cursor.execute("UPDATE documents SET content = ? WHERE id = ?", (full_text, tid))
                    conn.commit()
                    print(f"      ✅ 抓取成功！长度: {len(full_text)} 字符")
    
    # 2. 并行 AI 总结
    cursor.execute("SELECT id, content, author FROM documents WHERE ai_summary IS NULL")
    tasks = cursor.fetchall()
    
    if not tasks:
        print("   ✅ 目前所有内容均已提炼完毕。")
        conn.close()
        return

    print(f"   📊 启动并行 AI 萃取 (任务数: {len(tasks)})...")

    def task_wrapper(row_id, text, author):
        summary = ask_ollama(text)
        return row_id, summary, author

    results = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(task_wrapper, tid, content, author): tid for tid, content, author in tasks}
        completed = 0
        for future in as_completed(futures):
            tid, summary, author = future.result()
            results.append((summary, tid))
            completed += 1
            mini_sum = summary.replace("\n", " ")[:35]
            print(f"   [{completed}/{len(tasks)}] ✅ 完成: {author if author else tid} | {mini_sum}...")

    try:
        cursor.executemany("UPDATE documents SET ai_summary = ? WHERE id = ?", results)
        conn.commit()
    except Exception as e:
        print(f"   ❌ 数据库更新异常: {e}")
    finally:
        conn.close()

def archive_bookmarks():
    """【阶段 3】Markdown 归档：下载图片并生成 .md 文件"""
    print("\n📂 启动本地化归档 (Phase 3: Archive)...")
    
    conn = init_db()
    conn.row_factory = sqlite3.Row # 使返回结果可以通过列名访问
    cursor = conn.cursor()
    
    cursor.execute("SELECT * FROM documents")
    rows = cursor.fetchall()
    
    downloader = MediaDownloader()
    exporter = MarkdownExporter()
    
    print(f"   📊 正在对 {len(rows)} 条记录进行 Markdown 格式化并下载多媒体素材...")
    
    for idx, row in enumerate(rows):
        tweet_id = row['post_id']
        raw_data = json.loads(row['raw_data'])
        media_urls = raw_data.get('media', [])
        
        local_media_paths = []
        if media_urls:
            # print(f"      📸 正在同步推文媒体 [{tweet_id}]...")
            for url in media_urls:
                local_path = downloader.download(url, tweet_id)
                local_media_paths.append(local_path)
        
        # 导出为 Markdown
        md_path = exporter.export(dict(row), local_media_paths)
        if (idx + 1) % 20 == 0 or (idx + 1) == len(rows):
            print(f"   [{idx+1}/{len(rows)}] 归档处理中... (最新导出: {tweet_id})")

    conn.close()
    print(f"\n🎉 归档全量完成！所有 Markdown 文件已存放在: {os.path.abspath('archive/bookmarks')}")

def main():
    parser = argparse.ArgumentParser(description="X-Fetcher Total Localization Pipeline")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    subparsers.add_parser("sync", help="第一步：同步元数据")
    subparsers.add_parser("process", help="第二步：抓取长文原文 + AI 萃取摘要")
    subparsers.add_parser("archive", help="第三步：下载图片并导出为 Markdown 库")
    subparsers.add_parser("ingest", help="全流程：同步 + 萃取 + 归档")
    
    args = parser.parse_args()
    
    if args.command == "sync":
        sync_bookmarks()
    elif args.command == "process":
        process_summaries()
    elif args.command == "archive":
        archive_bookmarks()
    elif args.command == "ingest":
        sync_bookmarks()
        process_summaries()
        archive_bookmarks()

if __name__ == "__main__":
    main()
