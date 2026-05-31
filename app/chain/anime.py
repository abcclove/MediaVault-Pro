# app/chain/anime.py
# 动漫链 - 协调刮削器，提供Bangumi/B站/MAL多源刮削

from typing import List, Optional, Dict, Any
from app.core.context import MediaInfo
from app.modules.anime.scraper import BangumiScraper
from app.log import logger


class AnimeChain:
    """动漫处理链"""
    
    def __init__(self):
        self.scraper = BangumiScraper()
    
    async def scrape(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削动漫元数据（委托给 BangumiScraper.scrape_anime）"""
        try:
            logger.info(f"开始刮削动漫: {media_info.title}")
            result = self.scraper.scrape_anime(media_info)
            if result:
                logger.info(f"动漫刮削成功: {result.title}")
            else:
                logger.warning(f"未找到匹配的动漫元数据: {media_info.title}")
            return result
        except Exception as e:
            logger.error(f"动漫刮削异常: {e}")
            return None
    
    async def scrape_by_id(self, source: str, source_id: str) -> Optional[MediaInfo]:
        """通过数据源ID刮削动漫"""
        try:
            logger.info(f"通过ID刮削动漫: source={source}, id={source_id}")
            # 构造一个最小 MediaInfo，通过 Bangumi ID 直接获取
            media_info = MediaInfo(
                media_type=self._get_media_type(),
                title="",
                external_id=source_id,
                external_source=source
            )
            result = self.scraper.scrape_anime(media_info)
            return result
        except Exception as e:
            logger.error(f"动漫ID刮削异常: {e}")
            return None
    
    async def search(self, query: str, source: Optional[str] = None,
                     page: int = 1, size: int = 20) -> List[Dict[str, Any]]:
        """搜索动漫"""
        try:
            logger.info(f"搜索动漫: {query}")
            results = self.scraper.api.search_subjects(query, type=2, limit=size, offset=(page - 1) * size)
            return results or []
        except Exception as e:
            logger.error(f"动漫搜索异常: {e}")
            return []
    
    async def get_calendar(self, year: Optional[int] = None, season: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取动漫开播日历"""
        try:
            logger.info(f"获取动漫日历: year={year}, season={season}")
            return self.scraper.api.get_calendar()
        except Exception as e:
            logger.error(f"获取动漫日历异常: {e}")
            return []
    
    async def get_seasonal(self, year: int, season: str, limit: int = 50) -> List[Dict[str, Any]]:
        """获取季番列表"""
        try:
            logger.info(f"获取季番列表: {year} {season}")
            return self.scraper.api.get_seasonal_anime(year, season)
        except Exception as e:
            logger.error(f"获取季番列表异常: {e}")
            return []
    
    async def get_episodes(self, anime_id: int) -> List[Dict[str, Any]]:
        """获取剧集列表"""
        try:
            logger.info(f"获取剧集列表: anime_id={anime_id}")
            return self.scraper.api.get_episodes(anime_id)
        except Exception as e:
            logger.error(f"获取剧集列表异常: {e}")
            return []
    
    async def get_episode_detail(self, episode_id: int) -> Optional[Dict[str, Any]]:
        """获取单集详情"""
        try:
            logger.info(f"获取剧集详情: episode_id={episode_id}")
            return self.scraper.api.get_episode_detail(episode_id)
        except Exception as e:
            logger.error(f"获取剧集详情异常: {e}")
            return None
    
    async def get_genres(self) -> List[Dict[str, Any]]:
        """获取动漫分类列表"""
        try:
            return self.scraper.api.get_genres()
        except Exception as e:
            logger.error(f"获取分类列表异常: {e}")
            return []
    
    async def get_ranking(self, rank_type: str = "all", limit: int = 20) -> List[Dict[str, Any]]:
        """获取动漫排行榜"""
        try:
            logger.info(f"获取动漫排行榜: type={rank_type}, limit={limit}")
            return self.scraper.api.get_ranking(rank_type=rank_type, limit=limit)
        except Exception as e:
            logger.error(f"获取排行榜异常: {e}")
            return []
    
    def _get_media_type(self):
        from app.schemas.types import MediaType
        return MediaType.ANIME