# app/chain/shortdrama.py
# 短剧链 - 协调刮削器，支持多平台（抖音/快手/微视/小红书等）

from typing import List, Optional, Dict, Any
from app.core.context import MediaInfo
from app.modules.shortdrama.scraper import ShortDramaScraper
from app.log import logger


class ShortDramaChain:
    """短剧处理链"""
    
    def __init__(self):
        self.scraper = ShortDramaScraper()
    
    async def scrape(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削短剧元数据（委托给 ShortDramaScraper.scrape_short_drama）"""
        try:
            logger.info(f"开始刮削短剧: {media_info.title}")
            result = self.scraper.scrape_short_drama(media_info)
            if result:
                logger.info(f"短剧刮削成功: {result.title}")
            else:
                logger.warning(f"未找到匹配的短剧元数据: {media_info.title}")
            return result
        except Exception as e:
            logger.error(f"短剧刮削异常: {e}")
            return None
    
    async def search(self, query: str, platform: Optional[str] = None,
                     page: int = 1, size: int = 20) -> List[Dict[str, Any]]:
        """搜索短剧"""
        try:
            logger.info(f"搜索短剧: {query} (platform={platform})")
            return self.scraper.api.search_dramas(query, platform=platform, page=page, size=size)
        except Exception as e:
            logger.error(f"短剧搜索异常: {e}")
            return []
    
    async def get_supported_platforms(self) -> List[Dict[str, Any]]:
        """获取支持的平台列表"""
        try:
            return [
                {"id": k, "name": v}
                for k, v in self.scraper.PLATFORM_MAP.items()
            ]
        except Exception as e:
            logger.error(f"获取平台列表异常: {e}")
            return []
    
    async def get_trending(self, platform: str, limit: int = 20) -> List[Dict[str, Any]]:
        """获取平台热门短剧"""
        try:
            logger.info(f"获取热门短剧: platform={platform}, limit={limit}")
            return self.scraper.api.get_trending(platform, limit=limit)
        except Exception as e:
            logger.error(f"获取热门短剧异常: {e}")
            return []
    
    async def get_creator(self, creator_id: str, platform: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """获取创作者详情"""
        try:
            logger.info(f"获取创作者详情: creator_id={creator_id}, platform={platform}")
            return self.scraper.api.get_creator_detail(creator_id, platform=platform)
        except Exception as e:
            logger.error(f"获取创作者详情异常: {e}")
            return None
    
    async def get_creator_works(self, creator_id: str, platform: Optional[str] = None,
                                page: int = 1, size: int = 20) -> List[Dict[str, Any]]:
        """获取创作者作品列表"""
        try:
            logger.info(f"获取创作者作品: creator_id={creator_id}, platform={platform}")
            return self.scraper.api.get_creator_works(creator_id, platform=platform, page=page, size=size)
        except Exception as e:
            logger.error(f"获取创作者作品异常: {e}")
            return []
    
    async def scrape_batch(self, media_infos: List[MediaInfo]) -> List[Optional[MediaInfo]]:
        """批量刮削短剧"""
        results = []
        for info in media_infos:
            results.append(await self.scrape(info))
        return results
    
    async def download(self, url: str, output_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """下载短剧视频"""
        try:
            logger.info(f"下载短剧: {url}")
            return self.scraper.api.download_drama(url, output_path=output_path)
        except Exception as e:
            logger.error(f"短剧下载异常: {e}")
            return None