# app/modules/shortdrama/scraper.py
# 短剧数据源刮削器
#
# 支持多平台短剧元数据获取：
# - 抖音（Douyin）
# - 快手（Kuaishou）
# - 微视（Weishi）
# 使用各平台公开 API

import logging
import re
from typing import Optional, Dict, Any, List
from app.schemas.types import MediaType
from app.core.context import MediaInfo

logger = logging.getLogger(__name__)


class ShortDramaScraper:
    """短剧刮削器
    
    提供短剧元数据获取能力：
    - 短剧标题
    - 创作者/主演信息
    - 平台信息
    - 播放量/点赞数
    - 发布时间
    - 剧情简介
    """
    
    name = "shortdrama"
    priority = 100  # 短剧类型最高优先级
    
    # 平台映射
    PLATFORM_MAP = {
        "douyin": "抖音",
        "kuaishou": "快手",
        "weishi": "微视",
        "tiktok": "TikTok",
        "youtube": "YouTube Shorts"
    }
    
    def __init__(self):
        self._api = None
    
    @property
    def api(self):
        """延迟初始化短剧平台 API"""
        if self._api is None:
            from app.modules.shortdrama.platform_api import ShortDramaApi
            self._api = ShortDramaApi()
        return self._api
    
    def scrape_short_drama(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削短剧元数据
        
        Args:
            media_info: 初始 MediaInfo（包含标题/URL/平台信息）
            
        Returns:
            更新后的 MediaInfo，失败返回 None
        """
        # 确定刮削策略
        if media_info.url:
            # 从 URL 刮削
            return self._scrape_from_url(media_info)
        elif media_info.title:
            # 从标题搜索
            return self._scrape_from_title(media_info)
        else:
            logger.warning("短剧标题和 URL 都为空，无法刮削")
            return None
    
    def _scrape_from_url(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """从 URL 刮削短剧元数据"""
        try:
            url = media_info.url
            
            # 1. 解析平台
            platform = self._detect_platform_from_url(url)
            if not platform:
                logger.warning(f"无法从 URL 识别平台: {url}")
                return None
            
            # 2. 提取视频 ID
            video_id = self._extract_video_id(url, platform)
            if not video_id:
                logger.warning(f"无法从 URL 提取视频 ID: {url}")
                return None
            
            # 3. 调用平台 API 获取元数据
            drama_info = self.api.get_video_info(platform, video_id)
            if not drama_info:
                logger.warning(f"平台 API 返回空数据: {platform}/{video_id}")
                return None
            
            # 4. 填充 MediaInfo
            media_info.apply_short_drama_data(drama_info)
            
            # 5. 设置平台信息
            media_info.platform = platform
            
            # 6. 下载封面
            cover_url = drama_info.get("cover_url")
            if cover_url:
                media_info.poster_url = cover_url
            
            logger.info(f"短剧刮削成功: {media_info.title} (平台: {platform})")
            return media_info
            
        except Exception as e:
            logger.error(f"短剧 URL 刮削失败: {e}", exc_info=True)
            return None
    
    def _scrape_from_title(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """从标题搜索短剧元数据"""
        try:
            title = media_info.title
            
            # 1. 尝试从标题推断平台
            platform = self._detect_platform_from_title(title)
            
            # 2. 搜索短剧
            search_results = self.api.search_video(title, platform=platform, limit=10)
            if not search_results:
                logger.warning(f"未找到短剧: {title}")
                return None
            
            # 3. 选择最佳匹配
            best_match = self._select_best_match(search_results, media_info)
            if not best_match:
                return None
            
            # 4. 获取详细元数据
            video_id = best_match.get("video_id")
            if not video_id:
                return None
            
            platform = best_match.get("platform") or platform or "unknown"
            drama_info = self.api.get_video_info(platform, video_id)
            if not drama_info:
                return None
            
            # 5. 填充 MediaInfo
            media_info.apply_short_drama_data(drama_info)
            media_info.platform = platform
            
            # 6. 下载封面
            cover_url = drama_info.get("cover_url")
            if cover_url:
                media_info.poster_url = cover_url
            
            logger.info(f"短剧搜索刮削成功: {media_info.title} (平台: {platform})")
            return media_info
            
        except Exception as e:
            logger.error(f"短剧标题刮削失败: {e}", exc_info=True)
            return None
    
    def _detect_platform_from_url(self, url: str) -> Optional[str]:
        """从 URL 检测平台"""
        url_lower = url.lower()
        
        if "douyin.com" in url_lower or "douyin" in url_lower:
            return "douyin"
        elif "kuaishou.com" in url_lower or "kuaishou" in url_lower:
            return "kuaishou"
        elif "weishi.qq.com" in url_lower or "weishi" in url_lower:
            return "weishi"
        elif "tiktok.com" in url_lower or "tiktok" in url_lower:
            return "tiktok"
        elif "youtube.com" in url_lower or "youtu.be" in url_lower:
            return "youtube"
        else:
            return None
    
    def _detect_platform_from_title(self, title: str) -> Optional[str]:
        """从标题检测平台"""
        title_lower = title.lower()
        
        if "抖音" in title_lower or "douyin" in title_lower:
            return "douyin"
        elif "快手" in title_lower or "kuaishou" in title_lower:
            return "kuaishou"
        elif "微视" in title_lower or "weishi" in title_lower:
            return "weishi"
        elif "tiktok" in title_lower:
            return "tiktok"
        elif "youtube" in title_lower or "youtube shorts" in title_lower:
            return "youtube"
        else:
            return None
    
    def _extract_video_id(self, url: str, platform: str) -> Optional[str]:
        """从 URL 提取视频 ID"""
        patterns = {
            "douyin": [
                r'/video/(\d+)',
                r'v\.douyin\.com/(\w+)',
                r'www\.iesdouyin\.com/share/video/(\d+)'
            ],
            "kuaishou": [
                r'/photo/(\w+)',
                r'v\.kuaishou\.com/(\w+)',
                r'www\.kuaishou\.com/short-video/(\w+)'
            ],
            "weishi": [
                r'/weishi/(\w+)',
                r'weishi\.qq\.com/weishi/feed/(\w+)'
            ],
            "tiktok": [
                r'/video/(\d+)',
                r'tiktok\.com/@[^/]+/video/(\d+)'
            ],
            "youtube": [
                r'v=([\w-]+)',
                r'youtu\.be/([\w-]+)',
                r'/shorts/([\w-]+)'
            ]
        }
        
        platform_patterns = patterns.get(platform, [])
        for pattern in platform_patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
    
    def _select_best_match(self, search_results: List[Dict[str, Any]], 
                           media_info: MediaInfo) -> Optional[Dict[str, Any]]:
        """从搜索结果中选择最佳匹配"""
        if not search_results:
            return None
        
        if len(search_results) == 1:
            return search_results[0]
        
        search_title = media_info.title.lower()
        
        candidates = []
        for result in search_results:
            score = 0
            
            # 标题匹配
            result_title = result.get("title", "").lower()
            if search_title == result_title:
                score += 50
            elif search_title in result_title:
                score += 30
            elif result_title in search_title:
                score += 20
            
            # 创作者匹配
            creator = result.get("creator", "").lower()
            if media_info.creator and media_info.creator.lower() in creator:
                score += 20
            
            # 播放量/热度
            play_count = result.get("play_count", 0)
            if play_count > 10000:
                score += min(play_count / 100000, 10)
            
            # 发布时间（如果提供）
            if media_info.release_date:
                result_date = result.get("create_time", "")
                if result_date and result_date.startswith(media_info.release_date[:4]):
                    score += 15
            
            candidates.append((score, result))
        
        if not candidates:
            return None
        
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]