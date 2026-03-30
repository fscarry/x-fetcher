"""
X Fetcher - 插件注册器
管理所有已安装的插件
"""

from typing import Dict, Optional, List, Type
import logging

from .base_plugin import BasePlugin

logger = logging.getLogger(__name__)


class PluginRegistry:
    """
    插件注册器 - 单例模式管理所有插件

    使用示例:
        # 注册插件
        from x_fetcher.core.registry import registry
        from x_fetcher.plugins.x_twitter import XTwitterPlugin

        registry.register(XTwitterPlugin())

        # 获取插件
        plugin = registry.get_plugin_for_url("https://x.com/user/status/123")
        if plugin:
            content = plugin.fetch(url)
    """

    _instance = None
    _plugins: Dict[str, BasePlugin] = {}

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def register(self, plugin: BasePlugin, overwrite: bool = False) -> None:
        """
        注册插件

        Args:
            plugin: 插件实例
            overwrite: 是否覆盖同名插件

        Raises:
            ValueError: 如果插件名称已存在且 overwrite=False
        """
        if not plugin.name:
            raise ValueError("Plugin name cannot be empty")

        if plugin.name in self._plugins and not overwrite:
            raise ValueError(f"Plugin '{plugin.name}' is already registered")

        self._plugins[plugin.name] = plugin
        logger.info(f"Registered plugin: {plugin.name} v{plugin.version}")

    def unregister(self, name: str) -> Optional[BasePlugin]:
        """
        注销插件

        Args:
            name: 插件名称

        Returns:
            被移除的插件实例，如果不存在返回 None
        """
        plugin = self._plugins.pop(name, None)
        if plugin:
            logger.info(f"Unregistered plugin: {name}")
        return plugin

    def get_plugin(self, name: str) -> Optional[BasePlugin]:
        """
        通过名称获取插件

        Args:
            name: 插件名称

        Returns:
            插件实例，如果不存在返回 None
        """
        return self._plugins.get(name)

    def get_plugin_for_url(self, url: str) -> Optional[BasePlugin]:
        """
        通过 URL 查找能处理的插件

        Args:
            url: 内容 URL

        Returns:
            第一个能处理该 URL 的插件，如果没有返回 None
        """
        for plugin in self._plugins.values():
            try:
                if plugin.can_handle(url):
                    return plugin
            except Exception as e:
                logger.warning(f"Plugin {plugin.name} can_handle error: {e}")
                continue
        return None

    def list_plugins(self) -> List[dict]:
        """
        列出所有已注册插件

        Returns:
            插件信息列表
        """
        return [
            {
                "name": p.name,
                "version": p.version,
                "display_name": p.display_name,
                "description": p.description,
                "supports_single_fetch": p.supports_single_fetch,
                "supports_batch_fetch": p.supports_batch_fetch,
                "supports_bookmarks": p.supports_bookmarks,
            }
            for p in self._plugins.values()
        ]

    def get_batch_plugins(self) -> List[BasePlugin]:
        """
        获取支持批量抓取的插件

        Returns:
            支持批量抓取的插件列表
        """
        return [p for p in self._plugins.values() if p.supports_batch_fetch]

    def get_bookmark_plugins(self) -> List[BasePlugin]:
        """
        获取支持书签同步的插件

        Returns:
            支持书签同步的插件列表
        """
        return [p for p in self._plugins.values() if p.supports_bookmarks]

    def clear(self) -> None:
        """清空所有插件"""
        self._plugins.clear()
        logger.info("Cleared all plugins")

    def reload_plugin(self, name: str, plugin_class: Type[BasePlugin], config: Optional[dict] = None) -> BasePlugin:
        """
        重新加载插件

        Args:
            name: 插件名称
            plugin_class: 插件类
            config: 新配置

        Returns:
            新的插件实例
        """
        self.unregister(name)
        plugin = plugin_class(config)
        self.register(plugin, overwrite=True)
        return plugin

    def __len__(self) -> int:
        """返回注册插件数量"""
        return len(self._plugins)

    def __contains__(self, name: str) -> bool:
        """检查插件是否已注册"""
        return name in self._plugins


# 全局注册器实例
registry = PluginRegistry()


def auto_discover_plugins() -> int:
    """
    自动发现和注册所有内置插件

    Returns:
        注册的插件数量
    """
    count = 0

    # 内置插件列表
    builtin_plugins = [
        ("x_fetcher.plugins.x_twitter", "XTwitterPlugin"),
        ("x_fetcher.plugins.reddit", "RedditPlugin"),
    ]

    for module_path, class_name in builtin_plugins:
        try:
            module = __import__(module_path, fromlist=[class_name])
            plugin_class = getattr(module, class_name)
            plugin = plugin_class()
            registry.register(plugin)
            count += 1
        except ImportError as e:
            logger.debug(f"Plugin {module_path} not available: {e}")
        except Exception as e:
            logger.error(f"Failed to load plugin {module_path}: {e}")

    logger.info(f"Auto-discovered {count} plugins")
    return count


def get_registry() -> PluginRegistry:
    """获取全局注册器实例"""
    return registry
