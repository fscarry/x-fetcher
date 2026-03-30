# test_supabase — Supabase 可行性验证

本目录包含用于验证 Supabase 作为 x-fetcher 底层基座的最小化测试套件。

## 文件说明

| 文件 | 用途 |
|------|------|
| `00_schema.sql` | 最小化 Schema：pgvector + test_documents 表 + 搜索函数 |
| `test_runner.py` | 一键运行 5 个验证测试 |
| `.env.test.example` | 环境变量模板 |
| `test_report.json` | 运行后自动生成的 JSON 报告 |

---

## 快速开始

### 第一步：准备 Supabase

**方案 A：本地（推荐，无需注册）**

```bash
# 安装 Supabase CLI
npm install -g supabase

# 启动本地实例（首次约需 2-3 分钟下载 Docker 镜像）
supabase start

# 记录输出中的：
#   API URL:          http://localhost:54321
#   service_role key: eyJhbGci...
```

**方案 B：云端**

1. 访问 [supabase.com](https://supabase.com) 创建项目
2. 进入 `Settings → API` 获取 URL 和 `service_role` Key

---

### 第二步：初始化数据库

将 `00_schema.sql` 内容粘贴到 **Supabase Studio → SQL Editor** 执行。

或命令行方式（本地）：
```bash
psql "postgresql://postgres:postgres@localhost:54322/postgres" \
  -f test_supabase/00_schema.sql
```

成功后看到：
```
NOTICE:  pgvector OK ✅
NOTICE:  test_documents table created ✅
NOTICE:  HNSW index created ✅
NOTICE:  test_search_documents function created ✅
```

---

### 第三步：配置环境变量

```bash
copy test_supabase\.env.test.example test_supabase\.env.test
```

编辑 `.env.test`，填入实际值：

```ini
SUPABASE_URL=http://localhost:54321
SUPABASE_SERVICE_KEY=eyJhbGci...   # 替换为真实 key
OPENAI_API_KEY=sk-...               # 必填，用于向量化测试
```

---

### 第四步：安装依赖

```bash
pip install supabase openai python-dotenv requests browser-cookie3
```

---

### 第五步：运行测试

```bash
# 在项目根目录运行
python test_supabase/test_runner.py
```

**期望输出：**

```
Test 1: Supabase 连接验证
  ✅ PASS: 连接成功，test_documents 表存在

Test 2: pgvector 扩展 + 向量写入
  ✅ PASS: pgvector 写入与读取成功

Test 3: fetch_x.py 推文抓取
  ✅ PASS: 推文抓取成功 (type=tweet)

Test 4: 文档存储 + OpenAI 向量化
  ✅ PASS: 存储 + 向量化成功 (doc_id=1, dim=1536)

Test 5: 语义搜索 RPC 验证
  ✅ PASS: 语义搜索成功，相似结果 1 条 (top similarity=0.8823)

📊 结果: 5/5 通过 — Supabase 方案完全可行 ✅
```

---

## 常见问题

| 错误 | 原因 | 解决 |
|------|------|------|
| `relation "test_documents" does not exist` | 未执行 Schema | 执行 `00_schema.sql` |
| `extension "vector" is not available` | pgvector 未启用 | 云端 Supabase 默认支持；本地确认 Docker 版本 |
| `Invalid API key` | Key 填错 | 用 `service_role` key，不是 `anon` key |
| Test 3 失败 | fxtwitter API 不稳定 | 换一个推文 URL 或稍后重试 |
| Test 4/5 跳过 | 无 OPENAI_API_KEY | 填入真实 Key 后重新运行 |
