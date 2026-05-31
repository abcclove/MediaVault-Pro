# app/modules/player/decoder.py
# 视频解码模块
#
# 提供统一的视频解码能力，封装系统命令行工具：
# - FFmpeg（优先）：功能最全，覆盖所有编解码
# - VLC（备选）：可用于流媒体和某些专有格式
# - DirectShow（Windows 系统自带）：最后兜底
#
# 功能：
# - 检测系统已安装的解码器
# - 获取视频流信息（分辨率、编码、码率、时长、音轨、字幕轨）
# - 提取视频缩略图
# - 格式转换（使用 FFmpeg 命令行）
# - 硬件加速检测（NVIDIA NVENC、Intel QSV、AMD AMF）

import logging
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple

logger = logging.getLogger(__name__)


# ─── 数据模型 ───────────────────────────────────────────────────────


class DecoderType(Enum):
    """解码器类型"""
    FFMPEG = "ffmpeg"
    VLC = "vlc"
    DIRECTSHOW = "directshow"
    UNKNOWN = "unknown"


class HardwareAccelType(Enum):
    """硬件加速类型"""
    NVIDIA_NVENC = "nvidia_nvenc"
    INTEL_QSV = "intel_qsv"
    AMD_AMF = "amd_amf"
    NONE = "none"


@dataclass
class AudioTrack:
    """音频轨信息"""
    index: int
    codec: str
    language: Optional[str] = None
    channels: int = 2
    sample_rate: int = 44100
    bitrate: Optional[int] = None  # bps
    title: Optional[str] = None
    is_default: bool = False


@dataclass
class SubtitleTrack:
    """字幕轨信息"""
    index: int
    codec: str
    language: Optional[str] = None
    title: Optional[str] = None
    is_default: bool = False
    is_forced: bool = False


@dataclass
class VideoStreamInfo:
    """视频流完整信息"""
    file_path: str
    file_size: int = 0  # bytes
    duration: float = 0.0  # seconds
    width: int = 0
    height: int = 0
    video_codec: str = ""
    video_bitrate: Optional[int] = None  # bps
    frame_rate: float = 0.0
    pixel_format: str = ""
    display_aspect_ratio: str = ""
    container_format: str = ""
    audio_tracks: List[AudioTrack] = field(default_factory=list)
    subtitle_tracks: List[SubtitleTrack] = field(default_factory=list)
    has_chapters: bool = False

    @property
    def resolution(self) -> str:
        """分辨率标签"""
        if self.width >= 3840:
            return "4K"
        elif self.width >= 2560:
            return "2K"
        elif self.width >= 1920:
            return "1080p"
        elif self.width >= 1280:
            return "720p"
        elif self.width >= 720:
            return "480p"
        else:
            return f"{self.height}p"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "file_path": self.file_path,
            "file_size": self.file_size,
            "duration": self.duration,
            "width": self.width,
            "height": self.height,
            "resolution": self.resolution,
            "video_codec": self.video_codec,
            "video_bitrate": self.video_bitrate,
            "frame_rate": self.frame_rate,
            "pixel_format": self.pixel_format,
            "display_aspect_ratio": self.display_aspect_ratio,
            "container_format": self.container_format,
            "audio_tracks": [
                {
                    "index": a.index,
                    "codec": a.codec,
                    "language": a.language,
                    "channels": a.channels,
                    "sample_rate": a.sample_rate,
                    "bitrate": a.bitrate,
                    "title": a.title,
                    "is_default": a.is_default,
                }
                for a in self.audio_tracks
            ],
            "subtitle_tracks": [
                {
                    "index": s.index,
                    "codec": s.codec,
                    "language": s.language,
                    "title": s.title,
                    "is_default": s.is_default,
                    "is_forced": s.is_forced,
                }
                for s in self.subtitle_tracks
            ],
            "has_chapters": self.has_chapters,
        }


# ─── 系统命令检测 ───────────────────────────────────────────────────


def _find_executable(name: str, extra_paths: Optional[List[str]] = None) -> Optional[str]:
    """查找可执行文件路径

    Args:
        name: 可执行文件名（如 ffmpeg、vlc）
        extra_paths: 额外的搜索路径

    Returns:
        完整路径，未找到返回 None
    """
    # 1. 先检查 PATH 环境变量
    found = shutil.which(name)
    if found:
        return found

    # 2. 检查额外路径
    if extra_paths:
        for p in extra_paths:
            candidate = os.path.join(p, name) if not p.endswith(name) else p
            if os.path.isfile(candidate):
                return candidate

    # 3. Windows 常见安装路径
    if sys.platform == "win32":
        if name.lower() == "ffmpeg":
            for base in [
                os.environ.get("FFMPEG_PATH", ""),
                "C:\\ffmpeg",
                "C:\\Program Files\\ffmpeg",
                os.path.expandvars("%USERPROFILE%\\scoop\\apps\\ffmpeg\\current"),
            ]:
                target = os.path.join(base, "bin", "ffmpeg.exe") if base else ""
                if target and os.path.isfile(target):
                    return target
        elif name.lower() == "vlc":
            vlc_paths = [
                os.environ.get("VLC_PATH", ""),
                "C:\\Program Files\\VideoLAN\\VLC\\vlc.exe",
                "C:\\Program Files (x86)\\VideoLAN\\VLC\\vlc.exe",
            ]
            for p in vlc_paths:
                if p and os.path.isfile(p):
                    return p

    return None


# ─── FFmpeg 命令构建 ────────────────────────────────────────────────


class FFmpegCommand:
    """FFmpeg 命令行构建辅助"""

    def __init__(self, ffmpeg_path: str = "ffmpeg"):
        self._ffmpeg = ffmpeg_path
        self._ffprobe = ffmpeg_path.replace("ffmpeg", "ffprobe") if ffmpeg_path != "ffmpeg" else "ffprobe"

    def _run(self, cmd: List[str], timeout: int = 120) -> Tuple[bool, str, str]:
        """执行命令并捕获输出"""
        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            return proc.returncode == 0, proc.stdout.strip(), proc.stderr.strip()
        except subprocess.TimeoutExpired:
            return False, "", f"命令超时 ({timeout}s)"
        except FileNotFoundError:
            return False, "", f"可执行文件未找到: {cmd[0]}"
        except Exception as e:
            return False, "", str(e)

    def probe(self, file_path: str) -> Tuple[bool, str]:
        """使用 ffprobe 获取 JSON 格式的媒体信息"""
        cmd = [
            self._ffprobe,
            "-v", "quiet",
            "-print_format", "json",
            "-show_format",
            "-show_streams",
            "-show_chapters",
            file_path,
        ]
        success, stdout, stderr = self._run(cmd)
        return success, stdout if success else stderr

    def thumbnail(
        self,
        file_path: str,
        output_path: str,
        time_pos: float = 10.0,
        width: int = 320,
    ) -> Tuple[bool, str]:
        """提取缩略图"""
        cmd = [
            self._ffmpeg,
            "-y",
            "-ss", str(time_pos),
            "-i", file_path,
            "-vframes", "1",
            "-vf", f"scale={width}:-1",
            "-q:v", "3",
            output_path,
        ]
        success, stdout, stderr = self._run(cmd)
        return success, stderr

    def convert(
        self,
        input_path: str,
        output_path: str,
        video_codec: Optional[str] = None,
        audio_codec: Optional[str] = None,
        hw_accel: Optional[HardwareAccelType] = None,
        crf: int = 23,
        preset: str = "medium",
        extra_args: Optional[List[str]] = None,
    ) -> Tuple[bool, str]:
        """格式转换"""
        cmd = [self._ffmpeg, "-y"]

        # 硬件加速
        if hw_accel == HardwareAccelType.NVIDIA_NVENC:
            cmd += ["-hwaccel", "cuda"]
        elif hw_accel == HardwareAccelType.INTEL_QSV:
            cmd += ["-hwaccel", "qsv"]
        elif hw_accel == HardwareAccelType.AMD_AMF:
            cmd += ["-hwaccel", "amf"]

        cmd += ["-i", input_path]

        # 视频编码
        if video_codec:
            if hw_accel == HardwareAccelType.NVIDIA_NVENC and video_codec in ("h264", "libx264"):
                cmd += ["-c:v", "h264_nvenc"]
            elif hw_accel == HardwareAccelType.INTEL_QSV and video_codec in ("h264", "libx264"):
                cmd += ["-c:v", "h264_qsv"]
            elif hw_accel == HardwareAccelType.AMD_AMF and video_codec in ("h264", "libx264"):
                cmd += ["-c:v", "h264_amf"]
            else:
                cmd += ["-c:v", video_codec]

        # 音频编码
        if audio_codec:
            cmd += ["-c:a", audio_codec]
        else:
            cmd += ["-c:a", "aac"]

        # 质量
        cmd += ["-crf", str(crf)]
        cmd += ["-preset", preset]

        # 额外参数
        if extra_args:
            cmd += extra_args

        cmd.append(output_path)
        success, stdout, stderr = self._run(cmd, timeout=600)
        return success, stderr


# ─── 硬件加速检测 ───────────────────────────────────────────────────


def _detect_hw_accel(ffmpeg_path: str = "ffmpeg") -> List[HardwareAccelType]:
    """检测可用的硬件加速器

    通过 ffmpeg -hwaccels 和 -encoders 检测。

    Returns:
        可用的硬件加速类型列表
    """
    available = []

    try:
        # 检测可用 hwaccel
        result = subprocess.run(
            [ffmpeg_path, "-hwaccels"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        hwaccel_output = result.stdout.lower()

        # 检测可用编码器
        result2 = subprocess.run(
            [ffmpeg_path, "-encoders"],
            capture_output=True, text=True, timeout=10,
            creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
        )
        encoder_output = result2.stdout.lower()

        if "cuda" in hwaccel_output or "h264_nvenc" in encoder_output:
            available.append(HardwareAccelType.NVIDIA_NVENC)
        if "qsv" in hwaccel_output or "h264_qsv" in encoder_output:
            available.append(HardwareAccelType.INTEL_QSV)
        if "amf" in hwaccel_output or "h264_amf" in encoder_output:
            available.append(HardwareAccelType.AMD_AMF)

    except Exception as e:
        logger.debug(f"硬件加速检测失败: {e}")

    if not available:
        available.append(HardwareAccelType.NONE)

    return available


# ─── 流信息解析 ─────────────────────────────────────────────────────


def _parse_ffprobe_json(data: Dict[str, Any], file_path: str) -> VideoStreamInfo:
    """将 ffprobe JSON 输出解析为 VideoStreamInfo"""
    info = VideoStreamInfo(file_path=file_path)

    # 格式信息
    fmt = data.get("format", {})
    info.container_format = fmt.get("format_name", "")
    info.duration = float(fmt.get("duration", 0))
    info.file_size = int(fmt.get("size", 0))
    info.has_chapters = bool(data.get("chapters", []))

    # 流信息
    audio_idx = 0
    sub_idx = 0
    for stream in data.get("streams", []):
        codec_type = stream.get("codec_type", "")

        if codec_type == "video":
            info.width = stream.get("width", 0)
            info.height = stream.get("height", 0)
            info.video_codec = stream.get("codec_name", "")
            info.video_bitrate = _parse_int(stream.get("bit_rate"))
            info.pixel_format = stream.get("pix_fmt", "")
            info.display_aspect_ratio = stream.get("display_aspect_ratio", "")

            # 帧率：优先 r_frame_rate
            fr_str = stream.get("r_frame_rate", "0/1")
            try:
                num, den = fr_str.split("/")
                if int(den) > 0:
                    info.frame_rate = round(int(num) / int(den), 2)
            except (ValueError, ZeroDivisionError):
                info.frame_rate = 0.0

        elif codec_type == "audio":
            tags = stream.get("tags", {})
            track = AudioTrack(
                index=stream.get("index", audio_idx),
                codec=stream.get("codec_name", ""),
                language=tags.get("language"),
                channels=stream.get("channels", 2),
                sample_rate=int(stream.get("sample_rate", 0) or 44100),
                bitrate=_parse_int(stream.get("bit_rate")),
                title=tags.get("title"),
                is_default=stream.get("disposition", {}).get("default", 0) == 1,
            )
            info.audio_tracks.append(track)
            audio_idx += 1

        elif codec_type == "subtitle":
            tags = stream.get("tags", {})
            disposition = stream.get("disposition", {})
            track = SubtitleTrack(
                index=stream.get("index", sub_idx),
                codec=stream.get("codec_name", ""),
                language=tags.get("language"),
                title=tags.get("title"),
                is_default=disposition.get("default", 0) == 1,
                is_forced=disposition.get("forced", 0) == 1,
            )
            info.subtitle_tracks.append(track)
            sub_idx += 1

    return info


def _parse_int(value: Any) -> Optional[int]:
    """安全解析整数值"""
    if value is None:
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


# ─── PlayerDecoder ──────────────────────────────────────────────────


class PlayerDecoder:
    """视频解码器

    自动检测并可切换解码后端：FFmpeg > VLC > DirectShow（Windows）

    使用示例:
        decoder = PlayerDecoder()
        info = decoder.get_stream_info("D:/Movies/test.mp4")
        print(f"分辨率: {info.resolution}, 时长: {info.duration}s")

        decoder.extract_thumbnail("D:/Movies/test.mp4", "D:/thumb.jpg")

        decoder.convert("D:/Movies/test.mp4", "D:/Movies/test.mkv",
                        video_codec="libx265", hw_accel=HardwareAccelType.NVIDIA_NVENC)
    """

    # 支持的容器格式
    SUPPORTED_CONTAINERS = {
        ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm",
        ".m4v", ".ts", ".rmvb", ".rm", ".3gp", ".m2ts", ".mts",
        ".vob", ".ogv", ".divx", ".xvid", ".asf", ".f4v",
    }

    # 用于 ffprobe 默认检测的扩展名集合（即使容器不支持也尝试读流信息）
    PROBEABLE_EXTENSIONS = SUPPORTED_CONTAINERS | {
        ".iso", ".bdmv", ".mpls",
    }

    def __init__(
        self,
        ffmpeg_path: Optional[str] = None,
        vlc_path: Optional[str] = None,
    ):
        """初始化播放解码器

        Args:
            ffmpeg_path: FFmpeg 可执行文件路径，为 None 则自动检测
            vlc_path: VLC 可执行文件路径，为 None 则自动检测
        """
        self._ffmpeg_path: Optional[str] = None
        self._vlc_path: Optional[str] = None
        self._primary_decoder: DecoderType = DecoderType.UNKNOWN
        self._available_decoders: List[DecoderType] = []
        self._hw_accels: List[HardwareAccelType] = []
        self._ffmpeg_cmd: Optional[FFmpegCommand] = None

        self._detect_decoders(ffmpeg_path, vlc_path)

    # ─── 解码器检测 ──────────────────────────────────────────────

    def _detect_decoders(self, ffmpeg_path: Optional[str], vlc_path: Optional[str]):
        """检测系统可用的解码器"""
        # FFmpeg
        if ffmpeg_path:
            if os.path.isfile(ffmpeg_path):
                self._ffmpeg_path = ffmpeg_path
        else:
            self._ffmpeg_path = _find_executable("ffmpeg") or _find_executable("ffmpeg.exe")

        if self._ffmpeg_path:
            # 验证 FFmpeg 是否正常工作
            try:
                subprocess.run(
                    [self._ffmpeg_path, "-version"],
                    capture_output=True, timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                    check=True,
                )
                self._available_decoders.append(DecoderType.FFMPEG)
                self._ffmpeg_cmd = FFmpegCommand(self._ffmpeg_path)
                logger.info(f"FFmpeg 已检测: {self._ffmpeg_path}")
            except Exception as e:
                logger.warning(f"FFmpeg 检测到但无法执行: {e}")
                self._ffmpeg_path = None

        # VLC
        if vlc_path:
            if os.path.isfile(vlc_path):
                self._vlc_path = vlc_path
        else:
            self._vlc_path = _find_executable("vlc") or _find_executable("vlc.exe")

        if self._vlc_path:
            try:
                subprocess.run(
                    [self._vlc_path, "--version"],
                    capture_output=True, timeout=10,
                    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
                    check=True,
                )
                self._available_decoders.append(DecoderType.VLC)
                logger.info(f"VLC 已检测: {self._vlc_path}")
            except Exception as e:
                logger.warning(f"VLC 检测到但无法执行: {e}")
                self._vlc_path = None

        # DirectShow (Windows 系统自带，总是可用)
        if sys.platform == "win32":
            self._available_decoders.append(DecoderType.DIRECTSHOW)

        # 选择主解码器
        if DecoderType.FFMPEG in self._available_decoders:
            self._primary_decoder = DecoderType.FFMPEG
        elif DecoderType.VLC in self._available_decoders:
            self._primary_decoder = DecoderType.VLC
        elif DecoderType.DIRECTSHOW in self._available_decoders:
            self._primary_decoder = DecoderType.DIRECTSHOW

        # 检测硬件加速
        if self._ffmpeg_path:
            self._hw_accels = _detect_hw_accel(self._ffmpeg_path)

    # ─── 属性 ────────────────────────────────────────────────────

    @property
    def primary_decoder(self) -> DecoderType:
        """当前主解码器"""
        return self._primary_decoder

    @property
    def available_decoders(self) -> List[DecoderType]:
        """所有可用解码器"""
        return list(self._available_decoders)

    @property
    def hardware_accels(self) -> List[HardwareAccelType]:
        """可用的硬件加速器"""
        return list(self._hw_accels)

    @property
    def ffmpeg_path(self) -> Optional[str]:
        """FFmpeg 路径"""
        return self._ffmpeg_path

    @property
    def vlc_path(self) -> Optional[str]:
        """VLC 路径"""
        return self._vlc_path

    # ─── 流信息 ──────────────────────────────────────────────────

    def get_stream_info(self, file_path: str, force_decoder: Optional[DecoderType] = None) -> Optional[VideoStreamInfo]:
        """获取视频流信息

        Args:
            file_path: 视频文件路径
            force_decoder: 强制使用的解码器（默认自动选择）

        Returns:
            VideoStreamInfo 或 None（解析失败）
        """
        if not os.path.isfile(file_path):
            logger.error(f"文件不存在: {file_path}")
            return None

        decoder = force_decoder or self._primary_decoder

        if decoder == DecoderType.FFMPEG and self._ffmpeg_cmd:
            info = self._probe_with_ffmpeg(file_path)
            if info:
                return info
            logger.warning(f"FFmpeg 探针失败，尝试 VLC: {file_path}")

        if decoder in (DecoderType.VLC, DecoderType.FFMPEG) and self._vlc_path:
            info = self._probe_with_vlc(file_path)
            if info:
                return info
            logger.warning(f"VLC 探针失败: {file_path}")

        # DirectShow 兜底
        if decoder in (DecoderType.DIRECTSHOW, DecoderType.VLC):
            info = self._probe_with_directshow(file_path)
            if info:
                return info

        logger.error(f"所有解码器均无法读取流信息: {file_path}")
        return None

    def _probe_with_ffmpeg(self, file_path: str) -> Optional[VideoStreamInfo]:
        """使用 FFmpeg/ffprobe 获取流信息"""
        import json
        success, output = self._ffmpeg_cmd.probe(file_path)
        if not success or not output:
            return None

        try:
            data = json.loads(output)
            return _parse_ffprobe_json(data, file_path)
        except json.JSONDecodeError as e:
            logger.debug(f"ffprobe JSON 解析失败: {e}")
            return None

    def _probe_with_vlc(self, file_path: str) -> Optional[VideoStreamInfo]:
        """使用 VLC 命令行获取基本信息（有限支持）"""
        try:
            cmd = [
                self._vlc_path,
                "--intf", "dummy",
                "--no-audio",
                "--no-video",
                "--run-time", "2",
                "--play-and-exit",
                "-vv",
                file_path,
                "vlc://quit",
            ]
            proc = subprocess.run(
                cmd,
                capture_output=True, text=True, timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            output = proc.stdout + proc.stderr

            info = VideoStreamInfo(file_path=file_path)

            # 解析分辨率
            res_match = re.search(r'(\d+)x(\d+)', output)
            if res_match:
                info.width = int(res_match.group(1))
                info.height = int(res_match.group(2))

            # 解析时长
            dur_match = re.search(r'duration[:\s]*(\d+)', output, re.IGNORECASE)
            if dur_match:
                info.duration = int(dur_match.group(1)) / 1000.0

            # 解析编码
            codec_match = re.search(r'codec[:\s]*(\w+)', output, re.IGNORECASE)
            if codec_match:
                info.video_codec = codec_match.group(1)

            if info.width > 0 and info.height > 0:
                return info
            return None

        except Exception as e:
            logger.debug(f"VLC 探针异常: {e}")
            return None

    def _probe_with_directshow(self, file_path: str) -> Optional[VideoStreamInfo]:
        """Windows DirectShow 兜底检测（文件基本属性）"""
        info = VideoStreamInfo(file_path=file_path)
        try:
            stat = os.stat(file_path)
            info.file_size = stat.st_size
        except OSError:
            pass

        # DirectShow 只能读取非常有限的信息
        # 尝试使用 PowerShell 获取媒体时长
        if sys.platform == "win32":
            try:
                ps_script = f"""
                $shell = New-Object -ComObject Shell.Application
                $folder = $shell.Namespace((Get-Item '{file_path}').DirectoryName)
                $file = $folder.ParseName((Get-Item '{file_path}').Name)
                $duration = $folder.GetDetailsOf($file, 27)
                $frameHeight = $folder.GetDetailsOf($file, 280)
                $frameWidth = $folder.GetDetailsOf($file, 282)
                Write-Output "$duration|$frameHeight|$frameWidth"
                """
                proc = subprocess.run(
                    ["powershell", "-NoProfile", "-Command", ps_script],
                    capture_output=True, text=True, timeout=15,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                )
                parts = proc.stdout.strip().split("|")
                if len(parts) >= 3:
                    # 时长解析
                    dur_str = parts[0].strip()
                    if dur_str:
                        dur_match = re.search(r'(\d+):(\d+):(\d+)', dur_str)
                        if dur_match:
                            h, m, s = map(int, dur_match.groups())
                            info.duration = h * 3600 + m * 60 + s
                    # 分辨率
                    try:
                        info.height = int(parts[1].strip().rstrip(" pixels")) if parts[1].strip() else 0
                        info.width = int(parts[2].strip().rstrip(" pixels")) if parts[2].strip() else 0
                    except ValueError:
                        pass
                return info
            except Exception as e:
                logger.debug(f"DirectShow 检测失败: {e}")

        return info if info.file_size > 0 else None

    # ─── 缩略图 ──────────────────────────────────────────────────

    def extract_thumbnail(
        self,
        file_path: str,
        output_path: Optional[str] = None,
        time_pos: float = 10.0,
        width: int = 320,
    ) -> Optional[str]:
        """提取视频缩略图

        Args:
            file_path: 视频文件路径
            output_path: 输出图片路径（可选，默认同目录下 .jpg）
            time_pos: 截图时间点（秒）
            width: 缩略图宽度（像素）

        Returns:
            生成的缩略图路径，失败返回 None
        """
        if not os.path.isfile(file_path):
            logger.error(f"文件不存在: {file_path}")
            return None

        if output_path is None:
            stem = Path(file_path).stem
            parent = Path(file_path).parent
            output_path = str(parent / f"{stem}_thumb.jpg")

        if self._ffmpeg_cmd:
            success, err = self._ffmpeg_cmd.thumbnail(
                file_path, output_path, time_pos=time_pos, width=width
            )
            if success and os.path.isfile(output_path):
                logger.info(f"缩略图已生成: {output_path}")
                return output_path
            else:
                logger.warning(f"FFmpeg 缩略图失败: {err}")

        # VLC 备选截图
        if self._vlc_path:
            return self._extract_thumbnail_vlc(file_path, output_path, time_pos)

        logger.error("无可用的解码器生成缩略图")
        return None

    def _extract_thumbnail_vlc(
        self,
        file_path: str,
        output_path: str,
        time_pos: float = 10.0,
    ) -> Optional[str]:
        """使用 VLC 截图"""
        try:
            cmd = [
                self._vlc_path,
                "--intf", "dummy",
                "--start-time", str(time_pos),
                "--stop-time", str(time_pos + 1),
                "--rate", "1.0",
                "--video-filter", "scene",
                "--scene-format", "jpg",
                "--scene-ratio", "1",
                "--scene-path", str(Path(output_path).parent),
                "--scene-prefix", Path(output_path).stem,
                "--run-time", "3",
                "--play-and-exit",
                file_path,
                "vlc://quit",
            ]
            subprocess.run(
                cmd,
                capture_output=True, text=True, timeout=30,
                creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
            )
            if os.path.isfile(output_path):
                return output_path
        except Exception as e:
            logger.debug(f"VLC 缩略图失败: {e}")
        return None

    # ─── 格式转换 ────────────────────────────────────────────────

    def convert(
        self,
        input_path: str,
        output_path: str,
        video_codec: Optional[str] = None,
        audio_codec: Optional[str] = None,
        hw_accel: Optional[HardwareAccelType] = None,
        crf: int = 23,
        preset: str = "medium",
        extra_args: Optional[List[str]] = None,
    ) -> Optional[str]:
        """格式转换

        将视频文件转换为指定格式/编码。

        Args:
            input_path: 输入文件路径
            output_path: 输出文件路径
            video_codec: 视频编码器（如 libx264、libx265、libvpx-vp9）
            audio_codec: 音频编码器（如 aac、libmp3lame、libopus）
            hw_accel: 硬件加速类型（可选）
            crf: 质量参数（0-51，越小质量越好，默认 23）
            preset: 编码速度预设（ultrafast~veryslow）
            extra_args: 额外的 ffmpeg 参数

        Returns:
            转换后的文件路径，失败返回 None
        """
        if not os.path.isfile(input_path):
            logger.error(f"输入文件不存在: {input_path}")
            return None

        if self._ffmpeg_cmd:
            success, err = self._ffmpeg_cmd.convert(
                input_path, output_path,
                video_codec=video_codec,
                audio_codec=audio_codec,
                hw_accel=hw_accel,
                crf=crf,
                preset=preset,
                extra_args=extra_args,
            )
            if success and os.path.isfile(output_path):
                logger.info(f"格式转换完成: {output_path}")
                return output_path
            else:
                logger.error(f"格式转换失败: {err}")
                return None

        logger.error("格式转换需要 FFmpeg，但未检测到 FFmpeg")
        return None

    # ─── 工具方法 ────────────────────────────────────────────────

    def is_supported_container(self, file_path: str) -> bool:
        """判断是否为支持的容器格式"""
        ext = Path(file_path).suffix.lower()
        return ext in self.SUPPORTED_CONTAINERS

    def get_decoder_status(self) -> Dict[str, Any]:
        """获取解码器状态摘要"""
        return {
            "primary": self._primary_decoder.value,
            "available": [d.value for d in self._available_decoders],
            "hardware_accels": [h.value for h in self._hw_accels],
            "ffmpeg_path": self._ffmpeg_path,
            "vlc_path": self._vlc_path,
        }
