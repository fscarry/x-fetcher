#!/usr/bin/env python3
"""
启动 Celery Worker

用法:
    python start_worker.py
    python start_worker.py --loglevel debug
    python start_worker.py --concurrency 4

参数:
    -Q: 指定队列 (默认: fetch,process,index)
    -c: 并发数 (默认: 2)
    -l: 日志级别 (默认: info)
"""

import sys
import os

# 添加项目到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from celery import Celery
from x_fetcher.core.tasks import app

if __name__ == "__main__":
    # 默认参数
    argv = [
        "worker",
        "--queues=fetch,process,index",
        "--loglevel=info",
        "--concurrency=2",
        "-n", "worker1@%h",  # worker 名称
    ]

    # 合并用户参数
    if len(sys.argv) > 1:
        argv.extend(sys.argv[1:])

    app.worker_main(argv)
