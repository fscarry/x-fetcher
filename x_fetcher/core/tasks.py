"""
X Fetcher - Celery 异步任务队列
支持内容抓取、处理和索引的异步执行
"""

import os
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from functools import wraps

from .database import get_db
from .registry import registry
from .base_plugin import ContentItem, FetchError, AuthError, RateLimitError

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 可选导入 Celery
try:
    from celery import Celery
    from celery.signals import task_prerun, task_postrun, task_failure
    CELERY_AVAILABLE = True
except ImportError:
    CELERY_AVAILABLE = False
    Celery = None

# Celery 配置
REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

# 初始化 Celery App（如果可用）
if CELERY_AVAILABLE:
    app = Celery(
        'x_fetcher',
        broker=REDIS_URL,
        backend=REDIS_URL,
        include=['x_fetcher.core.tasks']
    )

    # Celery 配置
    app.conf.update(
        task_serializer='json',
        accept_content=['json'],
        result_serializer='json',
        timezone='Asia/Shanghai',
        enable_utc=True,
        task_track_started=True,
        task_time_limit=300,
        task_soft_time_limit=240,
        result_expires=3600,
        result_extended=True,
        task_default_retry_delay=60,
        task_max_retries=3,
        task_routes={
            'x_fetcher.core.tasks.fetch_content_task': {'queue': 'fetch', 'routing_key': 'fetch'},
            'x_fetcher.core.tasks.process_content_task': {'queue': 'process', 'routing_key': 'process'},
            'x_fetcher.core.tasks.index_content_task': {'queue': 'index', 'routing_key': 'index'},
            'x_fetcher.core.tasks.sync_bookmarks_task': {'queue': 'fetch', 'routing_key': 'fetch'},
        },
        task_queue_max_priority=10,
        task_default_priority=5,
    )

    # 信号处理
    @task_prerun.connect
    def task_started_handler(sender=None, task_id=None, task=None, **extras):
        logger.info(f"Task {task.name}[{task_id}] started")

    @task_postrun.connect
    def task_completed_handler(sender=None, task_id=None, retval=None, state=None, **extras):
        logger.info(f"Task {task.name}[{task_id}] completed with state: {state}")

    @task_failure.connect
    def task_failed_handler(sender=None, task_id=None, exception=None, **extras):
        logger.error(f"Task {sender.name}[{task_id}] failed: {exception}")

else:
    app = None
    logger.warning("Celery not available. Tasks will run synchronously.")


# ============ 任务装饰器 ============

def task_decorator(bind=False, max_retries=3, default_retry_delay=60):
    """兼容装饰器 - Celery 可用时用 Celery，否则直接执行"""
    def decorator(func):
        if CELERY_AVAILABLE and app:
            # 使用 Celery 的任务装饰器
            return app.task(bind=bind, max_retries=max_retries)(func)
        else:
            # 同步执行模式
            @wraps(func)
            def wrapper(*args, **kwargs):
                # 如果 bind=True，第一个参数是 self (task 实例)
                if bind:
                    # 创建一个模拟的 task 对象
                    class MockTask:
                        def retry(self, exc=None, countdown=0, max_retries=None):
                            logger.warning(f"Retry not available in sync mode: {exc}")
                            raise exc if exc else Exception("Task failed")
                        @property
                        def request(self):
                            class MockRequest:
                                retries = 0
                            return MockRequest()
                    args = (MockTask(),) + args

                try:
                    result = func(*args, **kwargs)
                    return result
                except Exception as e:
                    logger.error(f"Task {func.__name__} failed: {e}")
                    raise

            # 添加 apply_async 方法（同步模拟）
            def apply_async(args=None, kwargs=None, **options):
                logger.info(f"Executing {func.__name__} synchronously")
                result = wrapper(*(args or []), **(kwargs or {}))
                return MockAsyncResult(result)

            wrapper.apply_async = apply_async
            wrapper.delay = lambda *args, **kwargs: apply_async(args=args, kwargs=kwargs)
            return wrapper

    return decorator


class MockAsyncResult:
    """模拟 Celery AsyncResult"""
    def __init__(self, result):
        self.id = "sync-" + datetime.now().strftime("%Y%m%d%H%M%S")
        self._result = result

    def get(self):
        return self._result


# ============ 任务状态追踪 ============

def update_task_status(task_id: str, task_type: str, status: str,
                       content_id: Optional[str] = None,
                       result: Optional[Dict] = None,
                       error_message: Optional[str] = None):
    """更新任务状态到数据库"""
    try:
        db = get_db()
        conn = db._get_connection()
        cursor = conn.cursor()

        completed_at = datetime.now().isoformat() if status in ['completed', 'failed'] else None

        cursor.execute("""
            INSERT OR REPLACE INTO task_status
            (task_id, content_id, task_type, status, result, error_message, created_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, COALESCE(
                (SELECT created_at FROM task_status WHERE task_id = ?),
                CURRENT_TIMESTAMP
            ), ?)
        """, (task_id, content_id, task_type, status,
              json.dumps(result) if result else None,
              error_message, task_id, completed_at))

        conn.commit()
    except Exception as e:
        logger.error(f"Failed to update task status: {e}")


# ============ 任务定义 ============

@task_decorator(bind=True, max_retries=3)
def fetch_content_task(self, url: str, plugin_name: Optional[str] = None, priority: int = 5):
    """
    抓取内容任务

    Args:
        url: 要抓取的 URL
        plugin_name: 指定插件名称（可选）
        priority: 任务优先级

    Returns:
        抓取结果字典
    """
    logger.info(f"Fetching content from {url}")

    try:
        # 获取插件
        if plugin_name:
            plugin = registry.get_plugin(plugin_name)
        else:
            plugin = registry.get_plugin_for_url(url)

        if not plugin:
            raise FetchError(f"No plugin available for URL: {url}")

        # 执行抓取
        content = plugin.fetch(url)

        # 保存到数据库
        db = get_db()
        db.init_schema()
        db.save_content(content)

        # 触发处理任务（如果 Celery 可用则异步，否则同步）
        if CELERY_AVAILABLE:
            process_content_task.apply_async(
                args=[content.id],
                priority=priority + 1,
                countdown=1
            )
        else:
            process_content_task(content.id)

        return {
            "status": "success",
            "content_id": content.id,
            "platform": content.platform,
            "title": content.title,
        }

    except AuthError as exc:
        logger.error(f"Authentication error: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            raise self.retry(exc=exc, max_retries=0)
        raise

    except RateLimitError as exc:
        logger.warning(f"Rate limited: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            retry_after = exc.retry_after or 60
            raise self.retry(exc=exc, countdown=retry_after)
        raise

    except FetchError as exc:
        logger.error(f"Fetch error: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            countdown = 60 * (2 ** self.request.retries)
            raise self.retry(exc=exc, countdown=countdown)
        raise

    except Exception as exc:
        logger.exception(f"Unexpected error: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            raise self.retry(exc=exc, countdown=60)
        raise


@task_decorator(max_retries=2)
def process_content_task(content_id: str):
    """
    处理内容任务 - AI 摘要、标签分类

    Args:
        content_id: 内容 ID

    Returns:
        处理结果字典
    """
    logger.info(f"Processing content {content_id}")

    try:
        db = get_db()
        content = db.get_content(content_id)

        if not content:
            raise ValueError(f"Content not found: {content_id}")

        # 调用 Ollama 生成摘要
        summary = generate_summary(content.content)

        # 简单标签分类（基于关键词）
        tags = extract_tags(content.content + " " + (content.title or ""))

        # 更新数据库
        content.ai_summary = summary
        content.tags = tags
        content.status = "processed"
        db.save_content(content)

        # 触发索引任务
        if CELERY_AVAILABLE:
            index_content_task.apply_async(args=[content_id], priority=7, countdown=1)
        else:
            index_content_task(content_id)

        return {
            "status": "success",
            "content_id": content_id,
            "summary": summary[:100] + "..." if len(summary) > 100 else summary,
            "tags": tags,
        }

    except Exception as exc:
        logger.exception(f"Processing error: {exc}")
        raise


@task_decorator(max_retries=2)
def index_content_task(content_id: str):
    """
    索引内容任务 - 添加到搜索引擎

    Args:
        content_id: 内容 ID

    Returns:
        索引结果字典
    """
    logger.info(f"Indexing content {content_id}")

    try:
        # 尝试 Meilisearch
        try:
            from .search import get_search_client
            search_client = get_search_client()

            db = get_db()
            content = db.get_content(content_id)

            if content:
                search_client.index_content(content)
                db.update_status(content_id, "archived")

                return {
                    "status": "success",
                    "content_id": content_id,
                    "search_engine": "meilisearch",
                }
        except Exception as e:
            logger.warning(f"Meilisearch indexing failed: {e}, using SQLite FTS5 instead")

        # 备用：SQLite FTS5 已自动更新
        db = get_db()
        db.update_status(content_id, "archived")

        return {
            "status": "success",
            "content_id": content_id,
            "search_engine": "sqlite_fts5",
        }

    except Exception as exc:
        logger.exception(f"Indexing error: {exc}")
        raise


@task_decorator(bind=True, max_retries=3)
def sync_bookmarks_task(self, plugin_name: str = "x_twitter", max_pages: Optional[int] = None):
    """
    同步书签任务

    Args:
        plugin_name: 插件名称
        max_pages: 最大页数

    Returns:
        同步结果字典
    """
    logger.info(f"Syncing bookmarks with {plugin_name}")

    try:
        plugin = registry.get_plugin(plugin_name)
        if not plugin or not plugin.supports_bookmarks:
            raise ValueError(f"Plugin {plugin_name} does not support bookmarks")

        cursor = None
        page = 0
        total_items = 0
        new_items = 0

        db = get_db()
        db.init_schema()

        while True:
            page += 1
            if max_pages and page > max_pages:
                break

            items, cursor = plugin.fetch_batch(cursor=cursor)

            if not items:
                break

            for item in items:
                total_items += 1
                # 保存内容（如果不存在）
                existing = db.get_content(item.id)
                if not existing:
                    db.save_content(item)
                    new_items += 1

                    # 为每个新书签触发处理任务
                    if CELERY_AVAILABLE:
                        process_content_task.apply_async(
                            args=[item.id],
                            priority=6,
                            countdown=2
                        )
                    else:
                        process_content_task(item.id)

            if not cursor:
                break

        return {
            "status": "success",
            "total_processed": total_items,
            "new_items": new_items,
            "pages": page,
        }

    except AuthError as exc:
        logger.error(f"Authentication error: {exc}")
        raise

    except RateLimitError as exc:
        logger.warning(f"Rate limited: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            retry_after = exc.retry_after or 60
            raise self.retry(exc=exc, countdown=retry_after)
        raise

    except Exception as exc:
        logger.exception(f"Sync error: {exc}")
        if CELERY_AVAILABLE and hasattr(self, 'retry'):
            raise self.retry(exc=exc, countdown=60)
        raise


# ============ 辅助函数 ============

def generate_summary(text: str, max_length: int = 200) -> str:
    """生成文本摘要（使用 Ollama 或简单截断）"""
    import os
    import requests

    # 如果内容较短，直接返回
    if len(text) <= max_length:
        return text

    # 尝试调用 Ollama
    try:
        ollama_url = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
        model = os.environ.get("OLLAMA_MODEL", "nemotron-3-nano:4b")

        prompt = f"""[INST] 请用中文简要总结以下内容（100字内），不要添加额外说明：

{text[:2000]}

总结：[/INST]"""

        resp = requests.post(
            ollama_url,
            json={
                "model": model,
                "prompt": prompt,
                "stream": False,
                "options": {"num_predict": 150, "temperature": 0.3},
            },
            timeout=60,
        )

        if resp.status_code == 200:
            summary = resp.json().get("response", "").strip()
            for prefix in ["总结：", "摘要：", "以下是", "这段内容"]:
                if summary.startswith(prefix):
                    summary = summary[len(prefix):].strip()
            return summary if summary else text[:max_length]

    except Exception as e:
        logger.warning(f"Ollama summary failed: {e}")

    # 备用：简单截断
    return text[:max_length] + "..."


def extract_tags(text: str) -> list:
    """从文本中提取标签"""
    import re

    tech_keywords = {
        "AI": ["ai", "人工智能", "artificial intelligence", "machine learning"],
        "编程": ["编程", "code", "coding", "programming", "开发"],
        "Python": ["python", "py"],
        "JavaScript": ["javascript", "js", "typescript", "ts"],
        "提示词": ["提示词", "prompt", "提示工程"],
        "教程": ["教程", "指南", "guide", "tutorial"],
        "工具": ["工具", "tool", "软件", "app"],
        "创业": ["创业", "startup", "副业", "赚钱"],
        "产品": ["产品", "产品经理", "product"],
        "设计": ["设计", "design", "ui", "ux"],
        "开源": ["开源", "open source", "github"],
        "新闻": ["新闻", "news", "资讯"],
    }

    text_lower = text.lower()
    tags = []

    for tag, keywords in tech_keywords.items():
        if any(kw in text_lower for kw in keywords):
            tags.append(tag)

    return tags[:5]


# ============ 任务管理接口 ============

def get_task_status(task_id: str) -> Optional[Dict[str, Any]]:
    """获取任务状态"""
    if not CELERY_AVAILABLE or not app:
        return {"task_id": task_id, "state": "SYNC", "result": None}

    try:
        result = app.AsyncResult(task_id)
        return {
            "task_id": task_id,
            "state": result.state,
            "result": result.result if result.ready() else None,
        }
    except Exception as e:
        logger.error(f"Failed to get task status: {e}")
        return None


def revoke_task(task_id: str, terminate: bool = False):
    """撤销任务"""
    if not CELERY_AVAILABLE or not app:
        logger.warning("Cannot revoke task in sync mode")
        return False

    try:
        app.control.revoke(task_id, terminate=terminate)
        return True
    except Exception as e:
        logger.error(f"Failed to revoke task: {e}")
        return False


def get_queue_stats() -> Dict[str, Any]:
    """获取队列统计"""
    if not CELERY_AVAILABLE or not app:
        return {"mode": "sync", "active_tasks": 0}

    try:
        inspector = app.control.inspect()

        active = inspector.active() or {}
        scheduled = inspector.scheduled() or {}
        reserved = inspector.reserved() or {}

        return {
            "mode": "async",
            "active_tasks": sum(len(t) for t in active.values()),
            "scheduled_tasks": sum(len(t) for t in scheduled.values()),
            "reserved_tasks": sum(len(t) for t in reserved.values()),
        }
    except Exception as e:
        logger.error(f"Failed to get queue stats: {e}")
        return {"error": str(e)}


# 启动 Worker 的命令：
# celery -A x_fetcher.core.tasks worker --loglevel=info -Q fetch,process,index
# 监控命令：
# celery -A x_fetcher.core.tasks flower --port=5555
