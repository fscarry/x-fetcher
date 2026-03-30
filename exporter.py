import os
import json

class MarkdownExporter:
    def __init__(self, base_dir="archive/bookmarks"):
        self.base_dir = base_dir
        if not os.path.exists(self.base_dir):
            os.makedirs(self.base_dir)

    def export(self, doc_data, local_media_paths=None):
        """
        doc_data: 数据库中的一行数据 (dict)
        local_media_paths: 本地媒体路径映射列表
        """
        tweet_id = doc_data.get("post_id")
        tweet_dir = os.path.join(self.base_dir, tweet_id)
        if not os.path.exists(tweet_dir):
            os.makedirs(tweet_dir)

        filepath = os.path.join(tweet_dir, "content.md")
        
        ai_summary = doc_data.get('ai_summary') or "尚未进行 AI 处理"
        ai_summary_fmt = ai_summary.replace(chr(10), chr(10)+'  ')
        
        # 构建 YAML Frontmatter
        frontmatter = [
            "---",
            f"id: '{tweet_id}'",
            f"author: '{doc_data.get('author', '')}'",
            f"username: '{doc_data.get('username', '')}'",
            f"url: {doc_data.get('url', '')}",
            f"created_at: '{doc_data.get('created_at', '')}'",
            f"ai_summary: |-\n  {ai_summary_fmt}",
            "---"
        ]
        
        # 构建正文
        content = [
            f"# {doc_data.get('author', 'Unknown Post')}",
            "",
            "> [!ABSTRACT] AI 智能萃取",
            f"> {doc_data.get('ai_summary', '尚未进行 AI 处理')}",
            "",
            "## 原始推文内容",
            "",
            doc_data.get("content", ""),
            ""
        ]
        
        # 插入本地媒体
        if local_media_paths:
            content.append("## 媒体附件")
            content.append("")
            for path in local_media_paths:
                if path.lower().endswith(('.png', '.jpg', '.jpeg', '.gif')):
                    content.append(f"![media]({path})")
                else:
                    content.append(f"[附件]({path})")
            content.append("")

        # 写入文件
        with open(filepath, "w", encoding="utf-8") as f:
            f.write("\n".join(frontmatter) + "\n\n" + "\n".join(content))
        
        # 备份一份原始 JSON
        raw_path = os.path.join(tweet_dir, "raw.json")
        with open(raw_path, "w", encoding="utf-8") as f:
            f.write(doc_data.get("raw_data", "{}"))
            
        return filepath
