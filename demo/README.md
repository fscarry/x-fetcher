# X-Fetcher 最小化演示

单文件快速演示版本，无需数据库，5秒启动。

## 文件结构

```
demo/
├── server.py      # 演示服务器 (Python + HTTP)
├── index.html     # 前端界面 (单文件完整 UI)
├── start.bat      # Windows 启动脚本
├── start.sh       # Linux/Mac 启动脚本
└── README.md      # 本文件
```

## 快速开始

### Windows
```bash
cd demo
start.bat
```

### Linux/Mac
```bash
cd demo
chmod +x start.sh
./start.sh
```

### 手动启动
```bash
cd demo
python server.py
```

## 访问

- 🌐 前端界面: http://localhost:8080
- 📡 API 地址: http://localhost:8080/api/fetch

## 功能

✅ 抓取 X/Twitter 帖子
✅ 抓取 Reddit 帖子
✅ 实时显示结果
✅ 抓取历史记录 (内存存储)
✅ 响应式界面

## 与完整版对比

| 功能 | 演示版 | 完整版 |
|------|--------|--------|
| 数据库 | ❌ 内存 | ✅ Supabase |
| 用户认证 | ❌ 无 | ✅ JWT |
| 向量化搜索 | ❌ 无 | ✅ OpenAI + pgvector |
| 文件存储 | ❌ 无 | ✅ Supabase Storage |
| 书签同步 | ❌ 无 | ✅ Firefox Cookie |
| 批量处理 | ❌ 单条 | ✅ 并发批量 |

## API 文档

### POST /api/fetch
抓取单个 URL

**请求体:**
```json
{
  "url": "https://x.com/user/status/123...",
  "download_images": true,
  "save_markdown": true
}
```

**响应:**
```json
{
  "success": true,
  "data": {
    "id": 1,
    "platform": "x",
    "title": "...",
    "author": "username",
    "content_preview": "...",
    "likes": 123,
    "retweets": 45,
    "views": 6789
  }
}
```

### GET /api/history
获取抓取历史

## 注意事项

1. **数据不持久化** - 重启服务器后数据丢失
2. **单用户** - 无用户隔离
3. **简单预览** - 无 Markdown 下载功能
4. **测试用** - 用于快速验证核心功能

## 升级到完整版

演示验证成功后，使用完整版架构：

```bash
cd ..
pip install -r requirements.txt
cd frontend && npm install
```

然后按照主 README 启动完整服务。