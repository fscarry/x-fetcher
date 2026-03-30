#!/usr/bin/env python3
"""
X-Fetcher 最小化演示服务器
单文件运行，无需数据库，快速体验核心功能

启动: python demo/server.py
访问: http://localhost:8080
"""

import json
import sys
import os
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fetch_x import fetch_tweet, fetch_reddit_post, is_reddit_url

# 简单的抓取结果存储（内存中）
fetched_results = []


class Handler(BaseHTTPRequestHandler):
    """HTTP 请求处理器"""

    def log_message(self, format, *args):
        """简化日志输出"""
        print(f"[{self.log_date_time_string()}] {args[0]}")

    def do_GET(self):
        """处理 GET 请求"""
        parsed = urlparse(self.path)
        path = parsed.path

        # 根路径返回前端页面
        if path == '/' or path == '/index.html':
            self.serve_file('demo/index.html', 'text/html')
            return

        # API: 获取抓取历史
        if path == '/api/history':
            self.send_json({"success": True, "data": fetched_results})
            return

        # 静态文件
        if path.startswith('/demo/'):
            file_path = path[1:]  # 移除开头的 /
            if os.path.exists(file_path):
                content_type = 'text/javascript' if path.endswith('.js') else 'text/css'
                self.serve_file(file_path, content_type)
                return

        self.send_error(404)

    def do_POST(self):
        """处理 POST 请求"""
        parsed = urlparse(self.path)
        path = parsed.path

        # 读取请求体
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length).decode('utf-8')

        try:
            data = json.loads(post_data) if post_data else {}
        except:
            data = {}

        # API: 抓取 URL
        if path == '/api/fetch':
            self.handle_fetch(data)
            return

        self.send_error(404)

    def handle_fetch(self, data):
        """处理抓取请求"""
        url = data.get('url', '').strip()

        if not url:
            self.send_json({"success": False, "error": "URL 不能为空"}, 400)
            return

        print(f"\n🔍 正在抓取: {url}")

        try:
            # 判断平台并抓取
            if is_reddit_url(url):
                result = fetch_reddit_post(url)
                platform = "reddit"
            else:
                result = fetch_tweet(url)
                platform = "x"

            if not result.get("success"):
                self.send_json({
                    "success": False,
                    "error": result.get("error", "抓取失败")
                })
                return

            # 简化数据
            content = result.get("content", {})
            simplified = {
                "id": len(fetched_results) + 1,
                "platform": platform,
                "url": url,
                "title": content.get("title", ""),
                "author": content.get("author", content.get("username", "")),
                "content": content.get("full_text") or content.get("text") or content.get("title", ""),
                "content_preview": self._make_preview(content.get("full_text") or content.get("text") or "", 200),
                "likes": content.get("likes", 0),
                "retweets": content.get("retweets", 0),
                "views": content.get("views", 0),
                "media_count": len(content.get("media", [])),
                "fetched_at": "刚刚"
            }

            # 保存到历史
            fetched_results.insert(0, simplified)

            print(f"✅ 抓取成功: {simplified['title'][:50] if simplified['title'] else simplified['content_preview'][:50]}...")

            self.send_json({"success": True, "data": simplified})

        except Exception as e:
            print(f"❌ 抓取失败: {e}")
            self.send_json({"success": False, "error": str(e)}, 500)

    def _make_preview(self, text, max_length=200):
        """生成预览文本"""
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."

    def serve_file(self, file_path, content_type):
        """提供静态文件"""
        try:
            with open(file_path, 'rb') as f:
                content = f.read()
            self.send_response(200)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', len(content))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            print(f"文件读取失败 {file_path}: {e}")
            self.send_error(404)

    def send_json(self, data, status=200):
        """发送 JSON 响应"""
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))

    def do_OPTIONS(self):
        """处理 OPTIONS 请求（CORS 预检）"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()


def run_server(port=8080):
    """启动服务器"""
    server_address = ('', port)
    httpd = HTTPServer(server_address, Handler)
    print(f"\n🚀 X-Fetcher 演示服务器启动成功！")
    print(f"📍 访问地址: http://localhost:{port}")
    print(f"📖 API 文档:")
    print(f"   POST /api/fetch - 抓取 URL")
    print(f"   GET  /api/history - 获取历史")
    print(f"\n按 Ctrl+C 停止服务器\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 服务器已停止")
        httpd.shutdown()


if __name__ == '__main__':
    run_server()
