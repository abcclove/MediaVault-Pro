# app/modules/anime/scraper.py
# Bangumi 数据源刮削器（动漫）
#
# 支持动画（TV/剧场版/OVA/SP）元数据获取
# 使用 Bangumi API v0

import logging
from typing import Optional, Dict, Any, List
from app.schemas.types import MediaType, AnimeSubType
from app.core.context import MediaInfo

logger = logging.getLogger(__name__)


class BangumiScraper:
    """Bangumi 刮削器
    
    提供动漫元数据获取能力：
    - TV 动画：标题、简介、声优、评分、播出日期等
    - 剧场版：票房、上映日期、制作公司等
    - OVA/SP：发布信息、制作人员等
    """
    
    name = "bangumi"
    priority = 100  # 动漫类型最高优先级
    
    # 动漫子类型 -> Bangumi 类型映射
    SUBTYPE_MAP = {
        AnimeSubType.TV: 2,       # TV 动画
        AnimeSubType.MOVIE: 1,    # 剧场版
        AnimeSubType.OVA: 3,      # OVA
        AnimeSubType.SP: 5,  # 特别篇
        AnimeSubType.TV: 2,      # Web 动画（暂时映射到 TV）
    }
    
    def __init__(self):
        self._api = None
    
    @property
    def api(self):
        """延迟初始化 Bangumi API"""
        if self._api is None:
            from app.modules.bangumi.bangumi import BangumiApi
            self._api = BangumiApi()
        return self._api
    
    def scrape_anime(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削动漫元数据
        
        Args:
            media_info: 初始 MediaInfo（包含标题）
            
        Returns:
            更新后的 MediaInfo，失败返回 None
        """
        if not media_info.title:
            logger.warning("动漫标题为空，无法刮削")
            return None
        
        try:
            # 1. 搜索动漫
            search_result = self.api.search_anime(
                query=media_info.title,
                anime_type=media_info.anime_subtype
            )
            
            if not search_result:
                logger.warning(f"未找到动漫: {media_info.title}")
                return None
            
            # 2. 获取最佳匹配
            best_match = self._select_best_match(search_result, media_info)
            if not best_match:
                return None
            
            bangumi_id = best_match.get("id")
            
            # 3. 获取详细元数据
            anime_detail = self.api.get_anime_detail(bangumi_id)
            if not anime_detail:
                return None
            
            # 4. 填充 MediaInfo
            media_info.apply_bangumi_data(anime_detail)
            
            # 5. 获取角色/声优信息
            characters = self.api.get_anime_characters(bangumi_id)
            if characters:
                media_info.apply_bangumi_characters(characters)
            
            # 6. 获取评分信息
            ratings = self.api.get_anime_ratings(bangumi_id)
            if ratings:
                media_info.apply_bangumi_ratings(ratings)
            
            # 7. 下载海报（优先大图）
            images = anime_detail.get("images", {})
            poster_url = images.get("large") or images.get("common") or images.get("medium")
            if poster_url:
                media_info.poster_url = poster_url
            
            logger.info(f"动漫刮削成功: {media_info.title} (类型: {media_info.anime_subtype})")
            return media_info
            
        except Exception as e:
            logger.error(f"动漫刮削失败: {e}", exc_info=True)
            return None
    
    def scrape_anime_batch(self, media_info_list: List[MediaInfo]) -> List[MediaInfo]:
        """批量刮削动漫元数据
        
        Args:
            media_info_list: MediaInfo 列表
            
        Returns:
            更新后的 MediaInfo 列表
        """
        results = []
        for media_info in media_info_list:
            result = self.scrape_anime(media_info)
            if result:
                results.append(result)
            else:
                # 刮削失败，保留原始信息
                results.append(media_info)
        return results
    
    def _select_best_match(self, search_results: List[Dict[str, Any]], 
                           media_info: MediaInfo) -> Optional[Dict[str, Any]]:
        """从搜索结果中选择最佳匹配
        
        匹配策略：
        1. 标题精确匹配（含中文/日文/英文）
        2. 动漫类型匹配
        3. 评分/热度
        """
        if not search_results:
            return None
        
        if len(search_results) == 1:
            return search_results[0]
        
        search_title = media_info.title.lower()
        search_subtype = media_info.anime_subtype
        
        candidates = []
        for result in search_results:
            # 提取所有标题
            names = []
            name = result.get("name", "")
            name_cn = result.get("name_cn", "")
            if name:
                names.append(name.lower())
            if name_cn:
                names.append(name_cn.lower())
            
            result_type = result.get("type")
            
            # 计算匹配分数
            score = 0
            
            # 标题匹配
            if search_title in names:
                score += 50
            else:
                for n in names:
                    if search_title in n or n in search_title:
                        score += 30
                        break
            
            # 类型匹配
            if search_subtype:
                expected_type = self.SUBTYPE_MAP.get(search_subtype)
                if expected_type and result_type == expected_type:
                    score += 40
            
            # Bangumi 评分
            rating = result.get("rating", {})
            bangumi_score = rating.get("score", 0)
            if bangumi_score:
                score += min(bangumi_score, 10)
            
            # 标记数（热度）
            collects = result.get("collect", 0)
            score += min(collects / 100, 10)
            
            candidates.append((score, result))
        
        if not candidates:
            return None
        
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]