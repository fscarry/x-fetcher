#!/usr/bin/env python3
"""
X Fetcher - 现代化命令行界面
基于 Typer 的 CLI，支持插件系统
"""

import os
import sys
from pathlib import Path
from typing import Optional, List

import typer
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich import print as rprint

# 添加父目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from x_fetcher.core import registry, auto_discover_plugins, get_db, ContentItem
from x_fetcher.core.base_plugin import FetchError, AuthError, RateLimitError

# 创建 Typer App
app = typer.Typer(
    name="x-fetcher",
    help="X Fetcher - 多平台内容抓取工具",
    no_args_is_help=True,
)

console = Console()

# 自动发现插件
auto_discover_plugins()


@app.callback()
def main(
    verbose: bool = typer.Option(False, "--verbose", "-v", help="显示详细输出"),
    db_path: str = typer.Option("knowledge.db", "--db", help="数据库路径"),
):
    """X Fetcher - 抓取 X、Reddit 等平台内容"""
    if verbose:
        console.print("[dim]Verbose mode enabled[/dim]")


@app.command()
def fetch(
    url: str = typer.Argument(..., help="要抓取的 URL"),
    output: str = typer.Option("output", "--output", "-o", help="输出目录"),
    db: bool = typer.Option(True, "--db/--no-db", help="保存到数据库"),
):
    """抓取单个 URL 内容"""
    # 查找适合的插件
    plugin = registry.get_plugin_for_url(url)

    if not plugin:
        console.print(f"[red]错误: 没有插件能处理该 URL: {url}[/red]")
        console.print("支持的 URL 格式:")
        for p in registry.list_plugins():
            console.print(f"  - {p['display_name']}: {', '.join(p.get('supported_patterns', []))}")
        raise typer.Exit(code=1)

    console.print(f"[blue]使用插件: {plugin.display_name}[/blue]")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(description="抓取中...", total=None)

        try:
            content = plugin.fetch(url)
            progress.update(task, description="抓取完成!")
        except AuthError as e:
            console.print(f"[red]认证失败: {e}[/red]")
            raise typer.Exit(code=1)
        except RateLimitError as e:
            console.print(f"[yellow]速率限制: {e}[/yellow]")
            raise typer.Exit(code=1)
        except FetchError as e:
            console.print(f"[red]抓取失败: {e}[/red]")
            raise typer.Exit(code=1)

    # 显示结果
    console.print("\n[bold green]✓ 抓取成功[/bold green]")
    console.print(f"[dim]ID:[/dim] {content.id}")
    console.print(f"[dim]平台:[/dim] {content.platform}")
    console.print(f"[dim]作者:[/dim] {content.author}")
    if content.title:
        console.print(f"[dim]标题:[/dim] {content.title}")
    console.print(f"[dim]内容:[/dim] {content.content[:200]}{'...' if len(content.content) > 200 else ''}")
    if content.media_urls:
        console.print(f"[dim]媒体:[/dim] {len(content.media_urls)} 张图片")

    # 保存到数据库
    if db:
        database = get_db()
        database.init_schema()
        database.save_content(content)
        console.print(f"\n[green]已保存到数据库[/green]")


@app.command()
def bookmarks(
    output: str = typer.Option("bookmarks.json", "--output", "-o", help="输出文件"),
    max_pages: Optional[int] = typer.Option(None, "--max-pages", "-p", help="最大页数"),
    db: bool = typer.Option(True, "--db/--no-db", help="保存到数据库"),
):
    """同步 X 书签"""
    # 获取支持书签的插件
    bookmark_plugins = registry.get_bookmark_plugins()

    if not bookmark_plugins:
        console.print("[red]错误: 没有插件支持书签同步[/red]")
        raise typer.Exit(code=1)

    plugin = bookmark_plugins[0]  # 使用第一个支持的插件
    console.print(f"[blue]使用插件: {plugin.display_name}[/blue]")

    # 检查健康状态
    if not plugin.health_check():
        console.print("[red]错误: 插件健康检查失败。请确保您已登录 X。[/red]")
        raise typer.Exit(code=1)

    console.print("[dim]正在同步书签...[/dim]")

    all_items = []
    cursor = None
    page = 0

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task(description="获取书签...", total=None)

        while True:
            page += 1
            if max_pages and page > max_pages:
                break

            try:
                items, cursor = plugin.fetch_batch(cursor=cursor)
            except AuthError as e:
                console.print(f"\n[red]认证失败: {e}[/red]")
                raise typer.Exit(code=1)
            except RateLimitError as e:
                console.print(f"\n[yellow]速率限制，等待 {e.retry_after} 秒...[/yellow]")
                import time
                time.sleep(e.retry_after or 60)
                continue

            if not items:
                break

            all_items.extend(items)
            progress.update(task, description=f"已获取 {len(all_items)} 条书签...")

            if not cursor:
                break

    console.print(f"\n[bold green]✓ 共获取 {len(all_items)} 条书签[/bold green]")

    # 保存到数据库
    if db and all_items:
        database = get_db()
        database.init_schema()

        saved = 0
        for item in all_items:
            if database.save_content(item):
                saved += 1

        console.print(f"[green]已保存 {saved}/{len(all_items)} 条到数据库[/green]")


@app.command()
def plugins(
    list_all: bool = typer.Option(False, "--list", "-l", help="列出所有插件"),
    check: Optional[str] = typer.Option(None, "--check", help="检查指定插件状态"),
):
    """管理插件"""
    if list_all:
        table = Table(title="已安装插件")
        table.add_column("名称", style="cyan")
        table.add_column("版本", style="magenta")
        table.add_column("功能", style="green")
        table.add_column("状态", style="yellow")

        for plugin_info in registry.list_plugins():
            name = plugin_info['display_name'] or plugin_info['name']
            version = plugin_info['version']

            features = []
            if plugin_info.get('supports_single_fetch'):
                features.append("单条抓取")
            if plugin_info.get('supports_batch_fetch'):
                features.append("批量抓取")
            if plugin_info.get('supports_bookmarks'):
                features.append("书签同步")

            # 健康检查
            plugin = registry.get_plugin(plugin_info['name'])
            health = "✓ 正常" if plugin and plugin.health_check() else "✗ 不可用"

            table.add_row(
                name,
                version,
                ", ".join(features),
                health
            )

        console.print(table)

    if check:
        plugin = registry.get_plugin(check)
        if not plugin:
            console.print(f"[red]插件 '{check}' 未找到[/red]")
            raise typer.Exit(code=1)

        console.print(f"[bold]插件: {plugin.display_name}[/bold]")
        console.print(f"  名称: {plugin.name}")
        console.print(f"  版本: {plugin.version}")
        console.print(f"  描述: {plugin.description}")
        console.print(f"  健康状态: {'✓ 正常' if plugin.health_check() else '✗ 异常'}")


@app.command()
def search(
    query: str = typer.Argument(..., help="搜索关键词"),
    limit: int = typer.Option(20, "--limit", "-n", help="结果数量"),
    db_path: str = typer.Option("knowledge.db", "--db", help="数据库路径"),
):
    """搜索已抓取内容（需要 SQLite FTS5）"""
    database = get_db(db_path)

    try:
        results = database.search_contents(query, limit=limit, highlight=True)
    except Exception as e:
        console.print(f"[red]搜索失败: {e}[/red]")
        console.print("[dim]提示: 确保数据库已初始化 FTS5 索引[/dim]")
        raise typer.Exit(code=1)

    if not results:
        console.print(f"[yellow]未找到匹配 '{query}' 的内容[/yellow]")
        return

    console.print(f"\n[bold]找到 {len(results)} 条结果:[/bold]\n")

    for i, result in enumerate(results, 1):
        item = result['item']

        # 显示标题（或高亮标题）
        title = result.get('highlighted_title') or item.title or item.content[:50]
        console.print(f"[bold cyan]{i}.[/bold cyan] {title}")

        # 显示元信息
        console.print(f"   [dim]作者:[/dim] {item.author}  [dim]平台:[/dim] {item.platform}")

        # 显示摘要（或高亮内容）
        if result.get('highlighted_content'):
            console.print(f"   {result['highlighted_content'][:200]}...")
        elif item.ai_summary:
            console.print(f"   [AI摘要] {item.ai_summary[:100]}...")

        console.print()


@app.command()
def stats(
    db_path: str = typer.Option("knowledge.db", "--db", help="数据库路径"),
):
    """显示统计信息"""
    database = get_db(db_path)
    database.init_schema()

    stats_data = database.get_stats()

    console.print("\n[bold]📊 数据库统计[/bold]\n")

    # 总数量
    console.print(f"总内容数: [bold]{stats_data['total']}[/bold]")

    # 按平台
    if stats_data.get('by_platform'):
        console.print("\n[dim]按平台:[/dim]")
        for platform, count in stats_data['by_platform'].items():
            console.print(f"  {platform}: {count}")

    # 按状态
    if stats_data.get('by_status'):
        console.print("\n[dim]按状态:[/dim]")
        for status, count in stats_data['by_status'].items():
            console.print(f"  {status}: {count}")

    # 最近7天
    if stats_data.get('recent'):
        console.print("\n[dim]最近7天新增:[/dim]")
        for date, count in sorted(stats_data['recent'].items()):
            console.print(f"  {date}: {count}")

    console.print()


# 向后兼容的命令
def legacy_main():
    """向后兼容的入口点，保持与旧版 CLI 相同的调用方式"""
    # 检查是否是旧版调用方式
    if len(sys.argv) > 1 and sys.argv[1] not in ["fetch", "bookmarks", "plugins", "search", "stats"]:
        # 旧版调用: python fetch_x.py <url>
        url = sys.argv[1]
        sys.argv[1] = "fetch"
        sys.argv.insert(2, url)

    app()


if __name__ == "__main__":
    legacy_main()
