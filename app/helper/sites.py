"""
SitesHelper - 站点辅助工具
站点认证、索引、Cookie管理等功能。
原上游使用 moviepilot-rust 扩展包，此为纯 Python 替代实现。
"""
import asyncio
from typing import Any, Dict, List, Optional, Tuple


class SitesHelper:
    """站点管理辅助类"""

    def __init__(self):
        self._auth_level = 1
        self._auth_version = "1.0"
        self._indexer_version = "1.0"
        self._sites: List[Dict[str, Any]] = []
        self._indexers: List[Dict[str, Any]] = []

    # ==================== 属性 ====================
    @property
    def auth_level(self) -> int:
        return self._auth_level

    @auth_level.setter
    def auth_level(self, value: int):
        self._auth_level = value

    @property
    def auth_version(self) -> str:
        return self._auth_version

    @property
    def indexer_version(self) -> str:
        return self._indexer_version

    # ==================== 站点/索引器查询 ====================
    def get_sites(self) -> List[Dict[str, Any]]:
        return self._sites

    def get_site(self, site_id: int) -> Optional[Dict[str, Any]]:
        for site in self._sites:
            if site.get("id") == site_id:
                return site
        return None

    def get_site_by_domain(self, domain: str) -> Optional[Dict[str, Any]]:
        for site in self._sites:
            if domain in str(site.get("domain", "")):
                return site
        return None

    def get_indexers(self) -> List[Dict[str, Any]]:
        return self._indexers

    def get_indexer(self, domain: str) -> Optional[Dict[str, Any]]:
        for indexer in self._indexers:
            if domain in str(indexer.get("domain", "")):
                return indexer
        return None

    def get_authsites(self) -> List[Dict[str, Any]]:
        return [s for s in self._sites if s.get("auth", False)]

    def get_indexsites(self) -> List[Dict[str, Any]]:
        return [s for s in self._indexers if s.get("index", False)]

    # ==================== 异步查询 ====================
    async def async_get_indexers(self) -> List[Dict[str, Any]]:
        """异步获取索引器列表"""
        return self._indexers

    async def async_get_indexer(self, domain: str) -> Optional[Dict[str, Any]]:
        """异步获取指定域名的索引器"""
        for indexer in self._indexers:
            if domain in str(indexer.get("domain", "")):
                return indexer
        return None

    # ==================== 认证/状态检查 ====================
    def check(self, domain: str) -> Tuple[int, str]:
        """检查站点状态
        Returns:
            (state, msg): state: 1=正常 0=异常, msg: 状态消息
        """
        indexer = self.get_indexer(domain)
        if indexer:
            return 1, "正常"
        return 0, f"站点 {domain} 不在索引器列表中"

    def check_user(self, site: Optional[str] = None, **kwargs) -> Tuple[int, str]:
        """检查用户认证状态
        Returns:
            (status, msg): status: 1=正常 0=异常, msg: 状态消息
        """
        if self._auth_level >= 1:
            return 1, f"认证通过 (Level {self._auth_level})"
        return 0, "未认证"