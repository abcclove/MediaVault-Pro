"""
Player 播放器模块

提供视频解码能力：
- 自动检测系统可用的解码器（FFmpeg、VLC、DirectShow）
- 获取视频流信息（分辨率、编码、码率、时长、音轨、字幕轨）
- 提取视频缩略图
- 格式转换
- 硬件加速检测（NVIDIA NVENC、Intel QSV、AMD AMF）

生命周期：
- init_module：检测系统已安装的解码器
- stop：清理资源
"""

import logging
from typing import Optional, Tuple, Union

from fastapi import APIRouter

from app.log import logger as app_logger
from app.modules import _ModuleBase
from app.modules.player.decoder import (
    PlayerDecoder,
    DecoderType,
    HardwareAccelType,
    VideoStreamInfo,
    AudioTrack,
    SubtitleTrack,
)
from app.schemas.types import ModuleType, OtherModulesType

module_router = APIRouter()

router = module_router

logger = logging.getLogger(__name__)


class PlayerModule(_ModuleBase):
    """Player 模块

    管理视频解码器生命周期，提供统一的解码能力入口。
    """

    # 解码器实例
    decoder: PlayerDecoder = None

    def init_module(self) -> None:
        self.decoder = PlayerDecoder()
        status = self.decoder.get_decoder_status()
        logger.info(
            f"播放器模块初始化完成 | "
            f"主解码器: {status['primary']} | "
            f"可用解码器: {status['available']} | "
            f"硬件加速: {status['hardware_accels']}"
        )

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    @staticmethod
    def get_name() -> str:
        return "播放器"

    @staticmethod
    def get_type() -> ModuleType:
        return ModuleType.Other

    @staticmethod
    def get_subtype():
        return OtherModulesType.Subtitle  # 暂归类到 Other 杂项，后续可扩展

    def stop(self) -> None:
        # PlayerDecoder 使用 subprocess 调用外部工具，无需显式清理
        self.decoder = None
        logger.info("播放器模块已停止")

    def test(self) -> Optional[Tuple[bool, str]]:
        try:
            status = self.decoder.get_decoder_status()
            if status["primary"] != DecoderType.UNKNOWN.value:
                return True, f"主解码器: {status['primary']}"
            return False, "未检测到任何可用解码器"
        except Exception as e:
            return False, str(e)


__all__ = [
    "PlayerDecoder",
    "PlayerModule",
    "DecoderType",
    "HardwareAccelType",
    "VideoStreamInfo",
    "AudioTrack",
    "SubtitleTrack",
]
