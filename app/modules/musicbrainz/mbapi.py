# app/modules/musicbrainz/mbapi.py
# MusicBrainz API 客户端
#
# 提供 MusicBrainz + Cover Art Archive 的 HTTP 接口封装：
# - 搜索艺术家、Release Group
# - 获取 Release Group 详情（含曲目列表）
# - 获取艺术家详情
# - 获取封面图片 URL
#
# API 文档: https://musicbrainz.org/doc/MusicBrainz_API

import logging
import time
from typing import Optional, Dict, Any, List

import requests

logger = logging.getLogger(__name__)


class MusicBrainzApi:
    """MusicBrainz API 客户端
    
    封装 MusicBrainz REST API v2 的调用逻辑，包含重试、速率限制和错误处理。
    
    使用示例:
        api = MusicBrainzApi(user_agent="MediaVault_Pro/1.0")
        results = api.search_release_group(release="Abbey Road", artist="Beatles", limit=5)
    """
    
    BASE_URL = "https://musicbrainz.org/ws/2"
    COVER_ART_BASE = "https://coverartarchive.org"
    
    # 每秒最多 1 次请求（MusicBrainz 速率限制）
    _RATE_LIMIT_INTERVAL = 1.2
    
    def __init__(self, user_agent: Optional[str] = None):
        """初始化 MusicBrainz API 客户端
        
        Args:
            user_agent: HTTP User-Agent 头，MusicBrainz 要求必须设置否则返回 403
        """
        self._user_agent = user_agent or "MediaVault_Pro/1.0 ( mediavault@example.com )"
        self._session = requests.Session()
        self._session.headers.update({
            "User-Agent": self._user_agent,
            "Accept": "application/json",
        })
        self._last_request_time: float = 0.0
        self._max_retries: int = 3
    
    def close(self):
        """关闭 HTTP 会话"""
        if self._session:
            self._session.close()
            self._session = None
    
    # ─── 速率限制与重试 ───────────────────────────────────────────
    
    def _rate_limit(self):
        """保证请求间隔不小于 1.2 秒"""
        elapsed = time.monotonic() - self._last_request_time
        if elapsed < self._RATE_LIMIT_INTERVAL:
            time.sleep(self._RATE_LIMIT_INTERVAL - elapsed)
        self._last_request_time = time.monotonic()
    
    def _request(self, url: str, params: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """执行 GET 请求，带重试
        
        Args:
            url: 请求 URL
            params: 查询参数
            
        Returns:
            JSON 响应字典，失败返回 None
        """
        for attempt in range(self._max_retries):
            try:
                self._rate_limit()
                resp = self._session.get(url, params=params, timeout=30)
                
                if resp.status_code == 200:
                    return resp.json()
                elif resp.status_code == 404:
                    logger.debug(f"MusicBrainz 资源未找到: {url}")
                    return None
                elif resp.status_code == 503:
                    # 服务不可用，等待后重试
                    wait = (attempt + 1) * 2
                    logger.warning(f"MusicBrainz 503，{wait}s 后重试 ({attempt + 1}/{self._max_retries})")
                    time.sleep(wait)
                    continue
                else:
                    logger.warning(f"MusicBrainz 请求失败 [{resp.status_code}]: {url}")
                    if attempt < self._max_retries - 1:
                        time.sleep((attempt + 1) * 1.5)
                        continue
                    return None
                    
            except requests.RequestException as e:
                logger.error(f"MusicBrainz 请求异常: {e}")
                if attempt < self._max_retries - 1:
                    time.sleep((attempt + 1) * 1.5)
                    continue
                return None
        
        return None
    
    # ─── 搜索 ─────────────────────────────────────────────────────
    
    def search_release_group(
        self,
        release: Optional[str] = None,
        artist: Optional[str] = None,
        limit: int = 10
    ) -> Optional[List[Dict[str, Any]]]:
        """搜索 Release Group（专辑）
        
        Args:
            release: 专辑名
            artist: 艺术家名
            limit: 返回数量上限
            
        Returns:
            Release Group 列表
        """
        # 构造 Lucene 查询
        query_parts = []
        if release:
            query_parts.append(f'releasegroup:"{release}"')
        if artist:
            query_parts.append(f'artist:"{artist}"')
        
        if not query_parts:
            return None
        
        query = " AND ".join(query_parts)
        params = {"query": query, "limit": limit, "fmt": "json"}
        
        result = self._request(f"{self.BASE_URL}/release-group/", params=params)
        if result:
            return result.get("release-groups", [])
        return None
    
    def search_artist(
        self,
        artist: str,
        limit: int = 10
    ) -> Optional[List[Dict[str, Any]]]:
        """搜索艺术家
        
        Args:
            artist: 艺术家名称
            limit: 返回数量上限
            
        Returns:
            艺术家列表
        """
        params = {"query": f'artist:"{artist}"', "limit": limit, "fmt": "json"}
        result = self._request(f"{self.BASE_URL}/artist/", params=params)
        if result:
            return result.get("artists", [])
        return None
    
    # ─── 详情 ─────────────────────────────────────────────────────
    
    def get_release_group_detail(self, release_group_id: str) -> Optional[Dict[str, Any]]:
        """获取 Release Group 详情（含曲目列表、艺术家信息）
        
        Args:
            release_group_id: MusicBrainz Release Group ID (MBID)
            
        Returns:
            Release Group 详情字典
        """
        params = {"inc": "artists+releases", "fmt": "json"}
        result = self._request(
            f"{self.BASE_URL}/release-group/{release_group_id}",
            params=params
        )
        
        if not result:
            return None
        
        # 从 releases 中取最早的官方发行获取曲目
        releases = result.get("releases", [])
        track_list = self._extract_tracklist(releases)
        result["tracklist"] = track_list
        
        # 补全 artist-credit（从 releases 中提取）
        if not result.get("artist-credit") and releases:
            for release in releases:
                if release.get("artist-credit"):
                    result["artist-credit"] = release["artist-credit"]
                    break
        
        return result
    
    def get_artist_detail(self, artist_id: str) -> Optional[Dict[str, Any]]:
        """获取艺术家详情
        
        Args:
            artist_id: MusicBrainz Artist ID (MBID)
            
        Returns:
            艺术家详情字典
        """
        params = {"inc": "aliases+tags+genres", "fmt": "json"}
        return self._request(f"{self.BASE_URL}/artist/{artist_id}", params=params)
    
    # ─── 封面 ─────────────────────────────────────────────────────
    
    def get_cover_art(self, release_group_id: str) -> Optional[Dict[str, Any]]:
        """获取 Release Group 的封面艺术
        
        通过 Cover Art Archive API 获取。
        
        Args:
            release_group_id: MusicBrainz Release Group ID (MBID)
            
        Returns:
            封面信息字典，包含 front / back 等图片 URL
        """
        url = f"{self.COVER_ART_BASE}/release-group/{release_group_id}"
        
        try:
            self._rate_limit()
            resp = self._session.get(url, timeout=30)
            if resp.status_code == 200:
                data = resp.json()
                images = data.get("images", [])
                
                cover_info = {}
                for img in images:
                    if img.get("front"):
                        cover_info["front"] = img.get("image", "")
                    if img.get("back"):
                        cover_info["back"] = img.get("image", "")
                    # 收集缩略图
                    thumbnails = img.get("thumbnails", {})
                    if thumbnails and img.get("front") and "250" in thumbnails:
                        cover_info["front_small"] = thumbnails["250"]
                    if thumbnails and img.get("front") and "500" in thumbnails:
                        cover_info["front_medium"] = thumbnails["500"]
                    if thumbnails and img.get("front") and "1200" in thumbnails:
                        cover_info["front_large"] = thumbnails["1200"]
                
                return cover_info if cover_info else None
            elif resp.status_code == 404:
                logger.debug(f"Cover Art Archive 未找到: {release_group_id}")
                return None
            else:
                logger.debug(f"Cover Art Archive 请求失败 [{resp.status_code}]: {release_group_id}")
                return None
        except requests.RequestException as e:
            logger.debug(f"Cover Art Archive 请求异常: {e}")
            return None
    
    # ─── 辅助方法 ─────────────────────────────────────────────────
    
    def _extract_tracklist(self, releases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """从 releases 列表中提取曲目列表
        
        优先取官方发行（Status=Official），没有则取第一个有 media 的发行。
        
        Args:
            releases: Release 列表
            
        Returns:
            曲目列表
        """
        if not releases:
            return []
        
        # 优先选官方发行
        target = None
        for rel in releases:
            if rel.get("status", "").lower() == "official" and rel.get("media"):
                target = rel
                break
        
        # 降级：选第一个包含 media 的
        if not target:
            for rel in releases:
                if rel.get("media"):
                    target = rel
                    break
        
        if not target:
            return []
        
        tracks = []
        for medium in target.get("media", []):
            disc_number = medium.get("position", 1)
            for track in medium.get("tracks", []):
                track_info = {
                    "number": track.get("number", ""),
                    "title": track.get("title", ""),
                    "length": track.get("length", 0),  # 毫秒
                    "position": track.get("position"),
                    "disc_number": disc_number,
                }
                
                # 提取 ISRC
                recording = track.get("recording", {})
                if recording:
                    track_info["id"] = recording.get("id", "")
                
                tracks.append(track_info)
        
        return tracks
