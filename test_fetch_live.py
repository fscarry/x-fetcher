#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
X Fetcher - Live Fetch Test
Test actual URL fetching with X/Twitter and Reddit plugins
"""

import sys
import os
import tempfile
from datetime import datetime

# Set proxy for testing
os.environ["http_proxy"] = "http://127.0.0.1:10808"
os.environ["https_proxy"] = "http://127.0.0.1:10808"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from x_fetcher.core import registry, auto_discover_plugins, get_db
from x_fetcher.core.base_plugin import ContentItem


def test_x_twitter_fetch():
    """Test X/Twitter plugin fetch"""
    print("\n" + "=" * 60)
    print("Test: X/Twitter Plugin Fetch")
    print("=" * 60)

    plugin = registry.get_plugin("x_twitter")
    if not plugin:
        print("[FAIL] X/Twitter plugin not found")
        return False

    # Check health
    health = plugin.health_check()
    print(f"Plugin health: {'OK' if health else 'Not authenticated'}")

    if not health:
        print("[SKIP] Cannot test - not authenticated to X")
        print("  Please ensure you are logged in to x.com in Firefox")
        return None  # Skip

    # Test fetch
    test_url = "https://x.com/elonmusk/status/1898699310151278884"  # Example URL
    print(f"\nFetching: {test_url}")

    try:
        content = plugin.fetch(test_url)
        print(f"[OK] Fetch successful!")
        print(f"  ID: {content.id}")
        print(f"  Author: {content.author} (@{content.username})")
        print(f"  Content: {content.content[:100]}...")
        print(f"  Media: {len(content.media_urls)} items")

        # Save to database
        db = get_db()
        db.init_schema()
        success = db.save_content(content)
        print(f"  Database: {'saved' if success else 'failed'}")

        return True

    except Exception as e:
        print(f"[FAIL] Fetch failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_reddit_fetch():
    """Test Reddit plugin fetch"""
    print("\n" + "=" * 60)
    print("Test: Reddit Plugin Fetch")
    print("=" * 60)

    plugin = registry.get_plugin("reddit")
    if not plugin:
        print("[FAIL] Reddit plugin not found")
        return False

    # Test fetch with a public post
    test_url = "https://www.reddit.com/r/Python/comments/1d2e3f/example_post/"
    # Using a known working URL
    test_url = "https://www.reddit.com/r/learnpython/comments/15k8q8j/what_are_some_good_python_projects_for_beginners/"

    print(f"\nFetching: {test_url}")

    try:
        content = plugin.fetch(test_url)
        print(f"[OK] Fetch successful!")
        print(f"  ID: {content.id}")
        print(f"  Title: {content.title}")
        print(f"  Author: {content.author}")
        print(f"  Content: {content.content[:100] if content.content else '(no text)'}...")
        print(f"  Media: {len(content.media_urls)} items")

        # Save to database
        db = get_db()
        db.init_schema()
        success = db.save_content(content)
        print(f"  Database: {'saved' if success else 'failed'}")

        return True

    except Exception as e:
        print(f"[FAIL] Fetch failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_bookmarks_sync():
    """Test X bookmarks sync"""
    print("\n" + "=" * 60)
    print("Test: X Bookmarks Sync")
    print("=" * 60)

    plugin = registry.get_plugin("x_twitter")
    if not plugin or not plugin.supports_bookmarks:
        print("[FAIL] Bookmarks not supported")
        return False

    if not plugin.health_check():
        print("[SKIP] Not authenticated - skipping bookmarks test")
        return None

    try:
        items, cursor = plugin.fetch_batch(limit=5)
        print(f"[OK] Fetched {len(items)} bookmarks")

        if items:
            for i, item in enumerate(items[:3], 1):
                print(f"  {i}. {item.author}: {item.content[:50]}...")

            # Save to database
            db = get_db()
            db.init_schema()
            saved = 0
            for item in items:
                if db.save_content(item):
                    saved += 1
            print(f"  Database: {saved}/{len(items)} saved")

        return True

    except Exception as e:
        print(f"[FAIL] Bookmarks sync failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_full_pipeline():
    """Test full pipeline: fetch -> process -> index"""
    print("\n" + "=" * 60)
    print("Test: Full Pipeline")
    print("=" * 60)

    from x_fetcher.core.tasks import (
        fetch_content_task,
        process_content_task,
        index_content_task,
    )

    # Use a Reddit URL (doesn't require auth)
    test_url = "https://www.reddit.com/r/technology/comments/18z2x1y/ai_assistant/"

    print(f"\nRunning pipeline for: {test_url}")
    print("  Step 1: Fetch...")

    try:
        result = fetch_content_task(test_url)
        print(f"  [OK] Fetch result: {result}")

        if result and result.get("content_id"):
            content_id = result["content_id"]

            print("  Step 2: Process...")
            process_result = process_content_task(content_id)
            print(f"  [OK] Process result: {process_result}")

            print("  Step 3: Index...")
            index_result = index_content_task(content_id)
            print(f"  [OK] Index result: {index_result}")

            print("\n[OK] Full pipeline completed!")
            return True

    except Exception as e:
        print(f"[FAIL] Pipeline failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def show_database_stats():
    """Show database statistics"""
    print("\n" + "=" * 60)
    print("Database Statistics")
    print("=" * 60)

    db = get_db()
    db.init_schema()

    stats = db.get_stats()
    print(f"Total contents: {stats['total']}")
    print(f"By platform: {stats.get('by_platform', {})}")
    print(f"By status: {stats.get('by_status', {})}")


def run_all_tests():
    """Run all live fetch tests"""
    print("\n" + "=" * 60)
    print("X Fetcher v2.0 - Live Fetch Tests")
    print("=" * 60)
    print(f"Time: {datetime.now().isoformat()}")
    print(f"Python: {sys.version}")

    # Initialize plugins
    auto_discover_plugins()
    print(f"\nPlugins loaded: {[p['name'] for p in registry.list_plugins()]}")

    results = []

    # Run tests
    tests = [
        ("X/Twitter Fetch", test_x_twitter_fetch),
        ("Reddit Fetch", test_reddit_fetch),
        ("Bookmarks Sync", test_bookmarks_sync),
        ("Full Pipeline", test_full_pipeline),
    ]

    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n[ERROR] Test crashed: {name}")
            print(f"  {e}")
            import traceback
            traceback.print_exc()
            results.append((name, False))

    # Show stats
    show_database_stats()

    # Summary
    print("\n" + "=" * 60)
    print("Test Results Summary")
    print("=" * 60)

    passed = sum(1 for _, r in results if r is True)
    skipped = sum(1 for _, r in results if r is None)
    failed = sum(1 for _, r in results if r is False)

    for name, result in results:
        if result is True:
            status = "[PASS]"
        elif result is None:
            status = "[SKIP]"
        else:
            status = "[FAIL]"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed} passed, {skipped} skipped, {failed} failed")

    if failed == 0:
        print("\nAll tests completed!")
        return 0
    else:
        print(f"\n{failed} tests failed")
        return 1


if __name__ == "__main__":
    sys.exit(run_all_tests())
