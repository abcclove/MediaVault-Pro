# app/api/endpoints/player.py
# 视频播放器相关 API 端点

from typing import Optional
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query

from app.modules.player import PlayerModule
from app.log import logger

router = APIRouter()

# 单例模式下获取 PlayerModule 实例（由模块系统管理生命周期）
_player_module: Optional[PlayerModule] = None


def _get_player() -> PlayerModule:
    """获取或初始化 PlayerModule 实例"""
    global _player_module
    if _player_module is None:
        _player_module = PlayerModule()
        _player_module.init_module()
    return _player_module


@router.post("/info", summary="获取视频流信息")
async def get_video_info(
    file_path: str = Query(..., description="视频文件绝对路径"),
) -> dict:
    """获取视频流的完整信息（分辨率、编码、码率、时长、音轨、字幕轨）"""
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="视频文件不存在")

    player = _get_player()
    if not player.decoder:
        raise HTTPException(status_code=500, detail="播放解码器未就绪")

    info = player.decoder.get_stream_info(file_path)
    if not info:
        raise HTTPException(status_code=500, detail="无法解析视频流信息，请检查文件格式或解码器")

    return {"success": True, "data": info.to_dict()}


@router.post("/thumbnail", summary="提取视频缩略图")
async def extract_thumbnail(
    file_path: str = Query(..., description="视频文件绝对路径"),
    time_offset: float = Query(10.0, ge=0, description="截图时间点（秒），默认第10秒"),
    width: int = Query(320, ge=64, le=3840, description="缩略图宽度（像素）"),
) -> dict:
    """从视频指定时间点提取缩略图"""
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="视频文件不存在")

    player = _get_player()
    if not player.decoder:
        raise HTTPException(status_code=500, detail="播放解码器未就绪")

    output_path = player.decoder.extract_thumbnail(
        file_path,
        time_pos=time_offset,
        width=width,
    )
    if not output_path:
        raise HTTPException(status_code=500, detail="缩略图提取失败，请检查视频文件和解码器")

    return {"success": True, "thumbnail_path": output_path, "time_offset": time_offset}


@router.post("/convert", summary="视频格式转换")
async def convert_video(
    file_path: str = Query(..., description="输入视频文件绝对路径"),
    target_format: str = Query(..., description="目标容器格式（如 mp4、mkv、avi）"),
    video_codec: Optional[str] = Query(None, description="视频编码器（如 libx264、libx265）"),
    audio_codec: Optional[str] = Query(None, description="音频编码器（如 aac、libmp3lame）"),
    crf: int = Query(23, ge=0, le=51, description="质量参数（0-51，越小质量越好）"),
    preset: str = Query("medium", description="编码速度预设（ultrafast~veryslow）"),
) -> dict:
    """将视频转换为指定格式/编码"""
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="输入视频文件不存在")

    player = _get_player()
    if not player.decoder:
        raise HTTPException(status_code=500, detail="播放解码器未就绪")

    # 构建输出路径
    output_stem = path.stem
    output_dir = path.parent
    output_path = str(output_dir / f"{output_stem}_converted.{target_format.strip('.')}")

    result = player.decoder.convert(
        input_path=file_path,
        output_path=output_path,
        video_codec=video_codec,
        audio_codec=audio_codec,
        crf=crf,
        preset=preset,
    )
    if not result:
        raise HTTPException(status_code=500, detail="视频格式转换失败")

    return {
        "success": True,
        "input": file_path,
        "output": result,
        "target_format": target_format,
    }


@router.get("/decoders", summary="检测系统可用解码器")
async def get_decoders() -> dict:
    """检测并返回系统可用的视频解码器和硬件加速器"""
    player = _get_player()
    if not player.decoder:
        raise HTTPException(status_code=500, detail="播放解码器未就绪")

    status = player.decoder.get_decoder_status()
    return {
        "success": True,
        "primary": status["primary"],
        "available": status["available"],
        "hardware_accels": status["hardware_accels"],
        "ffmpeg_path": status.get("ffmpeg_path"),
        "vlc_path": status.get("vlc_path"),
    }
