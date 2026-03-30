-- X-Fetcher Database Schema
-- Supabase PostgreSQL + pgvector

-- 启用 pgvector 扩展
CREATE EXTENSION IF NOT EXISTS vector;

-- ============================================
-- 文档主表
-- ============================================
CREATE TABLE documents (
    id BIGSERIAL PRIMARY KEY,
    platform VARCHAR(20) NOT NULL,           -- x | reddit
    post_id VARCHAR(50) UNIQUE NOT NULL,
    url TEXT NOT NULL,

    -- 作者信息
    author VARCHAR(100),
    username VARCHAR(100),

    -- 内容
    title TEXT,
    content TEXT,
    content_preview VARCHAR(500),

    -- 元数据
    raw_data JSONB DEFAULT '{}',

    -- 互动数据
    likes INTEGER DEFAULT 0,
    retweets INTEGER DEFAULT 0,
    views INTEGER DEFAULT 0,
    bookmarks INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,

    -- 媒体
    media_count INTEGER DEFAULT 0,
    media_urls JSONB DEFAULT '[]',
    storage_paths JSONB DEFAULT '[]',        -- Supabase Storage 路径

    -- 向量 (OpenAI text-embedding-3-small: 1536维)
    embedding VECTOR(1536),

    -- 时间戳
    post_created_at TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),

    -- 用户关联 (Supabase Auth)
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE
);

-- 向量搜索索引 (HNSW)
CREATE INDEX idx_documents_embedding
ON documents
USING hnsw (embedding vector_cosine_ops)
WITH (m = 16, ef_construction = 64);

-- 常用查询索引
CREATE INDEX idx_documents_platform ON documents(platform);
CREATE INDEX idx_documents_author ON documents(author);
CREATE INDEX idx_documents_fetched_at ON documents(fetched_at DESC);
CREATE INDEX idx_documents_user_id ON documents(user_id);
CREATE INDEX idx_documents_post_id ON documents(post_id);

-- 全文搜索索引
CREATE INDEX idx_documents_content_search ON documents
USING gin(to_tsvector('english', COALESCE(content, '') || ' ' || COALESCE(title, '')));

-- ============================================
-- 触发器: 自动更新 updated_at
-- ============================================
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER documents_updated_at
    BEFORE UPDATE ON documents
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at();

-- ============================================
-- 向量相似度搜索函数
-- ============================================
CREATE OR REPLACE FUNCTION search_documents(
    query_embedding VECTOR(1536),
    match_threshold FLOAT,
    match_count INT,
    filter_platform VARCHAR DEFAULT NULL,
    filter_author VARCHAR DEFAULT NULL
)
RETURNS TABLE(
    id BIGINT,
    platform VARCHAR,
    post_id VARCHAR,
    author VARCHAR,
    title TEXT,
    content_preview VARCHAR,
    url TEXT,
    likes INTEGER,
    retweets INTEGER,
    views INTEGER,
    fetched_at TIMESTAMPTZ,
    similarity FLOAT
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
    FROM documents d
    WHERE (filter_platform IS NULL OR d.platform = filter_platform)
      AND (filter_author IS NULL OR d.author = filter_author)
      AND 1 - (d.embedding <=> query_embedding) > match_threshold
    ORDER BY d.embedding <=> query_embedding
    LIMIT match_count;
END;
$$ LANGUAGE plpgsql SECURITY DEFINER;

-- ============================================
-- 书签缓存表 (从 Twitter 获取)
-- ============================================
CREATE TABLE bookmarks (
    id BIGSERIAL PRIMARY KEY,
    tweet_id VARCHAR(50) UNIQUE NOT NULL,
    url TEXT NOT NULL,
    author VARCHAR(100),
    username VARCHAR(100),
    text_preview VARCHAR(500),
    bookmark_time TIMESTAMPTZ,
    fetched_at TIMESTAMPTZ DEFAULT NOW(),
    is_processed BOOLEAN DEFAULT FALSE,
    document_id BIGINT REFERENCES documents(id) ON DELETE SET NULL,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE
);

CREATE INDEX idx_bookmarks_user_id ON bookmarks(user_id);
CREATE INDEX idx_bookmarks_is_processed ON bookmarks(is_processed);
CREATE INDEX idx_bookmarks_tweet_id ON bookmarks(tweet_id);

-- ============================================
-- 抓取任务表
-- ============================================
CREATE TABLE fetch_jobs (
    id BIGSERIAL PRIMARY KEY,
    job_id VARCHAR(50) UNIQUE NOT NULL,
    status VARCHAR(20) DEFAULT 'pending',  -- pending/processing/completed/failed
    total INTEGER,
    processed INTEGER DEFAULT 0,
    success INTEGER DEFAULT 0,
    failed INTEGER DEFAULT 0,
    urls JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    error_log TEXT,
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE
);

CREATE INDEX idx_fetch_jobs_user_id ON fetch_jobs(user_id);
CREATE INDEX idx_fetch_jobs_status ON fetch_jobs(status);
CREATE INDEX idx_fetch_jobs_job_id ON fetch_jobs(job_id);

-- ============================================
-- Row Level Security (RLS) 策略
-- ============================================
-- 启用 RLS
ALTER TABLE documents ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookmarks ENABLE ROW LEVEL SECURITY;
ALTER TABLE fetch_jobs ENABLE ROW LEVEL SECURITY;

-- 策略: 用户只能看到自己的数据
CREATE POLICY "Users can only access their own documents" ON documents
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can only access their own bookmarks" ON bookmarks
    FOR ALL USING (auth.uid() = user_id);

CREATE POLICY "Users can only access their own jobs" ON fetch_jobs
    FOR ALL USING (auth.uid() = user_id);

-- 允许匿名用户插入 (用于测试，生产环境可删除)
-- CREATE POLICY "Allow anonymous insert" ON documents
--     FOR INSERT WITH CHECK (true);

-- ============================================
-- Storage Buckets 配置 (通过 SQL 插入)
-- ============================================
-- 注意: 这些需要在 Supabase Studio 或通过 supabase-js 创建
-- 以下是参考 SQL，实际使用时可能需要调整

-- Markdown 文件存储
INSERT INTO storage.buckets (id, name, public, avif_autodetection, file_size_limit, allowed_mime_types)
VALUES ('markdowns', 'markdowns', false, false, 10485760, ARRAY['text/markdown', 'text/plain'])
ON CONFLICT (id) DO NOTHING;

-- 图片文件存储
INSERT INTO storage.buckets (id, name, public, avif_autodetection, file_size_limit, allowed_mime_types)
VALUES ('images', 'images', false, false, 52428800, ARRAY['image/jpeg', 'image/png', 'image/gif', 'image/webp'])
ON CONFLICT (id) DO NOTHING;

-- 原始数据存储
INSERT INTO storage.buckets (id, name, public, avif_autodetection, file_size_limit, allowed_mime_types)
VALUES ('raw-data', 'raw-data', false, false, 104857600, ARRAY['application/json'])
ON CONFLICT (id) DO NOTHING;

-- ============================================
-- Storage RLS 策略
-- ============================================
-- 允许认证用户访问自己的文件
CREATE POLICY "Authenticated users can access their own files" ON storage.objects
    FOR ALL USING (
        auth.role() = 'authenticated'
        AND bucket_id IN ('markdowns', 'images', 'raw-data')
    );

-- ============================================
-- Realtime 配置
-- ============================================
-- 启用 documents 和 fetch_jobs 表的实时订阅
BEGIN;
    -- 检查是否已经存在这些表
    UPDATE supabase_realtime.publication
    SET tables = ARRAY[
        'public.documents',
        'public.fetch_jobs'
    ];
COMMIT;

-- 添加注释
COMMENT ON TABLE documents IS '存储抓取的 X/Twitter 和 Reddit 帖子';
COMMENT ON TABLE bookmarks IS '从 Twitter 获取的书签缓存';
COMMENT ON TABLE fetch_jobs IS '批量抓取任务队列';
COMMENT ON FUNCTION search_documents IS '向量相似度搜索函数';