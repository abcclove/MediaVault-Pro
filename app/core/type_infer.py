# app/core/type_infer.py
# 媒体类型推断引擎

import re
import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from dataclasses import dataclass
from enum import Enum

from app.schemas.types import MediaType, AnimeSubType, ShortDramaPlatform, MusicFormat


@dataclass
class TypeInferenceResult:
    """类型推断结果"""
    media_type: MediaType
    confidence: float  # 置信度 0.0-1.0
    evidence: List[str] = None  # 推断依据
    subtype: Optional[str] = None  # 子类型（如 anime_subtype, platform）
    
    def __post_init__(self):
        if self.evidence is None:
            self.evidence = []


class TypeInferrer:
    """媒体类型推断引擎"""
    
    # 音频文件扩展名
    AUDIO_EXTENSIONS = {
        '.mp3': MusicFormat.MP3,
        '.flac': MusicFormat.FLAC,
        '.aac': MusicFormat.AAC,
        '.m4a': MusicFormat.AAC,
        '.wav': MusicFormat.WAV,
        '.alac': MusicFormat.ALAC,
        '.dsd': MusicFormat.DSD,
        '.opus': MusicFormat.OPUS,
        '.ogg': MusicFormat.OPUS,
    }
    
    # 视频文件扩展名
    VIDEO_EXTENSIONS = {
        '.mp4', '.mkv', '.avi', '.mov', '.wmv', '.flv', '.webm', '.m4v', '.ts', '.m2ts'
    }
    
    # 类型标记词（正则表达式）
    TYPE_MARKERS = {
        MediaType.ANIME: [
            # 字幕组标记
            r'\[.*字幕组.*\]',
            r'【.*字幕组.*】',
            r'\[.*Sub.*\]',
            # 动漫关键词
            r'(?i)\b(动画|动漫|アニメ|anime)\b',
            r'(?i)\b(剧场版|劇場版|movie)\b',
            r'(?i)\b(OVA|OAD|SP|特别篇)\b',
            # BD/DVD标记
            r'(?i)\b(BD|BDRip|Blu-ray|BluRay)\b',
            r'(?i)\b(DVD|DVDRip)\b',
            # 集数模式（动漫常用）
            r'(?i)\b(\d{2,3}话|\d{2,3}集)\b',
            r'第\d{2,3}话',
        ],
        MediaType.MUSIC: [
            # 音频格式
            r'(?i)\b(FLAC|MP3|AAC|WAV|ALAC|DTS|DSD|Opus)\b',
            # 音乐关键词
            r'(?i)\b(Album|Single|EP|Discography|Compilation)\b',
            r'(?i)\b(专辑|单曲|EP|精选集)\b',
            # 碟片标记
            r'(?i)\b(CD\d+|Disc\s*\d+|Disc\d+)\b',
            # 曲目标记
            r'(?i)\b(track\s*\d+|曲目\d+|曲\d+)\b',
            r'^\d{2}\s*[-~]\s*',  # 01 - 曲名
        ],
        MediaType.SHORT_DRAMA: [
            # 平台关键词
            r'(?i)\b(抖音|快手|微视|B站|bilibili|YouTube)\b',
            r'(?i)\b(短剧|竖屏剧|微短剧|短视频剧)\b',
            # 集数模式（短剧常用3位集数）
            r'EP\d{3}',  # EP001
            r'第\d{3}集',  # 第001集
            r'^\d{3}\s*[-~]\s*',  # 001 - 标题
        ],
        MediaType.TV: [
            # 标准剧集格式
            r'S\d{1,2}E\d{1,2}',  # S01E01
            r'Season\s*\d+',  # Season 1
            r'第\d{1,2}季',
            # 电视剧关键词
            r'(?i)\b(剧集|电视剧|TV Series|Series)\b',
        ],
        MediaType.MOVIE: [
            # 电影关键词
            r'(?i)\b(电影|Movie|Film|剧场版)\b',
            # 年份模式（电影常用）
            r'\(\d{4}\)',  # (2023)
            r'\d{4}\.',  # 2023.
        ],
    }
    
    # 平台关键词映射
    PLATFORM_KEYWORDS = {
        ShortDramaPlatform.DOUYIN: ['抖音', 'douyin', 'dy'],
        ShortDramaPlatform.KUAISHOU: ['快手', 'kuaishou', 'ks'],
        ShortDramaPlatform.WEISHI: ['微视', 'weishi', 'ws'],
        ShortDramaPlatform.BILIBILI: ['B站', 'bilibili', 'bili', '哔哩哔哩'],
        ShortDramaPlatform.YOUTUBE: ['YouTube', 'Youtube', 'youtube', 'yt'],
    }
    
    def infer_from_filename(self, filename: str) -> TypeInferenceResult:
        """从文件名推断媒体类型"""
        filename_lower = filename.lower()
        results = []
        
        # 1. 检查文件扩展名
        ext_result = self._infer_from_extension(filename)
        if ext_result:
            results.append(ext_result)
        
        # 2. 检查类型标记词
        for media_type, patterns in self.TYPE_MARKERS.items():
            for pattern in patterns:
                if re.search(pattern, filename, re.IGNORECASE):
                    confidence = 0.7  # 标记词匹配置信度
                    
                    # 特殊处理：动漫标记词
                    if media_type == MediaType.ANIME:
                        # 检查是否为剧场版
                        if re.search(r'(?i)\b(剧场版|劇場版|movie)\b', filename):
                            subtype = AnimeSubType.MOVIE
                        elif re.search(r'(?i)\b(OVA|OAD)\b', filename):
                            subtype = AnimeSubType.OVA
                        else:
                            subtype = AnimeSubType.TV
                    else:
                        subtype = None
                    
                    results.append(TypeInferenceResult(
                        media_type=media_type,
                        confidence=confidence,
                        evidence=[f"匹配标记词: {pattern}"],
                        subtype=subtype
                    ))
        
        # 3. 检查平台关键词（短剧）
        platform_result = self._infer_platform(filename)
        if platform_result:
            results.append(platform_result)
        
        # 4. 检查集数模式
        episode_result = self._infer_from_episode_pattern(filename)
        if episode_result:
            results.append(episode_result)
        
        # 5. 如果没有匹配结果，使用默认推断
        if not results:
            return self._default_inference(filename)
        
        # 选择置信度最高的结果
        best_result = max(results, key=lambda x: x.confidence)
        
        # 如果多个结果置信度相近，进行冲突解决
        high_confidence_results = [r for r in results if r.confidence >= 0.6]
        if len(high_confidence_results) > 1:
            best_result = self._resolve_conflicts(high_confidence_results, filename)
        
        return best_result
    
    def infer_from_directory(self, directory: str) -> Optional[MediaType]:
        """从目录名推断媒体类型"""
        dir_name = Path(directory).name.lower()
        
        # 目录名包含类型关键词
        type_keywords = {
            'movie': MediaType.MOVIE,
            '电影': MediaType.MOVIE,
            'tv': MediaType.TV,
            '电视剧': MediaType.TV,
            'anime': MediaType.ANIME,
            '动漫': MediaType.ANIME,
            'animation': MediaType.ANIME,
            'music': MediaType.MUSIC,
            '音乐': MediaType.MUSIC,
            'short': MediaType.SHORT_DRAMA,
            '短剧': MediaType.SHORT_DRAMA,
        }
        
        for keyword, media_type in type_keywords.items():
            if keyword in dir_name:
                return media_type
        
        # 检查父目录
        parent_dir = Path(directory).parent.name.lower()
        for keyword, media_type in type_keywords.items():
            if keyword in parent_dir:
                return media_type
        
        return None
    
    def infer_from_file_metadata(self, file_path: str) -> Optional[TypeInferenceResult]:
        """从文件元数据推断类型"""
        try:
            # 检查文件大小和时长（需要外部工具）
            file_size = os.path.getsize(file_path)
            
            # 音频文件通常较小（< 100MB）
            if file_size < 100 * 1024 * 1024:  # 100MB
                # 尝试读取音频标签
                if self._has_audio_tags(file_path):
                    return TypeInferenceResult(
                        media_type=MediaType.MUSIC,
                        confidence=0.8,
                        evidence=["检测到音频标签"]
                    )
            
            # 视频文件：检查时长（需要ffprobe等工具）
            # 这里简化处理，实际实现需要集成视频分析
            
            return None
        except Exception:
            return None
    
    def _infer_from_extension(self, filename: str) -> Optional[TypeInferenceResult]:
        """从文件扩展名推断类型"""
        ext = Path(filename).suffix.lower()
        
        if ext in self.AUDIO_EXTENSIONS:
            return TypeInferenceResult(
                media_type=MediaType.MUSIC,
                confidence=0.9,
                evidence=[f"音频文件扩展名: {ext}"]
            )
        elif ext in self.VIDEO_EXTENSIONS:
            # 视频文件扩展名，需要进一步分析
            return None
        elif ext in ['.nfo', '.srt', '.ass', '.ssa']:
            # 辅助文件，忽略
            return None
        
        return None
    
    def _infer_platform(self, filename: str) -> Optional[TypeInferenceResult]:
        """推断平台（用于短剧）"""
        filename_lower = filename.lower()
        
        for platform, keywords in self.PLATFORM_KEYWORDS.items():
            for keyword in keywords:
                if keyword.lower() in filename_lower:
                    return TypeInferenceResult(
                        media_type=MediaType.SHORT_DRAMA,
                        confidence=0.75,
                        evidence=[f"平台关键词: {keyword}"],
                        subtype=platform.value
                    )
        
        return None
    
    def _infer_from_episode_pattern(self, filename: str) -> Optional[TypeInferenceResult]:
        """从集数模式推断类型"""
        # 标准剧集模式：S01E01
        if re.search(r'S\d{1,2}E\d{1,2}', filename, re.IGNORECASE):
            # 进一步判断是TV还是动漫
            if self._has_anime_markers(filename):
                return TypeInferenceResult(
                    media_type=MediaType.ANIME,
                    confidence=0.7,
                    evidence=["标准剧集格式 + 动漫标记"],
                    subtype=AnimeSubType.TV.value
                )
            else:
                return TypeInferenceResult(
                    media_type=MediaType.TV,
                    confidence=0.7,
                    evidence=["标准剧集格式"]
                )
        
        # 短剧模式：EP001, 第001集
        if re.search(r'EP\d{3}', filename) or re.search(r'第\d{3}集', filename):
            return TypeInferenceResult(
                media_type=MediaType.SHORT_DRAMA,
                confidence=0.8,
                evidence=["短剧集数格式（3位数字）"]
            )
        
        # 音乐模式：01 - 曲名
        if re.search(r'^\d{2}\s*[-~]\s*', filename):
            return TypeInferenceResult(
                media_type=MediaType.MUSIC,
                confidence=0.6,
                evidence=["音乐曲目格式"]
            )
        
        return None
    
    def _has_anime_markers(self, text: str) -> bool:
        """检查是否包含动漫标记"""
        anime_patterns = self.TYPE_MARKERS[MediaType.ANIME]
        for pattern in anime_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return True
        return False
    
    def _has_audio_tags(self, file_path: str) -> bool:
        """检查文件是否有音频标签（简化实现）"""
        # 实际实现需要使用 mutagen 或 tinytag 等库
        # 这里返回假值，实际项目需要实现
        return False
    
    def _default_inference(self, filename: str) -> TypeInferenceResult:
        """默认推断逻辑"""
        # 基于文件扩展名
        ext = Path(filename).suffix.lower()
        
        if ext in self.AUDIO_EXTENSIONS:
            return TypeInferenceResult(
                media_type=MediaType.MUSIC,
                confidence=0.5,
                evidence=["基于文件扩展名推断"]
            )
        elif ext in self.VIDEO_EXTENSIONS:
            # 视频文件，默认为电影
            return TypeInferenceResult(
                media_type=MediaType.MOVIE,
                confidence=0.3,
                evidence=["视频文件默认推断为电影"]
            )
        else:
            return TypeInferenceResult(
                media_type=MediaType.UNKNOWN,
                confidence=0.1,
                evidence=["无法推断类型"]
            )
    
    def _resolve_conflicts(self, results: List[TypeInferenceResult], filename: str) -> TypeInferenceResult:
        """解决类型推断冲突"""
        # 按类型优先级排序
        type_priority = {
            MediaType.MUSIC: 5,      # 音频扩展名最确定
            MediaType.ANIME: 4,      # 动漫标记通常明确
            MediaType.SHORT_DRAMA: 3, # 短剧有平台标记
            MediaType.TV: 2,         # 电视剧
            MediaType.MOVIE: 1,      # 电影
            MediaType.UNKNOWN: 0,
        }
        
        # 按优先级和置信度加权排序
        def score(result: TypeInferenceResult) -> float:
            priority = type_priority.get(result.media_type, 0)
            return result.confidence * 0.7 + priority * 0.3
        
        sorted_results = sorted(results, key=score, reverse=True)
        return sorted_results[0]
    
    def infer_comprehensive(self, file_path: str, filename: str = None) -> TypeInferenceResult:
        """综合推断：文件名 + 目录 + 文件元数据"""
        if filename is None:
            filename = Path(file_path).name
        
        # 1. 从文件名推断
        filename_result = self.infer_from_filename(filename)
        
        # 2. 从目录推断
        directory = str(Path(file_path).parent)
        dir_type = self.infer_from_directory(directory)
        
        # 3. 从文件元数据推断
        metadata_result = self.infer_from_file_metadata(file_path)
        
        # 收集所有证据
        all_results = [filename_result]
        evidence = filename_result.evidence.copy()
        
        if dir_type and dir_type != filename_result.media_type:
            # 目录类型与文件名推断不同，降低置信度但记录证据
            evidence.append(f"目录类型提示: {dir_type.value}")
            # 如果目录类型明确，适当调整
            if dir_type in [MediaType.MUSIC, MediaType.ANIME]:
                # 音乐和动漫的目录通常很明确
                filename_result.confidence *= 0.8
        
        if metadata_result:
            all_results.append(metadata_result)
            evidence.extend(metadata_result.evidence)
            
            # 如果元数据结果与文件名结果一致，提高置信度
            if metadata_result.media_type == filename_result.media_type:
                filename_result.confidence = min(1.0, filename_result.confidence + 0.1)
        
        # 更新证据
        filename_result.evidence = evidence
        
        return filename_result


# 全局单例实例
type_inferrer = TypeInferrer()