import sqlite3
import json
import sys
from bookmarks import fetch_article_content, get_browser_cookies

def enrich():
    print("🚀 启动文章内容补全引擎...")
    conn = sqlite3.connect('knowledge.db')
    cursor = conn.cursor()
    
    # 获取所有标记为文章但只有链接的记录
    cursor.execute("SELECT id, post_id, author FROM documents WHERE is_article = 1 AND (content LIKE 'http%' OR content = '' OR content IS NULL)")
    tasks = cursor.fetchall()
    
    if not tasks:
        print("✅ 没有需要处理的长文章。")
        conn.close()
        return

    print(f"📊 发现 {len(tasks)} 篇长文章待补全全文...")
    cookies = get_browser_cookies()
    if not cookies:
        print("❌ 提取 Cookie 失败。")
        conn.close()
        return

    success_count = 0
    for tid, pid, author in tasks:
        print(f"   ⏳ 正在拉取 [{author}] 的文章全文 (ID: {pid})...")
        full_text = fetch_article_content(cookies, pid)
        if full_text:
            cursor.execute("UPDATE documents SET content = ? WHERE id = ?", (full_text, tid))
            conn.commit()
            success_count += 1
            print(f"      ✅ 成功！长度: {len(full_text)} 字符")
        else:
            print(f"      ⚠️  抓取失败或该文章暂不支持获取全文。")
            
    conn.close()
    print(f"\n🎉 处理完毕！共补全 {success_count} 篇文章。")

if __name__ == "__main__":
    enrich()
