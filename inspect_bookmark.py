import sys
import json
import os

os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from bookmarks import export_bookmarks

print("正在获取最新的一条书签样本以分析数据结构...", file=sys.stderr)
bookmarks = export_bookmarks(max_pages=1)

if not bookmarks:
    print(json.dumps({"error": "未从账号获取到任何书签！"}, ensure_ascii=False))
else:
    print("----- 最新书签的数据结构与类型预览 -----")
    print(json.dumps(bookmarks[0], indent=4, ensure_ascii=False))

