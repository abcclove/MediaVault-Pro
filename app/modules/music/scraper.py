# app/modules/music/scraper.py
# MusicBrainz 数据源刮削器（音乐）
#
# 支持音乐元数据获取：
# - 专辑：标题、艺术家、发行日期、流派、曲目列表
# - 艺术家：简介、别名、作品列表
# - 曲目：时长、编号、ISRC
# 使用 MusicBrainz API

import logging
from typing import Optional, Dict, Any, List
from app.schemas.types import MediaType
from app.core.context import MediaInfo

logger = logging.getLogger(__name__)


class MusicBrainzScraper:
    """MusicBrainz 刮削器
    
    提供音乐元数据获取能力：
    - 专辑元数据（标题、艺术家、发行日期、流派、曲目列表）
    - 艺术家信息
    - 封面艺术（通过 Cover Art Archive）
    """
    
    name = "musicbrainz"
    priority = 100  # 音乐类型最高优先级
    
    def __init__(self):
        self._api = None
    
    @property
    def api(self):
        """延迟初始化 MusicBrainz API"""
        if self._api is None:
            from app.modules.musicbrainz.mbapi import MusicBrainzApi
            from app.core.config import settings
            self._api = MusicBrainzApi(user_agent=settings.musicbrainz_user_agent)
        return self._api
    
    def scrape_music(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削音乐元数据
        
        Args:
            media_info: 初始 MediaInfo（包含专辑/艺术家/曲目信息）
            
        Returns:
            更新后的 MediaInfo，失败返回 None
        """
        # 根据已有信息选择刮削策略
        if media_info.album_name and media_info.artist:
            return self._scrape_by_album_and_artist(media_info)
        elif media_info.album_name:
            return self._scrape_by_album(media_info)
        elif media_info.artist:
            return self._scrape_by_artist(media_info)
        else:
            # 尝试从文件名提取
            return self._scrape_from_filename(media_info)
    
    def _scrape_by_album_and_artist(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """通过专辑名和艺术家名刮削"""
        try:
            # 1. 搜索专辑
            search_result = self.api.search_release_group(
                release=media_info.album_name,
                artist=media_info.artist,
                limit=10
            )
            
            if not search_result:
                logger.warning(f"未找到专辑: {media_info.artist} - {media_info.album_name}")
                return None
            
            # 2. 获取最佳匹配
            best_match = self._select_best_album_match(search_result, media_info)
            if not best_match:
                return None
            
            release_group_id = best_match.get("id")
            
            # 3. 获取专辑详细信息
            release_details = self.api.get_release_group_detail(release_group_id)
            if not release_details:
                return None
            
            # 4. 填充 MediaInfo
            media_info.apply_musicbrainz_data(release_details)
            
            # 5. 获取曲目列表
            tracklist = release_details.get("tracklist", [])
            if tracklist:
                media_info.apply_musicbrainz_tracklist(tracklist)
            
            # 6. 获取艺术家信息
            artist_ids = release_details.get("artist-credit", [])
            for artist_info in artist_ids[:3]:  # 最多获取前3位艺术家
                artist_id = artist_info.get("artist", {}).get("id")
                if artist_id:
                    artist_detail = self.api.get_artist_detail(artist_id)
                    if artist_detail:
                        media_info.apply_musicbrainz_artist(artist_detail)
            
            # 7. 获取封面（通过 Cover Art Archive）
            coverart = self.api.get_cover_art(release_group_id)
            if coverart:
                media_info.poster_url = coverart.get("front")
            
            logger.info(f"音乐刮削成功: {media_info.artist} - {media_info.album_name}")
            return media_info
            
        except Exception as e:
            logger.error(f"音乐刮削失败: {e}", exc_info=True)
            return None
    
    def _scrape_by_album(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """仅通过专辑名刮削"""
        try:
            search_result = self.api.search_release_group(
                release=media_info.album_name,
                limit=10
            )
            
            if not search_result:
                return None
            
            # 选择第一个结果
            best_match = search_result[0]
            release_group_id = best_match.get("id")
            
            # 获取详细信息
            release_details = self.api.get_release_group_detail(release_group_id)
            if not release_details:
                return None
            
            media_info.apply_musicbrainz_data(release_details)
            return media_info
            
        except Exception as e:
            logger.error(f"专辑刮削失败: {e}", exc_info=True)
            return None
    
    def _scrape_by_artist(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """仅通过艺术家名刮削"""
        try:
            search_result = self.api.search_artist(
                artist=media_info.artist,
                limit=5
            )
            
            if not search_result:
                return None
            
            # 选择第一个艺术家
            best_match = search_result[0]
            artist_id = best_match.get("id")
            
            # 获取艺术家信息
            artist_detail = self.api.get_artist_detail(artist_id)
            if not artist_detail:
                return None
            
            media_info.apply_musicbrainz_artist(artist_detail)
            return media_info
            
        except Exception as e:
            logger.error(f"艺术家刮削失败: {e}", exc_info=True)
            return None
    
    def _scrape_from_filename(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """从文件名推断并刮削
        
        从文件名中智能提取艺术家名和专辑名，支持多种常见格式：
        - Artist - Album Title
        - Artist - Album (Year)
        - Artist - Song Title
        - [Year] Artist - Album
        - Artist - Album [FLAC]
        - (Label) Artist - Album
        - Artist_Album.flac / Artist_-_Album.mp3
        """
        import re
        from pathlib import Path
        
        # 获取文件名（不含扩展名）
        file_source = media_info.file_source or ""
        if not file_source:
            logger.warning("无法从文件名刮削：缺少文件路径")
            return None
        
        filename = Path(file_source).stem
        if not filename:
            return None
        
        logger.info(f"尝试从文件名解析: {filename}")
        
        artist = None
        album = None
        year = None
        
        # 清理文件名：替换下划线为空格，移除多余空白
        clean_name = re.sub(r'[_]+', ' ', filename).strip()
        
        # 模式列表：按优先级排列，每个模式返回 (artist, album, year)
        patterns = [
            # (Label) Artist - Album
            (r'^\([^)]+\)\s*(.+?)\s*[-–—]\s*(.+)$', 1, 2),
            # (Label) Artist - Album [FLAC/MP3/320/etc]
            (r'^\([^)]+\)\s*(.+?)\s*[-–—]\s*(.+?)\s*\[[^\]]*\]\s*$', 1, 2),
            # [Year] Artist - Album
            (r'^\[(\d{4})\]\s*(.+?)\s*[-–—]\s*(.+)$', 2, 3, 1),
            # Artist - Album (Year)
            (r'^(.+?)\s*[-–—]\s*(.+?)\s*\((\d{4})\)\s*$', 1, 2, 3),
            # Artist - Album [FLAC/MP3/etc]
            (r'^(.+?)\s*[-–—]\s*(.+?)\s*\[[^\]]*\]\s*$', 1, 2),
            # Artist - Album (Label/Disc/etc)
            (r'^(.+?)\s*[-–—]\s*(.+?)\s*\([^)]*(?:CD|Disc|Label|Remaster|Deluxe|Edition|Special|Version|Bonus)[^)]*\)\s*$', 1, 2),
            # Artist - Album (catch-all with parens, possibly year)
            (r'^(.+?)\s*[-–—]\s*(.+?)\s*\((\d{4})\)', 1, 2, 3),
            # Artist - Album (catch-all with parens)
            (r'^(.+?)\s*[-–—]\s*(.+?)\s*\([^)]*\)\s*$', 1, 2),
            # Artist - Album (simple)
            (r'^(.+?)\s*[-–—]\s*(.+)$', 1, 2),
        ]
        
        for pattern in patterns:
            match = re.match(pattern[0], clean_name)
            if match:
                groups = match.groups()
                if len(pattern) == 3:
                    # Two capture groups: artist, album
                    artist = groups[pattern[1] - 1].strip()
                    album = groups[pattern[2] - 1].strip()
                elif len(pattern) == 4:
                    # Three capture groups: artist, album, year
                    artist = groups[pattern[1] - 1].strip()
                    album = groups[pattern[2] - 1].strip()
                    year_str = groups[pattern[3] - 1].strip()
                    try:
                        year = int(year_str)
                    except (ValueError, TypeError):
                        pass
                break
        
        # 如果带括号的模式没匹配到，再尝试去掉括号元数据后的简单匹配
        if not artist or not album:
            # 移除方括号和圆括号中的元数据后重试
            stripped = re.sub(r'\s*\[[^\]]*\]', '', clean_name)
            stripped = re.sub(r'\s*\([^)]*(?:FLAC|MP3|320|APE|WAV|Lossless|WEB|CD|Vinyl|Remaster|Deluxe|Edition|Special|Version|Bonus|Japan|EU|US|UK)[^)]*\)', '', stripped, flags=re.IGNORECASE)
            stripped = stripped.strip()
            match = re.match(r'^(.+?)\s*[-–—]\s*(.+)$', stripped)
            if match:
                artist = match.group(1).strip()
                album = match.group(2).strip()
        
        if not artist or not album:
            logger.warning(f"无法从文件名解析出艺术家和专辑: {filename}")
            return None
        
        # 清理多余空格和特殊字符
        artist = re.sub(r'\s+', ' ', artist).strip()
        album = re.sub(r'\s+', ' ', album).strip()
        
        # 移除曲目编号信息（如果album名称中包含 track 编号模式）
        album = re.sub(r'\s*[-–—]\s*\d{1,2}\s*$', '', album).strip()
        album = re.sub(r'\s*\(Track\s*\d+\)\s*$', '', album, flags=re.IGNORECASE).strip()
        
        logger.info(f"文件名解析结果: artist={artist}, album={album}, year={year}")
        
        # 设置 MediaInfo 属性
        media_info.artist = artist
        media_info.album_name = album
        if year:
            media_info.release_year = year
        
        # 使用解析出的信息尝试刮削
        return self._scrape_by_album_and_artist(media_info)
    
    def _select_best_album_match(self, search_results: List[Dict[str, Any]], 
                                 media_info: MediaInfo) -> Optional[Dict[str, Any]]:
        """从搜索结果中选择最佳专辑匹配"""
        if not search_results:
            return None
        
        if len(search_results) == 1:
            return search_results[0]
        
        search_album = media_info.album_name.lower() if media_info.album_name else ""
        search_artist = media_info.artist.lower() if media_info.artist else ""
        search_year = media_info.release_year
        
        candidates = []
        for result in search_results:
            score = 0
            
            # 专辑名匹配
            result_title = result.get("title", "").lower()
            if search_album and search_album in result_title:
                score += 40
            
            # 艺术家匹配
            artist_credit = result.get("artist-credit", [])
            for artist_info in artist_credit:
                artist_name = artist_info.get("artist", {}).get("name", "").lower()
                if search_artist and search_artist in artist_name:
                    score += 40
                    break
            
            # 年份匹配
            first_release_date = result.get("first-release-date", "")
            if first_release_date and search_year:
                try:
                    result_year = int(first_release_date[:4])
                    if result_year == search_year:
                        score += 30
                    elif abs(result_year - search_year) <= 1:
                        score += 15
                except (ValueError, TypeError):
                    pass
            
            # 评分/质量
            # MusicBrainz 没有评分，使用其他指标
            # 例如：发行数量、标签数量等
            
            candidates.append((score, result))
        
        if not candidates:
            return None
        
        candidates.sort(key=lambda x: x[0], reverse=True)
        return candidates[0][1]