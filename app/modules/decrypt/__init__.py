"""
音频解密模块

支持解密酷狗/QQ音乐/网易云/酷我/喜马拉雅等平台的加密音乐文件。
解密后生成标准格式（FLAC/MP3/OGG）文件于原目录。
"""

from typing import Optional, Tuple, Union

from app.modules import _ModuleBase
from app.modules.decrypt.decoders import decrypt_file, is_encrypted, SUPPORTED_DECRYPT_SUFFIXES
from app.log import logger


class DecryptModule(_ModuleBase):
    """音频解密模块"""

    def init_module(self) -> None:
        logger.info(f"解密模块已就绪，支持格式: {', '.join(SUPPORTED_DECRYPT_SUFFIXES)}")

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    @staticmethod
    def get_name() -> str:
        return "音频解密"

    @staticmethod
    def get_type():
        from app.schemas.types import ModuleType
        return ModuleType.Other

    def stop(self) -> None:
        pass

    def test(self) -> Optional[Tuple[bool, str]]:
        return True, ""


def auto_decrypt(file_path: str) -> str:
    """
    如果文件为加密格式则自动解密，返回最终可用的文件路径。
    非加密文件直接返回原路径。
    """
    if not is_encrypted(file_path):
        return file_path

    logger.info(f"检测到加密音乐文件，开始解密: {file_path}")
    result = decrypt_file(file_path)
    if result:
        logger.info(f"解密成功: {file_path} -> {result}")
        return result
    else:
        logger.warning(f"解密失败: {file_path}")
        return file_path
