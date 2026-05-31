# app/modules/audiotag/writer.py
# 音频标签写入器
#
# 支持 MP3 (ID3v2)、FLAC (Vorbis Comment)、AAC、OGG 等格式
# 写入标签包括：标题、艺术家、专辑、流派、封面图片等

import logging
from pathlib import Path
from typing import Optional, Dict, Any, List
from app.schemas.types import MediaType
from app.core.context import MediaInfo

logger = logging.getLogger(__name__)


class AudioTagWriter:
    """音频标签写入器
    
    支持的格式：
    - MP3: ID3v2.4 标签（使用 mutagen.id3）
    - FLAC: Vorbis Comment 标签（使用 mutagen.flac）
    - AAC/M4A: MP4 标签（使用 mutagen.mp4）
    - OGG: Vorbis Comment 标签（使用 mutagen.ogg）
    - WAV: 基础标签（使用 mutagen.wave）
    """
    
    name = "audiotag_writer"
    priority = 100
    
    # 格式 -> 标签类型映射
    FORMAT_MAP = {
        ".mp3": "id3",
        ".flac": "flac",
        ".m4a": "mp4",
        ".aac": "mp4",
        ".ogg": "ogg",
        ".opus": "ogg",
        ".wav": "wav",
        ".aiff": "aiff",
        ".ape": "ape",
    }
    
    def write_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入音频标签
        
        Args:
            file_path: 音频文件路径
            media_info: 媒体信息（音乐类型）
            
        Returns:
            成功返回 True，失败返回 False
        """
        if not file_path.exists():
            logger.warning(f"音频文件不存在: {file_path}")
            return False
        
        if not media_info or media_info.media_type != MediaType.MUSIC:
            logger.warning(f"非音乐类型，跳过音频标签写入")
            return False
        
        ext = file_path.suffix.lower()
        tag_type = self.FORMAT_MAP.get(ext)
        
        if not tag_type:
            logger.warning(f"不支持的音频格式: {ext}")
            return False
        
        try:
            if tag_type == "id3":
                return self._write_id3_tags(file_path, media_info)
            elif tag_type == "flac":
                return self._write_flac_tags(file_path, media_info)
            elif tag_type == "mp4":
                return self._write_mp4_tags(file_path, media_info)
            elif tag_type == "ogg":
                return self._write_ogg_tags(file_path, media_info)
            elif tag_type == "wav":
                return self._write_wav_tags(file_path, media_info)
            else:
                logger.warning(f"不支持的标签类型: {tag_type}")
                return False
        except Exception as e:
            logger.error(f"音频标签写入失败: {e}", exc_info=True)
            return False
    
    def write_tags_batch(self, file_paths: List[Path], 
                         media_info_list: List[MediaInfo]) -> Dict[Path, bool]:
        """批量写入音频标签"""
        if len(file_paths) != len(media_info_list):
            logger.warning(f"文件路径数({len(file_paths)})与媒体信息数({len(media_info_list)})不匹配")
            return {}
        
        results = {}
        for file_path, media_info in zip(file_paths, media_info_list):
            results[file_path] = self.write_tags(file_path, media_info)
        
        success_count = sum(1 for v in results.values() if v)
        logger.info(f"批量音频标签写入完成: {success_count}/{len(results)}")
        return results
    
    def _write_id3_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入 ID3v2 标签（MP3）"""
        try:
            from mutagen.id3 import ID3, TIT2, TPE1, TALB, TCON, TDRC, TRCK, APIC, TPUB, TCOM, TPE2, TSO2
            
            tags = ID3()
            try:
                tags.load(str(file_path))
            except:
                pass
            
            if media_info.title:
                tags.add(TIT2(encoding=3, text=media_info.title))
            if media_info.artist:
                tags.add(TPE1(encoding=3, text=media_info.artist))
                tags.add(TPE2(encoding=3, text=media_info.artist))
            if media_info.album_name:
                tags.add(TALB(encoding=3, text=media_info.album_name))
            if media_info.genres and len(media_info.genres) > 0:
                tags.add(TCON(encoding=3, text=media_info.genres[0]))
            if media_info.release_year:
                tags.add(TDRC(encoding=3, text=str(media_info.release_year)))
            if media_info.track_number:
                track_text = str(media_info.track_number)
                if media_info.total_tracks:
                    track_text += f"/{media_info.total_tracks}"
                tags.add(TRCK(encoding=3, text=track_text))
            if media_info.composer:
                tags.add(TCOM(encoding=3, text=media_info.composer))
            if media_info.label:
                tags.add(TPUB(encoding=3, text=media_info.label))
            if media_info.album_artist:
                tags.add(TSO2(encoding=3, text=media_info.album_artist))
            
            if media_info.poster_path and Path(media_info.poster_path).exists():
                try:
                    cover_path = Path(media_info.poster_path)
                    with open(cover_path, "rb") as f:
                        cover_data = f.read()
                    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
                    mime = mime_map.get(cover_path.suffix.lower(), "image/jpeg")
                    tags.add(APIC(encoding=3, mime=mime, type=3, desc="Cover", data=cover_data))
                except Exception as e:
                    logger.warning(f"封面嵌入失败: {e}")
            
            tags.save(str(file_path), v2_version=4)
            logger.info(f"ID3 标签写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"ID3 标签写入失败: {file_path}, 错误: {e}")
            return False
    
    def _write_flac_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入 FLAC Vorbis Comment 标签"""
        try:
            from mutagen.flac import FLAC, Picture
            
            audio = FLAC(str(file_path))
            
            if media_info.title: audio["TITLE"] = media_info.title
            if media_info.artist: audio["ARTIST"] = media_info.artist
            if media_info.album_name: audio["ALBUM"] = media_info.album_name
            if media_info.genres and len(media_info.genres) > 0: audio["GENRE"] = media_info.genres[0]
            if media_info.release_year: audio["DATE"] = str(media_info.release_year)
            if media_info.track_number:
                audio["TRACKNUMBER"] = str(media_info.track_number)
                if media_info.total_tracks: audio["TRACKTOTAL"] = str(media_info.total_tracks)
            if media_info.composer: audio["COMPOSER"] = media_info.composer
            if media_info.label: audio["LABEL"] = media_info.label
            if media_info.album_artist: audio["ALBUMARTIST"] = media_info.album_artist
            
            if media_info.poster_path and Path(media_info.poster_path).exists():
                try:
                    cover_path = Path(media_info.poster_path)
                    with open(cover_path, "rb") as f:
                        cover_data = f.read()
                    picture = Picture()
                    picture.type = 3
                    picture.desc = "Cover"
                    mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}
                    picture.mime = mime_map.get(cover_path.suffix.lower(), "image/jpeg")
                    picture.data = cover_data
                    audio.clear_pictures()
                    audio.add_picture(picture)
                except Exception as e:
                    logger.warning(f"FLAC 封面嵌入失败: {e}")
            
            audio.save()
            logger.info(f"FLAC 标签写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"FLAC 标签写入失败: {file_path}, 错误: {e}")
            return False
    
    def _write_mp4_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入 MP4 标签（AAC/M4A）"""
        try:
            from mutagen.mp4 import MP4, MP4Cover
            
            audio = MP4(str(file_path))
            
            if media_info.title: audio["\xa9nam"] = media_info.title[:255]
            if media_info.artist: audio["\xa9ART"] = media_info.artist[:255]
            if media_info.album_name: audio["\xa9alb"] = media_info.album_name[:255]
            if media_info.genres and len(media_info.genres) > 0: audio["\xa9gen"] = media_info.genres[0][:255]
            if media_info.release_year: audio["\xa9day"] = str(media_info.release_year)
            if media_info.track_number:
                track_num = media_info.track_number
                total_tracks = media_info.total_tracks or track_num
                audio["trkn"] = [(track_num, total_tracks)]
            if media_info.composer: audio["\xa9wrt"] = media_info.composer[:255]
            
            if media_info.poster_path and Path(media_info.poster_path).exists():
                try:
                    cover_path = Path(media_info.poster_path)
                    with open(cover_path, "rb") as f:
                        cover_data = f.read()
                    format_map = {".jpg": MP4Cover.FORMAT_JPEG, ".jpeg": MP4Cover.FORMAT_JPEG, ".png": MP4Cover.FORMAT_PNG}
                    cover_format = format_map.get(cover_path.suffix.lower(), MP4Cover.FORMAT_JPEG)
                    audio["covr"] = [MP4Cover(cover_data, imageformat=cover_format)]
                except Exception as e:
                    logger.warning(f"MP4 封面嵌入失败: {e}")
            
            audio.save()
            logger.info(f"MP4 标签写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"MP4 标签写入失败: {file_path}, 错误: {e}")
            return False
    
    def _write_ogg_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入 OGG Vorbis Comment 标签"""
        try:
            from mutagen.oggvorbis import OggVorbis
            
            audio = OggVorbis(str(file_path))
            
            if media_info.title: audio["TITLE"] = media_info.title
            if media_info.artist: audio["ARTIST"] = media_info.artist
            if media_info.album_name: audio["ALBUM"] = media_info.album_name
            if media_info.genres and len(media_info.genres) > 0: audio["GENRE"] = media_info.genres[0]
            if media_info.release_year: audio["DATE"] = str(media_info.release_year)
            if media_info.track_number: audio["TRACKNUMBER"] = str(media_info.track_number)
            
            audio.save()
            logger.info(f"OGG 标签写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"OGG 标签写入失败: {file_path}, 错误: {e}")
            return False
    
    def _write_wav_tags(self, file_path: Path, media_info: MediaInfo) -> bool:
        """写入 WAV 基础标签"""
        try:
            from mutagen.wave import WAVE
            
            audio = WAVE(str(file_path))
            
            if media_info.title: audio["TITLE"] = media_info.title
            if media_info.artist: audio["ARTIST"] = media_info.artist
            if media_info.album_name: audio["ALBUM"] = media_info.album_name
            
            audio.save()
            logger.info(f"WAV 标签写入成功: {file_path}")
            return True
        except Exception as e:
            logger.error(f"WAV 标签写入失败: {file_path}, 错误: {e}")
            return False


class AudioTagReader:
    """音频标签读取器"""
    
    def read_tags(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """读取音频标签"""
        try:
            from mutagen import File
            
            audio = File(str(file_path))
            if audio is None:
                logger.warning(f"无法读取文件: {file_path}")
                return None
            
            result = {}
            if hasattr(audio, "tags") and audio.tags:
                tags = audio.tags
                for field in ["TITLE", "ARTIST", "ALBUM", "GENRE", "DATE", "TRACKNUMBER"]:
                    result[field.lower()] = tags.get(field, ["Unknown"])[0]
            
            return result
        except Exception as e:
            logger.error(f"音频标签读取失败: {file_path}, 错误: {e}")
            return None