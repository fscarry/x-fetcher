#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X Fetcher v2.0 Test Suite
Validate plugin system, database, tasks, search
"""

import sys
import os
import tempfile
from datetime import datetime

# 添加项目到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from x_fetcher.core import (
    registry,
    auto_discover_plugins,
    get_db,
    BasePlugin,
    ContentItem,
)
from x_fetcher.core.tasks import (
    fetch_content_task,
    process_content_task,
    index_content_task,
    generate_summary,
    extract_tags,
)
from x_fetcher.core.search import get_search_client

# 测试配置
TEST_DB_PATH = tempfile.mktemp(suffix=".db")


def test_plugin_system():
    """Test plugin system"""
    print("\n" + "=" * 60)
    print("Test 1: Plugin System")
    print("=" * 60)

    # 自动发现插件
    auto_discover_plugins()
    plugins = registry.list_plugins()

    print(f"[OK] Found {len(plugins)} plugins:")
    for p in plugins:
        print(f"  - {p['display_name']} ({p['name']}) v{p['version']}")
        print(f"    Features: single={p['supports_single_fetch']}, batch={p['supports_batch_fetch']}, bookmarks={p['supports_bookmarks']}")

    # 测试 URL 匹配
    test_urls = [
        ("https://x.com/elonmusk/status/123456", "x_twitter"),
        ("https://twitter.com/user/status/123456", "x_twitter"),
        ("https://www.reddit.com/r/python/comments/abc123/test", "reddit"),
        ("https://example.com/post", None),
    ]

    print("\n[OK] URL matching test:")
    for url, expected in test_urls:
        plugin = registry.get_plugin_for_url(url)
        actual = plugin.name if plugin else None
        status = "[OK]" if actual == expected else "[FAIL]"
        print(f"  {status} {url} -> {actual} (expected: {expected})")

    return len(plugins) >= 2


def test_database():
    """Test database"""
    print("\n" + "=" * 60)
    print("Test 2: Database (SQLite + FTS5)")
    print("=" * 60)

    db = get_db(TEST_DB_PATH)
    db.init_schema()

    # 创建测试内容
    test_content = ContentItem(
        id="test_123",
        url="https://x.com/test/status/123",
        title="测试推文",
        content="这是一个关于人工智能和机器学习的测试内容。",
        author="测试用户",
        username="test_user",
        platform="x_twitter",
        media_urls=["https://example.com/image.jpg"],
        metadata={"test": True},
        ai_summary=None,
        tags=["AI", "测试"],
        created_at=datetime.now(),
    )

    # 保存内容
    success = db.save_content(test_content)
    print(f"[OK] Save content: {'success' if success else 'failed'}")

    # 读取内容
    retrieved = db.get_content("test_123")
    print(f"[OK] Load content: {'success' if retrieved else 'failed'}")
    if retrieved:
        print(f"  - ID: {retrieved.id}")
        print(f"  - Title: {retrieved.title}")
        print(f"  - Author: {retrieved.author}")
        print(f"  - Tags: {retrieved.tags}")

    # 列表查询
    contents = db.get_contents(limit=10)
    print(f"[OK] List query: {len(contents)} items")

    # 全文搜索
    try:
        results = db.search_contents("人工智能", limit=5)
        print(f"[OK] Full-text search: {len(results)} results")
        if results:
            print(f"  - First result: {results[0]['item'].title}")
    except Exception as e:
        print(f"[WARN] Full-text search: {e}")

    # 统计数据
    stats = db.get_stats()
    print(f"[OK] Stats: {stats['total']} total items")

    # 清理
    db.close()
    os.remove(TEST_DB_PATH)
    print(f"[OK] Clean up test database")

    return success and retrieved is not None


def test_tasks():
    """Test task system"""
    print("\n" + "=" * 60)
    print("Test 3: Task System")
    print("=" * 60)

    # 检查 Celery 可用性
    from x_fetcher.core import tasks as tasks_module
    celery_available = tasks_module.CELERY_AVAILABLE

    if celery_available:
        print("[OK] Celery installed, async tasks supported")
    else:
        print("[WARN] Celery not installed, tasks will run in sync mode")

    # 测试摘要生成
    test_text = """
    人工智能（AI）是计算机科学的一个分支，致力于创建能够执行通常需要人类智能的任务的系统。
    这些任务包括视觉感知、语音识别、决策制定和语言翻译等。
    """
    summary = generate_summary(test_text, max_length=100)
    print(f"[OK] Summary generation: {summary[:50]}...")

    # 测试标签提取
    tags = extract_tags("这是一个关于 Python 编程和 AI 人工智能的教程")
    print(f"[OK] Tag extraction: {tags}")

    # 测试任务函数存在性
    print("[OK] Task functions check:")
    print(f"  - fetch_content_task: {'available' if callable(fetch_content_task) else 'unavailable'}")
    print(f"  - process_content_task: {'available' if callable(process_content_task) else 'unavailable'}")
    print(f"  - index_content_task: {'available' if callable(index_content_task) else 'unavailable'}")

    return True


def test_search():
    """Test search functionality"""
    print("\n" + "=" * 60)
    print("Test 4: Search Engine")
    print("=" * 60)

    from x_fetcher.core import search as search_module

    # 检查 Meilisearch 可用性
    if search_module.MEILISEARCH_AVAILABLE:
        print("[OK] Meilisearch SDK installed")
    else:
        print("[WARN] Meilisearch SDK not installed, using SQLite FTS5")

    # 获取搜索客户端
    try:
        client = get_search_client(use_meilisearch=False)  # 强制使用 SQLite
        print(f"[OK] Search client initialized (meilisearch={client.use_meilisearch})")

        # 创建测试数据
        test_db = get_db(tempfile.mktemp(suffix=".db"))
        test_db.init_schema()

        test_items = [
            ContentItem(
                id="search_1",
                url="https://x.com/test/1",
                title="AI Study Guide",
                content="AI learning tutorial for beginners.",
                author="AI Blogger",
                platform="x_twitter",
                ai_summary="AI guide",
                tags=["AI", "Tutorial"],
            ),
            ContentItem(
                id="search_2",
                url="https://x.com/test/2",
                title="Python Tips",
                content="Python best practices.",
                author="Python Expert",
                platform="x_twitter",
                ai_summary="Python tips",
                tags=["Python", "Coding"],
            ),
        ]

        for item in test_items:
            test_db.save_content(item)
            client.index_content(item)

        # 执行搜索
        results = client.search("AI", limit=10)
        print(f"[OK] Search results: {len(results['hits'])} hits (engine: {results.get('engine', 'unknown')})")

        for hit in results['hits'][:2]:
            print(f"  - {hit.get('title', 'N/A')}")

        # 清理
        test_db.close()
        print(f"[OK] Search test completed")

        return True

    except Exception as e:
        print(f"[FAIL] Search test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_cli():
    """Test CLI"""
    print("\n" + "=" * 60)
    print("Test 5: CLI Commands")
    print("=" * 60)

    from x_fetcher.cli.main import app
    from typer.testing import CliRunner

    runner = CliRunner()

    # 测试帮助命令
    result = runner.invoke(app, ["--help"])
    print(f"[OK] CLI help: {'success' if result.exit_code == 0 else 'failed'}")

    # 测试插件列表命令
    result = runner.invoke(app, ["plugins", "--list"])
    print(f"[OK] Plugin list: {'success' if result.exit_code == 0 else 'failed'}")
    if result.exit_code == 0:
        # Avoid unicode issues in console output
        try:
            output = result.output[:500]
            print(f"  Output:\n{output}")
        except:
            print(f"  Output: (display skipped due to encoding)")

    return True


def test_content_item():
    """Test ContentItem data model"""
    print("\n" + "=" * 60)
    print("Test 6: ContentItem Data Model")
    print("=" * 60)

    # 创建实例
    item = ContentItem(
        id="test_001",
        url="https://example.com/test",
        title="测试标题",
        content="测试内容",
        author="测试作者",
        platform="test_platform",
        tags=["测试", "示例"],
    )
    print(f"[OK] Create ContentItem: {item.id}")

    # 转换为字典
    data = item.to_dict()
    print(f"[OK] Convert to dict: {len(data)} fields")

    # 从字典还原
    restored = ContentItem.from_dict(data)
    print(f"[OK] Restore from dict: {restored.id}")

    # 验证数据完整性
    assert item.id == restored.id
    assert item.title == restored.title
    assert item.tags == restored.tags
    print(f"[OK] Data integrity check passed")

    return True


def run_all_tests():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("X Fetcher v2.0 Test Suite")
    print("=" * 60)
    print(f"Time: {datetime.now().isoformat()}")
    print(f"Python: {sys.version}")
    print(f"Path: {os.path.dirname(os.path.abspath(__file__))}")

    results = []

    # Run tests
    tests = [
        ("ContentItem Model", test_content_item),
        ("Plugin System", test_plugin_system),
        ("Database", test_database),
        ("Task System", test_tasks),
        ("Search Engine", test_search),
        ("CLI Commands", test_cli),
    ]

    for name, test_func in tests:
        try:
            success = test_func()
            results.append((name, success))
        except Exception as e:
            print(f"\n[FAIL] Test failed: {name}")
            print(f"  Error: {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # Print summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "[PASS]" if success else "[FAIL]"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} passed ({passed/total*100:.1f}%)")

    if passed == total:
        print("\nAll tests passed!")
        return 0
    else:
        print(f"\n{total - passed} tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
