# app/chain/music.py
# 音乐链 - 协调刮削器、识别器、标签写入器

from typing import List, Optional, Dict, Any
from pathlib import Path
from app.core.context import MediaInfo
from app.modules.music.scraper import MusicBrainzScraper
from app.modules.audd.recognizer import AudDRecognizer
from app.modules.audiotag.writer import AudioTagWriter
from app.log import logger


class MusicChain:
    """音乐处理链"""
    
    def __init__(self):
        self.scraper = MusicBrainzScraper()
        self.recognizer = AudDRecognizer()
        self.tag_writer = AudioTagWriter()
    
    async def scrape(self, media_info: MediaInfo) -> Optional[MediaInfo]:
        """刮削音乐元数据（委托给 MusicBrainzScraper.scrape_music）"""
        try:
            logger.info(f"开始刮削音乐: {media_info.title}")
            result = self.scraper.scrape_music(media_info)
            if result:
                logger.info(f"音乐刮削成功: {result.title}")
            else:
                logger.warning(f"未找到匹配的音乐元数据: {media_info.title}")
            return result
        except Exception as e:
            logger.error(f"音乐刮削异常: {e}")
            return None
    
    async def recognize(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """通过音频指纹识别音乐"""
        try:
            logger.info(f"开始识别音频文件: {file_path}")
            result = self.recognizer.recognize(str(file_path))
            if result:
                logger.info(f"音频识别成功: {result.get('title')} - {result.get('artist')}")
            else:
                logger.warning(f"音频识别失败: {file_path}")
            return result
        except Exception as e:
            logger.error(f"音频识别异常: {e}")
            return None
    
    async def write_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入音频标签"""
        try:
            logger.info(f"开始写入音频标签: {file_path}")
            tags = {
                "title": media_info.title,
                "artist": media_info.artist,
                "album": media_info.album_name,
                "year": str(media_info.release_year) if media_info.release_year else None,
                "track_number": getattr(media_info, 'track_number', None),
                "disc_number": getattr(media_info, 'disc_number', None),
                "genres": getattr(media_info, 'genres', None),
            }
            tags = {k: v for k, v in tags.items() if v is not None}
            success = self.tag_writer.write_tags(str(file_path), tags)
            if success:
                logger.info(f"音频标签写入成功: {file_path}")
            else:
                logger.warning(f"音频标签写入失败: {file_path}")
            return success
        except Exception as e:
            logger.error(f"音频标签写入异常: {e}")
            return False
    
    async def write_tags_batch(self, file_paths: List[Path], media_infos: List[MediaInfo]) -> Dict[str, bool]:
        """批量写入音频标签"""
        results = {}
        for path, info in zip(file_paths, media_infos):
            results[str(path)] = await self.write_tags(path, info)
        return results
    
    async def search(self, query: str, page: int = 1, size: int = 20) -> List[Dict[str, Any]]:
        """搜索音乐（通过 MusicBrainz API）"""
        try:
            logger.info(f"搜索音乐: {query}")
            results = self.scraper.api.search_release_group(release=query, limit=size, offset=(page - 1) * size)
            return results or []
        except Exception as e:
            logger.error(f"音乐搜索异常: {e}")
            return []
    
    async def get_album(self, album_id: str) -> Optional[Dict[str, Any]]:
        """获取专辑详情"""
        try:
            logger.info(f"获取专辑详情: {album_id}")
            return self.scraper.api.get_release_group_detail(album_id)
        except Exception as e:
            logger.error(f"获取专辑详情异常: {e}")
            return None
    
    async def get_artist(self, artist_id: str) -> Optional[Dict[str, Any]]:
        """获取艺术家详情"""
        try:
            logger.info(f"获取艺术家详情: {artist_id}")
            return self.scraper.api.get_artist_detail(artist_id)
        except Exception as e:
            logger.error(f"获取艺术家详情异常: {e}")
            return None
