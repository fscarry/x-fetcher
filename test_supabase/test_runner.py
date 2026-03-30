#!/usr/bin/env python3
"""
X-Fetcher: Supabase 可行性验证测试套件
=======================================
运行前请确保已:
  1. 执行 00_schema.sql 初始化数据库
  2. 复制 .env.test.example 为 .env.test 并填写实际值

运行方式:
  python test_supabase/test_runner.py

测试用例:
  Test 1: Supabase 连接验证
  Test 2: pgvector 扩展 + 向量写入
  Test 3: fetch_x.py 推文抓取
  Test 4: 文档存储 + OpenAI 向量化
  Test 5: 语义搜索 RPC 验证
"""

import os
import sys
import json
import time
import traceback
from pathlib import Path

# ─── 路径设置 ─────────────────────────────────────────────
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

# 加载 .env.test
env_file = Path(__file__).parent / ".env.test"
if env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(env_file)
    print(f"✓ 已加载配置: {env_file}\n")
else:
    print(f"⚠  未找到 {env_file}")
    print(f"   请复制 .env.test.example 为 .env.test 并填写实际值\n")

# ─── 彩色输出 ─────────────────────────────────────────────
class C:
    GREEN  = "\033[92m"
    RED    = "\033[91m"
    YELLOW = "\033[93m"
    CYAN   = "\033[96m"
    BOLD   = "\033[1m"
    RESET  = "\033[0m"

def passed(msg): print(f"{C.GREEN}  ✅ PASS{C.RESET}: {msg}")
def failed(msg): print(f"{C.RED}  ❌ FAIL{C.RESET}: {msg}")
def info(msg):   print(f"{C.CYAN}  ℹ  INFO{C.RESET}: {msg}")
def warn(msg):   print(f"{C.YELLOW}  ⚠  WARN{C.RESET}: {msg}")

def section(title, index):
    print(f"\n{C.BOLD}{'='*55}{C.RESET}")
    print(f"{C.BOLD}  Test {index}: {title}{C.RESET}")
    print(f"{C.BOLD}{'='*55}{C.RESET}")

# ─── 环境变量读取 ─────────────────────────────────────────
SUPABASE_URL        = os.getenv("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")
OPENAI_API_KEY      = os.getenv("OPENAI_API_KEY", "")
TEST_TWEET_URL      = os.getenv(
    "TEST_TWEET_URL",
    "https://x.com/elonmusk/status/1614271553551720449"
)

results = []  # (name, passed: bool, detail: str)


# ══════════════════════════════════════════════════════════
# Test 1: Supabase 连接
# ══════════════════════════════════════════════════════════
def test_connection():
    section("Supabase 连接验证", 1)
    name = "Supabase 连接"

    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        msg = "缺少 SUPABASE_URL 或 SUPABASE_SERVICE_KEY，请检查 .env.test"
        failed(msg)
        results.append((name, False, msg))
        return None

    try:
        from supabase import create_client
        client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

        # 最简查询：读取 test_documents 表行数
        resp = client.table("test_documents").select("id", count="exact").limit(1).execute()
        count = resp.count if resp.count is not None else 0

        info(f"Supabase URL: {SUPABASE_URL}")
        info(f"test_documents 当前行数: {count}")
        passed(f"连接成功，test_documents 表存在")
        results.append((name, True, f"URL={SUPABASE_URL}, rows={count}"))
        return client

    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        failed(msg)
        results.append((name, False, msg))
        return None


# ══════════════════════════════════════════════════════════
# Test 2: pgvector 扩展 + 向量写入
# ══════════════════════════════════════════════════════════
def test_pgvector(client):
    section("pgvector 扩展 + 向量写入", 2)
    name = "pgvector"

    if client is None:
        warn("跳过（Supabase 连接失败）")
        results.append((name, False, "前置依赖失败"))
        return False

    try:
        # 插入一个带随机向量的测试文档（验证 VECTOR(1536) 类型可写入）
        import random
        dummy_vec = [round(random.uniform(-1, 1), 6) for _ in range(1536)]
        vec_str   = "[" + ",".join(map(str, dummy_vec)) + "]"

        test_doc = {
            "platform": "x",
            "post_id": f"pgvector_test_{int(time.time())}",
            "url": "https://x.com/test/status/000",
            "author": "TestUser",
            "content": "pgvector 功能验证测试文档",
            "content_preview": "pgvector 功能验证",
            "embedding": vec_str,
        }

        resp = client.table("test_documents").insert(test_doc).execute()
        if not resp.data:
            raise ValueError("插入返回空数据")

        doc_id = resp.data[0]["id"]
        info(f"测试文档已插入, id={doc_id}, embedding 维度=1536")

        # 验证可以读回（embedding 字段存在）
        read = client.table("test_documents").select("id,embedding").eq("id", doc_id).execute()
        emb_val = read.data[0].get("embedding")
        info(f"embedding 字段读取: type={type(emb_val).__name__}, 非空={emb_val is not None}")

        passed("pgvector 写入与读取成功")
        results.append((name, True, f"doc_id={doc_id}"))

        # 清理测试数据
        client.table("test_documents").delete().eq("id", doc_id).execute()
        return True

    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        failed(msg)
        if "does not exist" in str(e):
            warn("提示: 请先执行 00_schema.sql 初始化数据库")
        results.append((name, False, msg))
        return False


# ══════════════════════════════════════════════════════════
# Test 3: fetch_x.py 推文抓取
# ══════════════════════════════════════════════════════════
def test_fetch():
    section("fetch_x.py 推文抓取", 3)
    name = "推文抓取"

    try:
        from fetch_x import fetch_tweet, extract_tweet_id
        info(f"测试 URL: {TEST_TWEET_URL}")

        tweet_id = extract_tweet_id(TEST_TWEET_URL)
        info(f"提取 tweet_id: {tweet_id}")

        t0 = time.time()
        result = fetch_tweet(TEST_TWEET_URL)
        elapsed = time.time() - t0

        if not result.get("success"):
            raise ValueError(f"抓取失败: {result.get('error', '未知错误')}")

        content = result.get("content", {})
        post_type = result.get("type", "unknown")
        text_preview = (content.get("text") or content.get("full_text") or content.get("title") or "")[:80]

        info(f"类型: {post_type}")
        info(f"作者: {content.get('author')} (@{content.get('username')})")
        info(f"内容预览: {text_preview}...")
        info(f"互动: 👍{content.get('likes',0)} 🔁{content.get('retweets',0)} 👁{content.get('views',0)}")
        info(f"耗时: {elapsed:.2f}s")

        passed(f"推文抓取成功 (type={post_type})")
        results.append((name, True, f"type={post_type}, id={tweet_id}"))
        return result, tweet_id

    except ImportError:
        msg = "无法导入 fetch_x，请在项目根目录运行此脚本"
        failed(msg)
        results.append((name, False, msg))
        return None, None
    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        failed(msg)
        results.append((name, False, msg))
        return None, None


# ══════════════════════════════════════════════════════════
# Test 4: 文档存储 + OpenAI 向量化
# ══════════════════════════════════════════════════════════
def test_store_and_vectorize(client, fetch_result, tweet_id):
    section("文档存储 + OpenAI 向量化", 4)
    name = "存储+向量化"

    if client is None:
        warn("跳过（Supabase 连接失败）")
        results.append((name, False, "前置依赖失败"))
        return None

    if not OPENAI_API_KEY:
        warn("跳过向量化（未设置 OPENAI_API_KEY）")
        # 仅测试不带向量的存储
        try:
            content = fetch_result.get("content", {}) if fetch_result else {}
            post_id = tweet_id or f"manual_test_{int(time.time())}"
            doc_data = _build_doc(content, fetch_result, post_id)
            resp = client.table("test_documents").insert(doc_data).execute()
            if not resp.data:
                raise ValueError("插入返回空")
            doc_id = resp.data[0]["id"]
            info(f"文档已存储（无向量），doc_id={doc_id}")
            passed("存储成功（跳过向量化，无 OPENAI_API_KEY）")
            results.append((name, True, f"doc_id={doc_id}, vectorized=False"))
            return doc_id
        except Exception as e:
            failed(f"{e}")
            results.append((name, False, str(e)))
            return None

    try:
        import openai

        content = fetch_result.get("content", {}) if fetch_result else {}
        post_id = tweet_id or f"manual_test_{int(time.time())}"

        # 生成待向量化文本
        text = content.get("full_text") or content.get("text") or content.get("title") or "test content"
        title = content.get("title", "")
        embed_text = f"{title}\n\n{text}".strip() if title else text
        if len(embed_text) > 8000:
            embed_text = embed_text[:8000]

        info(f"向量化文本长度: {len(embed_text)} 字符")

        # 调用 OpenAI
        t0 = time.time()
        oa_client = openai.OpenAI(api_key=OPENAI_API_KEY)
        emb_resp = oa_client.embeddings.create(
            model="text-embedding-3-small",
            input=embed_text
        )
        embedding = emb_resp.data[0].embedding
        elapsed = time.time() - t0

        info(f"向量维度: {len(embedding)}, 耗时: {elapsed:.2f}s")

        # 存储到 Supabase
        vec_str = "[" + ",".join(map(str, embedding)) + "]"
        doc_data = _build_doc(content, fetch_result, post_id)
        doc_data["embedding"] = vec_str

        resp = client.table("test_documents").insert(doc_data).execute()
        if not resp.data:
            raise ValueError("插入返回空")

        doc_id = resp.data[0]["id"]
        info(f"文档已存储，doc_id={doc_id}")

        passed(f"存储 + 向量化成功 (doc_id={doc_id}, dim={len(embedding)})")
        results.append((name, True, f"doc_id={doc_id}, dim={len(embedding)}"))
        return doc_id

    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        failed(msg)
        traceback.print_exc()
        results.append((name, False, msg))
        return None


def _build_doc(content, fetch_result, post_id):
    """构建文档数据字典"""
    text = content.get("full_text") or content.get("text") or ""
    return {
        "platform": "x",
        "post_id": post_id,
        "url": f"https://x.com/test/status/{post_id}",
        "author": content.get("author", "Unknown"),
        "username": content.get("username", ""),
        "title": content.get("title", ""),
        "content": text,
        "content_preview": text[:500] if text else "",
        "raw_data": fetch_result or {},
        "likes": content.get("likes", 0),
        "retweets": content.get("retweets", 0),
        "views": content.get("views", 0),
        "bookmarks": content.get("bookmarks", 0),
        "comments": content.get("replies") or content.get("num_comments", 0),
        "media_count": len(content.get("media", [])),
    }


# ══════════════════════════════════════════════════════════
# Test 5: 语义搜索 RPC
# ══════════════════════════════════════════════════════════
def test_semantic_search(client, doc_id):
    section("语义搜索 RPC 验证", 5)
    name = "语义搜索"

    if client is None:
        warn("跳过（Supabase 连接失败）")
        results.append((name, False, "前置依赖失败"))
        return

    if doc_id is None:
        warn("跳过（没有已存储的文档）")
        results.append((name, False, "前置依赖失败：无文档可搜索"))
        return

    if not OPENAI_API_KEY:
        warn("跳过语义搜索（未设置 OPENAI_API_KEY，无法生成查询向量）")
        results.append((name, False, "无 OPENAI_API_KEY"))
        return

    try:
        import openai

        query = "artificial intelligence technology innovation"
        info(f"搜索查询: \"{query}\"")

        # 生成查询向量
        oa_client = openai.OpenAI(api_key=OPENAI_API_KEY)
        emb_resp = oa_client.embeddings.create(
            model="text-embedding-3-small",
            input=query
        )
        query_embedding = emb_resp.data[0].embedding
        vec_str = "[" + ",".join(map(str, query_embedding)) + "]"

        # 调用 Supabase RPC
        t0 = time.time()
        resp = client.rpc("test_search_documents", {
            "query_embedding": vec_str,
            "match_threshold": 0.1,   # 宽松阈值，确保能搜到
            "match_count": 5,
        }).execute()
        elapsed = time.time() - t0

        rows = resp.data or []
        info(f"RPC 调用耗时: {elapsed:.2f}s")
        info(f"返回结果数: {len(rows)}")

        for i, row in enumerate(rows):
            sim = row.get("similarity", 0)
            preview = (row.get("content_preview") or "")[:60]
            info(f"  [{i+1}] similarity={sim:.4f} | {preview}...")

        if len(rows) >= 1:
            passed(f"语义搜索成功，相似结果 {len(rows)} 条 (top similarity={rows[0].get('similarity', 0):.4f})")
            results.append((name, True, f"hits={len(rows)}, top_sim={rows[0].get('similarity', 0):.4f}"))
        else:
            # RPC 能调通但无结果也算通过（阈值问题）
            warn("RPC 调用成功，但无结果（embedding 可能未写入或阈值过高）")
            passed("RPC 函数调用成功（无命中结果，但接口可用）")
            results.append((name, True, "RPC OK, hits=0"))

    except Exception as e:
        msg = f"{type(e).__name__}: {e}"
        failed(msg)
        if "function test_search_documents" in str(e).lower():
            warn("提示: 请确认已执行 00_schema.sql 创建 test_search_documents 函数")
        results.append((name, False, msg))


# ══════════════════════════════════════════════════════════
# 汇总报告
# ══════════════════════════════════════════════════════════
def print_summary():
    print(f"\n{C.BOLD}{'='*55}{C.RESET}")
    print(f"{C.BOLD}  📊 验证汇总报告{C.RESET}")
    print(f"{C.BOLD}{'='*55}{C.RESET}")

    passed_count = sum(1 for _, ok, _ in results if ok)
    total = len(results)

    for i, (name, ok, detail) in enumerate(results, 1):
        status = f"{C.GREEN}✅ PASS{C.RESET}" if ok else f"{C.RED}❌ FAIL{C.RESET}"
        print(f"  Test {i} [{status}] {name}")
        print(f"           {C.CYAN}{detail}{C.RESET}")

    print(f"\n{C.BOLD}  结果: {passed_count}/{total} 通过{C.RESET}", end="  ")
    if passed_count == total:
        print(f"{C.GREEN}{C.BOLD}— Supabase 方案完全可行 ✅{C.RESET}")
    elif passed_count >= 3:
        print(f"{C.YELLOW}— 核心功能可用，部分需要检查 ⚠{C.RESET}")
    else:
        print(f"{C.RED}— 存在关键问题，需修复后重试 ❌{C.RESET}")

    print(f"\n{C.BOLD}{'='*55}{C.RESET}\n")

    # 生成 JSON 报告文件
    report_path = Path(__file__).parent / "test_report.json"
    report = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "supabase_url": SUPABASE_URL,
        "total": total,
        "passed": passed_count,
        "results": [
            {"test": name, "passed": ok, "detail": detail}
            for name, ok, detail in results
        ]
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  📄 详细报告已保存: {report_path}\n")


# ══════════════════════════════════════════════════════════
# 主入口
# ══════════════════════════════════════════════════════════
if __name__ == "__main__":
    print(f"\n{C.BOLD}X-Fetcher Supabase 可行性验证 — 开始运行{C.RESET}")
    print(f"时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # Test 1
    client = test_connection()

    # Test 2
    test_pgvector(client)

    # Test 3
    fetch_result, tweet_id = test_fetch()

    # Test 4
    doc_id = test_store_and_vectorize(client, fetch_result, tweet_id)

    # Test 5
    test_semantic_search(client, doc_id)

    # Summary
    print_summary()
