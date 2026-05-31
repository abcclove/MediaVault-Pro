# app/modules/nfo/writer.py
# NFO 元数据写入器
#
# 支持电影、电视剧、动漫、短剧的 NFO 文件生成
# 音乐类型使用专门的音频标签写入器（audiotag）
# NFO 格式：Kodi 兼容的 XML

import logging
from pathlib import Path
from typing import Optional, Dict, Any
from xml.dom import minidom
from xml.etree.ElementTree import Element, SubElement, tostring
from app.schemas.types import MediaType
from app.core.context import MediaInfo

logger = logging.getLogger(__name__)


class NFOWriter:
    """NFO 元数据写入器
    
    支持以下媒体类型的 NFO 生成：
    - 电影（movie.nfo）
    - 电视剧（tvshow.nfo / episode.nfo）
    - 动漫（tvshow.nfo / episode.nfo）
    - 短剧（tvshow.nfo / episode.nfo）
    """
    
    name = "nfo_writer"
    priority = 100
    
    def write_nfo(self, media_info: MediaInfo, output_dir: Path) -> Optional[Path]:
        """写入 NFO 文件
        
        Args:
            media_info: 媒体信息
            output_dir: 输出目录
            
        Returns:
            NFO 文件路径，失败返回 None
        """
        if not media_info or not media_info.media_type:
            logger.warning("MediaInfo 为空，无法写入 NFO")
            return None
        
        media_type = media_info.media_type
        
        if media_type == MediaType.MUSIC:
            logger.debug("音乐类型不使用 NFO，跳过")
            return None
        
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
            
            if media_type == MediaType.MOVIE:
                nfo_content = self._generate_movie_nfo(media_info)
                nfo_filename = "movie.nfo"
            elif media_type in [MediaType.TV, MediaType.ANIME, MediaType.SHORT_DRAMA]:
                nfo_content = self._generate_tvshow_nfo(media_info)
                nfo_filename = "tvshow.nfo"
            else:
                logger.warning(f"不支持的媒体类型: {media_type}")
                return None
            
            nfo_path = output_dir / nfo_filename
            nfo_path.write_text(nfo_content, encoding="utf-8")
            
            logger.info(f"NFO 写入成功: {nfo_path}")
            return nfo_path
        except Exception as e:
            logger.error(f"NFO 写入失败: {e}", exc_info=True)
            return None
    
    def write_episode_nfo(self, media_info: MediaInfo, output_path: Path) -> Optional[Path]:
        """写入剧集级 NFO 文件"""
        try:
            if output_path.suffix:
                output_dir = output_path.parent
                nfo_filename = output_path.stem + ".nfo"
            else:
                output_dir = output_path
                nfo_filename = "episode.nfo"
            
            output_dir.mkdir(parents=True, exist_ok=True)
            
            nfo_content = self._generate_episode_nfo(media_info)
            
            nfo_path = output_dir / nfo_filename
            nfo_path.write_text(nfo_content, encoding="utf-8")
            
            logger.info(f"剧集 NFO 写入成功: {nfo_path}")
            return nfo_path
        except Exception as e:
            logger.error(f"剧集 NFO 写入失败: {e}", exc_info=True)
            return None
    
    def _generate_movie_nfo(self, media_info: MediaInfo) -> str:
        """生成电影 NFO（Kodi 格式）"""
        root = Element("movie")
        self._add_common_elements(root, media_info)
        
        self._add_element(root, "originaltitle", media_info.original_title)
        self._add_element(root, "tagline", media_info.tagline)
        self._add_element(root, "premiered", media_info.release_date)
        self._add_element(root, "runtime", str(media_info.runtime) if media_info.runtime else None)
        self._add_element(root, "country", media_info.country)
        self._add_element(root, "mpaa", media_info.mpaa)
        
        if media_info.directors:
            for director in media_info.directors:
                self._add_element(root, "director", director.get("name"))
        
        if media_info.actors:
            for actor in media_info.actors[:20]:
                actor_elem = SubElement(root, "actor")
                self._add_element(actor_elem, "name", actor.get("name"))
                self._add_element(actor_elem, "role", actor.get("role"))
                self._add_element(actor_elem, "thumb", actor.get("thumb"))
        
        return self._pretty_xml(root)
    
    def _generate_tvshow_nfo(self, media_info: MediaInfo) -> str:
        """生成电视剧/动漫/短剧 NFO"""
        root = Element("tvshow")
        self._add_common_elements(root, media_info)
        
        self._add_element(root, "originaltitle", media_info.original_title)
        self._add_element(root, "premiered", media_info.release_date)
        self._add_element(root, "status", media_info.status)
        self._add_element(root, "season", str(media_info.total_seasons) if media_info.total_seasons else None)
        self._add_element(root, "episode", str(media_info.total_episodes) if media_info.total_episodes else None)
        self._add_element(root, "runtime", str(media_info.runtime) if media_info.runtime else None)
        self._add_element(root, "country", media_info.country)
        
        if media_info.is_anime():
            self._add_element(root, "animesubtype", media_info.anime_subtype)
            self._add_element(root, "studio", media_info.studio)
            if media_info.seiyu_list:
                for seiyu in media_info.seiyu_list:
                    seiyu_elem = SubElement(root, "voiceactor")
                    self._add_element(seiyu_elem, "name", seiyu.get("name"))
                    self._add_element(seiyu_elem, "character", seiyu.get("character"))
        
        if media_info.is_short_drama():
            self._add_element(root, "platform", media_info.platform)
            self._add_element(root, "creator", media_info.creator)
            self._add_element(root, "playcount", str(media_info.play_count) if media_info.play_count else None)
        
        if media_info.actors:
            for actor in media_info.actors[:20]:
                actor_elem = SubElement(root, "actor")
                self._add_element(actor_elem, "name", actor.get("name"))
                self._add_element(actor_elem, "role", actor.get("role"))
        
        return self._pretty_xml(root)
    
    def _generate_episode_nfo(self, media_info: MediaInfo) -> str:
        """生成剧集 NFO"""
        root = Element("episodedetails")
        self._add_common_elements(root, media_info)
        
        self._add_element(root, "season", str(media_info.season) if media_info.season else None)
        self._add_element(root, "episode", str(media_info.episode) if media_info.episode else None)
        self._add_element(root, "aired", media_info.release_date)
        self._add_element(root, "runtime", str(media_info.runtime) if media_info.runtime else None)
        
        if media_info.actors:
            for actor in media_info.actors[:10]:
                actor_elem = SubElement(root, "actor")
                self._add_element(actor_elem, "name", actor.get("name"))
                self._add_element(actor_elem, "role", actor.get("role"))
        
        return self._pretty_xml(root)
    
    def _add_common_elements(self, root: Element, media_info: MediaInfo) -> None:
        """添加通用 NFO 元素"""
        self._add_element(root, "title", media_info.title or "未知")
        self._add_element(root, "plot", media_info.plot)
        self._add_element(root, "outline", media_info.outline)
        self._add_element(root, "year", str(media_info.release_year) if media_info.release_year else None)
        self._add_element(root, "rating", str(media_info.rating) if media_info.rating else None)
        self._add_element(root, "votes", str(media_info.votes) if media_info.votes else None)
        
        if media_info.tmdb_id:
            unique_id = SubElement(root, "uniqueid")
            unique_id.set("type", "tmdb")
            unique_id.text = str(media_info.tmdb_id)
        
        if media_info.bangumi_id:
            unique_id = SubElement(root, "uniqueid")
            unique_id.set("type", "bangumi")
            unique_id.text = str(media_info.bangumi_id)
        
        if media_info.musicbrainz_id:
            unique_id = SubElement(root, "uniqueid")
            unique_id.set("type", "musicbrainz")
            unique_id.text = str(media_info.musicbrainz_id)
        
        if media_info.genres:
            for genre in media_info.genres:
                self._add_element(root, "genre", genre)
        
        if media_info.production_companies:
            for company in media_info.production_companies:
                self._add_element(root, "studio", company.get("name"))
        
        if media_info.poster_url:
            art = SubElement(root, "thumb")
            art.set("aspect", "poster")
            art.text = media_info.poster_url
        
        if media_info.backdrop_url:
            art = SubElement(root, "fanart")
            art.set("thumb", media_info.backdrop_url)
    
    def _add_element(self, parent: Element, tag: str, text: Optional[str]) -> None:
        """添加元素（仅当文本不为空）"""
        if text is not None and str(text).strip():
            elem = SubElement(parent, tag)
            elem.text = str(text).strip()
    
    def _pretty_xml(self, elem: Element) -> str:
        """格式化 XML 输出"""
        rough_string = tostring(elem, encoding="utf-8", method="xml")
        reparsed = minidom.parseString(rough_string)
        return reparsed.toprettyxml(indent="  ", encoding="utf-8").decode("utf-8")


class NFOReader:
    """NFO 元数据读取器"""
    
    def read_nfo(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """读取 NFO 文件"""
        try:
            import xml.etree.ElementTree as ET
            
            tree = ET.parse(str(file_path))
            root = tree.getroot()
            
            result = {}
            result["title"] = self._get_text(root, "title")
            result["plot"] = self._get_text(root, "plot")
            result["year"] = self._get_text(root, "year")
            result["rating"] = self._get_text(root, "rating")
            
            unique_ids = root.findall("uniqueid")
            for unique_id in unique_ids:
                id_type = unique_id.get("type", "")
                if id_type == "tmdb":
                    result["tmdb_id"] = unique_id.text
                elif id_type == "bangumi":
                    result["bangumi_id"] = unique_id.text
                elif id_type == "musicbrainz":
                    result["musicbrainz_id"] = unique_id.text
            
            genres = root.findall("genre")
            result["genres"] = [genre.text for genre in genres if genre.text]
            
            return result
        except Exception as e:
            logger.error(f"NFO 读取失败: {file_path}, 错误: {e}")
            return None
    
    def _get_text(self, elem: Element, tag: str) -> Optional[str]:
        """获取元素的文本内容"""
        child = elem.find(tag)
        if child is not None and child.text:
            return child.text.strip()
        return None