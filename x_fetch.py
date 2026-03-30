#!/usr/bin/env python3
"""
X Fetcher - 向后兼容的入口点
保持与旧版 fetch_x.py 相同的调用方式

用法:
    python x_fetch.py <url> [--md] [--output dir]
    python x_fetch.py bookmarks [--md] [--incremental]

新版 CLI 用法:
    python -m x_fetcher.cli fetch <url>
    python -m x_fetcher.cli bookmarks
    python -m x_fetcher.cli search <query>
"""

import sys
from x_fetcher.cli.main import legacy_main

if __name__ == "__main__":
    legacy_main()
