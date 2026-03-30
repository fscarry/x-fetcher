import os
import requests
import shutil
import time
from urllib.parse import urlparse

class MediaDownloader:
    def __init__(self, base_dir="archive/media"):
        self.base_dir = base_dir
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)
            
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://x.com/"
        }

    def download(self, url, tweet_id):
        """下载媒体文件并返回本地相对路径"""
        if not url:
            return None
            
        # 提取文件名和扩展名
        parsed_url = urlparse(url)
        filename = os.path.basename(parsed_url.path)
        if "." not in filename: # 处理无扩展名情况
            filename += ".jpg"
            
        # 建立推文专属目录
        tweet_dir = os.path.join(self.base_dir, tweet_id)
        if not os.path.exists(tweet_dir):
            os.makedirs(tweet_dir)
            
        local_path = os.path.join(tweet_dir, filename)
        
        # 如果文件已存在则跳过
        if os.path.exists(local_path):
            return os.path.relpath(local_path, start=os.path.join("archive", "bookmarks", tweet_id))

        try:
            # 对于推特图片，移除拼接的 :large 或 :orig 标志，直接获取原图
            clean_url = url.split("?")[0] if "?" in url else url
            if "twimg.com" in clean_url:
                clean_url += "?format=jpg&name=orig" if "format=" not in url else ""

            resp = requests.get(clean_url, headers=self.headers, stream=True, timeout=20)
            resp.raise_for_status()
            
            with open(local_path, "wb") as f:
                shutil.copyfileobj(resp.raw, f)
            
            # 由于 Markdown 会存放在 archive/bookmarks/[id]/content.md
            # 我们需要返回相对于 content.md 的路径，即 ../../media/[id]/[filename]
            return f"../../media/{tweet_id}/{filename}"
            
        except Exception as e:
            print(f"   ⚠️ 下载媒体失败 ({url}): {e}")
            return url # 失败则回退到原始链接

if __name__ == "__main__":
    # 测试
    dl = MediaDownloader()
    path = dl.download("https://pbs.twimg.com/media/Gkjm-yXbcAAp3D8.jpg", "test_id")
    print(f"Downloaded to: {path}")
