-- ============================================================
-- X-Fetcher: 最小化验证 Schema
-- 用于快速验证 Supabase + pgvector 可行性，不包含 RLS/Realtime
-- 执行方式: 粘贴到 Supabase Studio > SQL Editor 执行
--           或 psql "postgresql://..." -f 00_schema.sql
-- ============================================================

-- Step 1: 启用 pgvector 扩展
-- 如果报错 "extension not available"，说明该 Supabase 实例不支持 pgvector
CREATE EXTENSION IF NOT EXISTS vector;

-- 验证扩展已安装
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'vector') THEN
        RAISE EXCEPTION 'pgvector extension NOT available! Check Supabase plan.';
    END IF;
    RAISE NOTICE 'pgvector OK ✅';
END $$;

-- Step 2: 清理旧表（幂等执行）
DROP TABLE IF EXISTS test_documents CASCADE;
DROP FUNCTION IF EXISTS test_search_documents CASCADE;

-- Step 3: 创建文档表（不含 auth.users 外键，避免需要 Auth 模块）
CREATE TABLE test_documents (
    id          BIGSERIAL PRIMARY KEY,
    platform    VARCHAR(20)  NOT NULL,          -- x | reddit
    post_id     VARCHAR(50)  UNIQUE NOT NULL,
    url         TEXT         NOT NULL,
    author      VARCHAR(100),
    username    VARCHAR(100),
    title       TEXT,
    content     TEXT,
    content_preview VARCHAR(500),
    raw_data    JSONB        DEFAULT '{}',

    -- 互动数据
    likes       INTEGER      DEFAULT 0,
    retweets    INTEGER      DEFAULT 0,
    views       INTEGER      DEFAULT 0,
    bookmarks   INTEGER      DEFAULT 0,
    comments    INTEGER      DEFAULT 0,

    -- 媒体
    media_count INTEGER      DEFAULT 0,
    media_urls  JSONB        DEFAULT '[]',

    -- 向量 (OpenAI text-embedding-3-small: 1536 维)
    embedding   VECTOR(1536),

    -- 时间戳
    post_created_at TIMESTAMPTZ,
    fetched_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

RAISE NOTICE 'test_documents table created ✅';

-- Step 4: HNSW 向量搜索索引（余弦距离）
CREATE INDEX idx_test_docs_embedding
ON test_documents
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

RAISE NOTICE 'HNSW index created ✅';

-- Step 5: 全文搜索辅助索引
CREATE INDEX idx_test_docs_content_fts
ON test_documents
USING gin(to_tsvector('english', COALESCE(content, '') || ' ' || COALESCE(title, '')));

-- Step 6: 向量相似度搜索函数
CREATE OR REPLACE FUNCTION test_search_documents(
    query_embedding VECTOR(1536),
    match_threshold FLOAT  DEFAULT 0.3,
    match_count     INT    DEFAULT 10,
    filter_platform VARCHAR DEFAULT NULL,
    filter_author   VARCHAR DEFAULT NULL
)
RETURNS TABLE(
    id              BIGINT,
    platform        VARCHAR,
    post_id         VARCHAR,
    author          VARCHAR,
    title           TEXT,
    content_preview VARCHAR,
    url             TEXT,
    likes           INTEGER,
    retweets        INTEGER,
    views           INTEGER,
    fetched_at      TIMESTAMPTZ,
    similarity      FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        d.id,
        d.platform,
        d.post_id,
        d.author,
        d.title,
        d.content_preview,
        d.url,
        d.likes,
        d.retweets,
        d.views,
        d.fetched_at,
        1 - (d.embedding <=> query_embedding) AS similarity
    FROM test_documents d
    WHERE (filter_platform IS NULL OR d.platform = filter_platform)
      AND (filter_author IS NULL OR d.author = filter_author)
      AND d.embedding IS NOT NULL
      AND 1 - (d.embedding <=> query_embedding) > match_threshold
    ORDER BY d.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

RAISE NOTICE 'test_search_documents function created ✅';
RAISE NOTICE '================================================';
RAISE NOTICE 'Schema 初始化完成！现在可以运行 test_runner.py';
RAISE NOTICE '================================================';
