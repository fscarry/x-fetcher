# X Fetcher v2.0 快速启动指南

## 1. 安装依赖

```bash
# 安装 Python 依赖
pip install -r requirements.txt

# 安装可选依赖（完整功能）
pip install -r requirements-full.txt
```

## 2. 启动依赖服务

### 方式一：使用 Docker Compose（推荐）

```bash
# 启动 Redis 和 Meilisearch
docker-compose up -d

# 查看状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

### 方式二：手动安装

**安装 Redis：**
```bash
# macOS
brew install redis
brew services start redis

# Windows (Chocolatey)
choco install redis-64
redis-server

# Linux (Ubuntu)
sudo apt-get install redis-server
sudo systemctl start redis
```

**安装 Meilisearch：**
```bash
# macOS
brew install meilisearch
meilisearch --master-key masterKey

# 或使用 Docker
docker run -it --rm -p 7700:7700 -e MEILI_MASTER_KEY=masterKey getmeili/meilisearch:v1.6
```

## 3. 启动 Celery Worker

```bash
# 方式一：使用脚本
python start_worker.py

# 方式二：直接启动
python -m celery -A x_fetcher.core.tasks worker --loglevel=info -Q fetch,process,index -c 2

# 方式三：后台运行（Windows 使用 pythonw，Linux 使用 nohup）
pythonw start_worker.py
```

**Worker 队列说明：**
- `fetch`: 内容抓取任务（高优先级）
- `process`: AI 处理任务（中等优先级）
- `index`: 索引任务（低优先级）

## 4. 使用 CLI

### 基础命令

```bash
# 抓取单个 URL（异步）
python -m x_fetcher.cli fetch "https://x.com/user/status/123"

# 同步书签（异步批量处理）
python -m x_fetcher.cli bookmarks

# 搜索内容
python -m x_fetcher.cli search "AI 提示词" --limit 10

# 查看统计
python -m x_fetcher.cli stats

# 查看插件列表
python -m x_fetcher.cli plugins --list
```

### 使用 Celery 任务（程序化）

```python
from x_fetcher.core.tasks import (
    fetch_content_task,
    sync_bookmarks_task,
    get_task_status,
)

# 异步抓取内容
result = fetch_content_task.apply_async(
    args=["https://x.com/user/status/123"],
    priority=0,  # 高优先级
)
print(f"任务ID: {result.id}")

# 检查任务状态
status = get_task_status(result.id)
print(f"状态: {status['state']}")

# 批量同步书签
result = sync_bookmarks_task.delay(max_pages=5)
print(f"同步任务已启动: {result.id}")
```

## 5. 使用搜索功能

### Python API

```python
from x_fetcher.core.search import get_search_client

# 获取搜索客户端
client = get_search_client()

# 执行搜索
results = client.search(
    query="AI 提示词",
    filters="platform = 'x_twitter' AND tags = 'AI'",
    sort=["created_at:desc"],
    limit=20,
)

# 处理结果
for hit in results["hits"]:
    print(f"{hit['title']} by {hit['author']}")
    print(f"  高亮: {hit.get('highlight', {}).get('content', '')}")
```

### CLI 搜索

```bash
# 基础搜索
python -m x_fetcher.cli search "Claude Code"

# 限制结果数
python -m x_fetcher.cli search "AI" --limit 50
```

## 6. 监控任务

### Flower 监控面板

```bash
# 启动 Flower（在另一个终端）
python -m celery -A x_fetcher.core.tasks flower --port=5555

# 打开浏览器访问
open http://localhost:5555
```

### CLI 查看任务状态

```python
from x_fetcher.core.tasks import get_queue_stats

stats = get_queue_stats()
print(f"活跃任务: {stats['active_tasks']}")
print(f"计划任务: {stats['scheduled_tasks']}")
```

## 7. 数据迁移

### 从旧版数据库迁移

```python
from x_fetcher.core import get_db

db = get_db()
db.init_schema()

# 自动从旧版数据库迁移
migrated = db.migrate_from_v1()
print(f"已迁移 {migrated} 条记录")

# 重新索引到 Meilisearch
from x_fetcher.core.search import get_search_client
client = get_search_client()
client.reindex_all()
```

## 8. 常见问题

### Q: Redis 连接失败
**A:** 确保 Redis 服务已启动
```bash
redis-cli ping  # 应返回 PONG
```

### Q: Meilisearch 连接失败
**A:** 检查环境变量和服务状态
```bash
curl http://localhost:7700/health
echo $MEILISEARCH_URL
echo $MEILISEARCH_KEY
```

### Q: Worker 没有处理任务
**A:** 检查 Worker 是否正确启动
```bash
# 查看已注册的队列
python -m celery -A x_fetcher.core.tasks inspect registered

# 查看活动 Worker
python -m celery -A x_fetcher.core.tasks inspect active
```

### Q: 如何清空任务队列
**A:**
```bash
# 清空所有队列
python -m celery -A x_fetcher.core.tasks purge

# 或强制停止并清空
redis-cli FLUSHDB
```

## 9. 性能优化建议

### 增加 Worker 并发
```bash
# 根据 CPU 核心数调整
python start_worker.py --concurrency 4
```

### 分离队列到不同 Worker
```bash
# Terminal 1: 只处理抓取任务
python -m celery -A x_fetcher.core.tasks worker -Q fetch -c 4

# Terminal 2: 只处理 AI 任务
python -m celery -A x_fetcher.core.tasks worker -Q process -c 2

# Terminal 3: 只处理索引任务
python -m celery -A x_fetcher.core.tasks worker -Q index -c 2
```

### 调整任务超时
```bash
# 设置环境变量
export CELERY_TASK_TIMEOUT=600  # 10分钟
```

## 10. 关闭服务

```bash
# 停止 Celery Worker
# 按 Ctrl+C 或在另一个终端：
python -m celery -A x_fetcher.core.tasks control shutdown

# 停止 Docker 服务
docker-compose down

# 停止 Redis (如果手动启动)
redis-cli shutdown
```