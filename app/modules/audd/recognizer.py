# app/modules/audd/recognizer.py
# AudD 音频识别模块
#
# 基于音频指纹识别技术，为无元数据的音乐文件提供兜底识别
# 使用 AudD Music Recognition API

import hashlib
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

logger = logging.getLogger(__name__)


class AudDRecognizer:
    """AudD 音频指纹识别器
    
    提供音频文件识别能力：
    - 音频指纹提取（基于文件内容，而非文件名）
    - 在线音频识别
    - 识别结果包括：歌曲名、艺术家、专辑、发行年份等
    """
    
    name = "audd"
    priority = 90  # MusicBrainz 之后
    
    # AudD API 端点
    API_ENDPOINT = "https://api.audd.io/"
    
    # 支持的音频格式
    SUPPORTED_FORMATS = {'.mp3', '.flac', '.wav', '.ogg', '.m4a', '.aac', '.wma', '.ape'}
    
    def __init__(self):
        self._api_key = None
    
    @property
    def api_key(self) -> Optional[str]:
        if self._api_key is None:
            from app.core.config import settings
            self._api_key = settings.audd_api_key
        return self._api_key
    
    def recognize(self, file_path: Path) -> Optional[Dict[str, Any]]:
        """识别音频文件
        
        Args:
            file_path: 音频文件路径
            
        Returns:
            识别结果字典，包含：
            - title: 歌曲名
            - artist: 艺术家
            - album: 专辑名
            - release_date: 发行日期
            - genre: 流派
            - label: 唱片公司
            - confidence: 置信度（0-1）
        """
        if not self.api_key:
            logger.warning("AudD API 密钥未设置")
            return None
        
        if not file_path.exists():
            logger.warning(f"音频文件不存在: {file_path}")
            return None
        
        if file_path.suffix.lower() not in self.SUPPORTED_FORMATS:
            logger.warning(f"不支持的音频格式: {file_path.suffix}")
            return None
        
        try:
            # 1. 读取音频文件内容用于指纹提取
            audio_data = self._read_audio_data(file_path)
            if not audio_data:
                logger.warning(f"无法读取音频文件: {file_path}")
                return None
            
            # 2. 计算音频指纹
            fingerprint = self._compute_fingerprint(audio_data)
            
            # 3. 调用 AudD API 进行识别
            result = self._call_audd_api(fingerprint, audio_data)
            
            if not result or result.get("status") != "success":
                logger.warning(f"AudD 识别失败: {file_path}")
                return None
            
            # 4. 解析和返回结果
            recognition_result = result.get("result", {})
            if not recognition_result:
                return None
            
            parsed = {
                "title": recognition_result.get("title", ""),
                "artist": recognition_result.get("artist", ""),
                "album": recognition_result.get("album", ""),
                "release_date": recognition_result.get("release_date", ""),
                "genre": recognition_result.get("genre", ""),
                "label": recognition_result.get("label", ""),
                "confidence": recognition_result.get("confidence", 0),
            }
            
            logger.info(f"AudD 识别成功: {parsed['artist']} - {parsed['title']} (置信度: {parsed['confidence']})")
            return parsed
            
        except Exception as e:
            logger.error(f"AudD 识别失败: {e}", exc_info=True)
            return None
    
    def recognize_batch(self, file_paths: List[Path], 
                        min_confidence: float = 0.5) -> Dict[Path, Optional[Dict[str, Any]]]:
        """批量识别音频文件
        
        Args:
            file_paths: 音频文件路径列表
            min_confidence: 最低置信度阈值
            
        Returns:
            文件路径 -> 识别结果 的字典
        """
        results = {}
        for file_path in file_paths:
            result = self.recognize(file_path)
            if result and result.get("confidence", 0) >= min_confidence:
                results[file_path] = result
            else:
                results[file_path] = None
        return results
    
    def _read_audio_data(self, file_path: Path) -> Optional[bytes]:
        """读取音频文件数据"""
        try:
            # 限制读取大小（最多 5MB，避免过大文件）
            max_size = 5 * 1024 * 1024  # 5MB
            file_size = file_path.stat().st_size
            
            if file_size > max_size:
                logger.warning(f"音频文件过大 ({file_size} bytes)，只读取前 {max_size} bytes")
            
            with open(file_path, 'rb') as f:
                return f.read(min(file_size, max_size))
                
        except Exception as e:
            logger.error(f"读取音频文件失败: {e}")
            return None
    
    def _compute_fingerprint(self, audio_data: bytes) -> str:
        """计算音频指纹
        
        使用 SHA-256 哈希作为简单指纹。
        生产环境应使用专门的音频指纹算法（如 AcoustID/Chromaprint）。
        """
        return hashlib.sha256(audio_data).hexdigest()
    
    def _call_audd_api(self, fingerprint: str, audio_data: bytes) -> Optional[Dict[str, Any]]:
        """调用 AudD API 进行音频识别
        
        注意：此方法使用模拟实现。
        实际生产环境需要：
        1. 使用 requests 库发送 POST 请求到 AudD API
        2. 携带 API Key 和音频文件数据
        3. 处理 API 响应
        """
        try:
            import requests
            
            # 准备请求
            url = self.API_ENDPOINT
            
            # 方式1：发送音频文件（推荐）
            files = {
                'file': audio_data
            }
            
            data = {
                'api_token': self.api_key,
                'return': 'timecode,apple_music,spotify',
                'method': 'recognize'
            }
            
            # 方式2：发送音频指纹（备用）
            # data = {
            #     'api_token': self.api_key,
            #     'fingerprint': fingerprint,
            #     'return': 'timecode,apple_music,spotify'
            # }
            
            response = requests.post(url, data=data, files=files, timeout=30)
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"AudD API 调用失败: {e}")
            return None
        except Exception as e:
            logger.error(f"AudD API 调用异常: {e}")
            return None
    
    def is_supported_format(self, file_path: Path) -> bool:
        """检查文件格式是否支持"""
        return file_path.suffix.lower() in self.SUPPORTED_FORMATS
    
    def get_confidence_level(self, confidence: float) -> str:
        """获取置信度级别描述
        
        Args:
            confidence: 置信度（0-1）
            
        Returns:
            置信度级别描述
        """
        if confidence >= 0.9:
            return "极高（90%+）"
        elif confidence >= 0.7:
            return "高（70%-90%）"
        elif confidence >= 0.5:
            return "中等（50%-70%）"
        elif confidence >= 0.3:
            return "低（30%-50%）"
        else:
            return "极低（<30%）"


class AudDFallbackHandler:
    """AudD 兜底处理器
    
    当 MusicBrainz 刮削失败时，自动使用 AudD 进行兜底识别。
    维护刮削结果的质量筛选。
    """
    
    def __init__(self, recognizer: AudDRecognizer = None):
        self.recognizer = recognizer or AudDRecognizer()
        self.min_confidence = 0.5  # 最低置信度
    
    def fallback_recognize(self, file_path: Path, 
                          musicbrainz_result: Optional[Any] = None) -> Optional[Dict[str, Any]]:
        """兜底识别
        
        Args:
            file_path: 音频文件路径
            musicbrainz_result: MusicBrainz 刮削结果（可能为 None）
            
        Returns:
            AudD 识别结果，或 None
        """
        # 如果 MusicBrainz 已成功，不需要兜底
        if musicbrainz_result is not None:
            return None
        
        logger.info(f"MusicBrainz 刮削失败，使用 AudD 兜底: {file_path}")
        
        # 调用 AudD 识别
        result = self.recognizer.recognize(file_path)
        
        if not result:
            logger.warning(f"AudD 兜底识别也失败: {file_path}")
            return None
        
        confidence = result.get("confidence", 0)
        if confidence < self.min_confidence:
            logger.warning(f"AudD 识别置信度过低 ({confidence})，拒绝使用: {file_path}")
            return None
        
        logger.info(f"AudD 兜底识别成功: {result['artist']} - {result['title']}")
        return result