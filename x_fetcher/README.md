# X Fetcher v2.0 - 架构升级

## 新版特性

### 1. 插件化架构 (Plugin System)
- **标准化接口**: 所有数据源通过统一 `BasePlugin` 接口接入
- **自动发现**: 运行时自动发现和加载插件
- **易于扩展**: 新增数据源只需实现插件基类

### 2. 现代化 CLI
- **Typer**: 类型安全的命令行参数
- **Rich**: 美观的终端输出和进度显示
- **向后兼容**: 保持旧版命令行用法

### 3. 数据库升级
- **新表结构**: 支持多平台和扩展字段
- **全文搜索**: 内置 SQLite FTS5 支持
- **数据迁移**: 自动从旧版数据库迁移

## 快速开始

### 安装依赖
```bash
pip install -r requirements.txt
```

### 新版 CLI 用法

```bash
# 抓取单个 URL
python -m x_fetcher.cli fetch "https://x.com/user/status/123"

# 同步书签
python -m x_fetcher.cli bookmarks

# 搜索内容
python -m x_fetcher.cli.search "AI 提示词"

# 查看统计
python -m x_fetcher.cli stats

# 管理插件
python -m x_fetcher.cli plugins --list
```

### 向后兼容用法
```bash
# 旧版命令仍然有效
python x_fetch.py "https://x.com/user/status/123"
python x_fetch.py bookmarks --md
```

## 架构设计

```
x_fetcher/
├── core/                   # 核心框架
│   ├── base_plugin.py     # 插件基类
│   ├── registry.py        # 插件注册器
│   └── database.py        # 数据库管理
├── plugins/               # 内置插件
│   ├── x_twitter/        # X/Twitter 插件
│   └── reddit/           # Reddit 插件
└── cli/                  # 命令行界面
    └── main.py           # Typer CLI
```

## 插件开发

### 创建新插件

```python
from x_fetcher.core import BasePlugin, ContentItem

class MyPlugin(BasePlugin):
    name = "my_platform"
    display_name = "My Platform"
    supported_patterns = [r"https?://example.com/.*"]

    def can_handle(self, url: str) -> bool:
        return any(re.match(pattern, url) for pattern in self.supported_patterns)

    def fetch(self, url: str) -> ContentItem:
        # 实现抓取逻辑
        return ContentItem(
            id="...",
            url=url,
            content="...",
            platform=self.name,
        )
```

### 注册插件

```python
from x_fetcher.core import registry
from my_plugin import MyPlugin

registry.register(MyPlugin())
```

## 数据迁移

从 v1 自动迁移:
```python
from x_fetcher.core import get_db

db = get_db()
db.init_schema()
db.migrate_from_v1()
```

## 环境变量

```bash
# 代理设置
export http_proxy=http://127.0.0.1:10808
export https_proxy=http://127.0.0.1:10808

# 数据库路径
export XFETCHER_DB_PATH=knowledge.db
```
