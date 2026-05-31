"""
平台加密音乐文件解密器

支持格式：
- 酷狗: KGM, KGMA, VPR
- 酷我: KWM
- QQ音乐: QMC0, QMC3, QMC4, MGG, MFLAC, QMCFLAC, QMCOGG
- 网易云音乐: NCM
- 喜马拉雅: XM
"""

import io
import os
import struct
from pathlib import Path
from typing import Optional


# ============================================================
#  工具函数
# ============================================================

def _read_uint32_le(data: bytes, offset: int = 0) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def _read_uint32_be(data: bytes, offset: int = 0) -> int:
    return struct.unpack_from(">I", data, offset)[0]


# ============================================================
#  KGM / KGMA / VPR（酷狗）
# ============================================================

KGM_HEADER_KEY = bytes([
    0x7C, 0xD5, 0x32, 0xEB, 0x86, 0x02, 0x7F, 0x4B,
    0xA8, 0xAF, 0xA6, 0x8E, 0x0F, 0xFF, 0x99, 0x14,
])

KGM_VPR_KEY = bytes([
    0x05, 0x05, 0x05, 0x05, 0x05, 0x05, 0x05, 0x05,
    0x05, 0x05, 0x05, 0x05, 0x05, 0x05, 0x05, 0x05,
])


def _kgm_mask_v2(data: bytearray, offset: int):
    """KGM v2 解密掩码"""
    key = KGM_VPR_KEY
    for i in range(len(data)):
        data[i] ^= key[(offset + i) & 0x0F]


def _kgm_mask_v4(data: bytearray, offset: int):
    """KGM v4 解密掩码，使用 VPR key 派生"""
    key = KGM_VPR_KEY
    slot_sec = (offset >> 4) & 0x0F
    for i in range(len(data)):
        k = key[((offset + i) >> 4) & 0x0F]
        data[i] ^= k


def decode_kgm(file_path: Path) -> Optional[str]:
    """
    解密酷狗 KGM / KGMA / VPR 文件
    输出为同目录下 .flac 或 .mp3 文件
    """
    suffix = file_path.suffix.lower()
    with open(file_path, "rb") as f:
        header = f.read(0x40)
        if len(header) < 0x40:
            return None

    # 判断加密版本
    if header[0x10:0x20] == KGM_HEADER_KEY:
        offset = 0x20
        mask_fn = _kgm_mask_v2
    elif header[0x1C:0x20] == KGM_HEADER_KEY[:4]:
        # VPR / KGMA
        offset = _read_uint32_le(header, 0x10)
        mask_fn = _kgm_mask_v2
    else:
        offset = _read_uint32_le(header, 0x10)
        mask_fn = _kgm_mask_v4

    # 检测原始格式
    with open(file_path, "rb") as f:
        f.seek(offset)
        magic = bytearray(f.read(16))
    mask_fn(magic, offset)

    if magic[:4] == b"fLaC":
        ext = ".flac"
    elif magic[:3] == b"ID3" or (magic[0] == 0xFF and (magic[1] & 0xE0) == 0xE0):
        ext = ".mp3"
    else:
        ext = ".mp3"  # fallback

    out_path = file_path.with_suffix(ext)

    with open(file_path, "rb") as fin, open(out_path, "wb") as fout:
        fin.seek(offset)
        chunk_size = 1 << 20
        while True:
            chunk = bytearray(fin.read(chunk_size))
            if not chunk:
                break
            mask_fn(chunk, fin.tell() - len(chunk))
            fout.write(chunk)

    return str(out_path)


# ============================================================
#  KWM（酷我）
# ============================================================

def decode_kwm(file_path: Path) -> Optional[str]:
    """解密酷我 KWM 文件"""
    with open(file_path, "rb") as f:
        f.seek(0x18)
        offset = _read_uint32_le(f.read(4))
        if offset == 0:
            return None

    out_path = file_path.with_suffix(".mp3")

    with open(file_path, "rb") as fin, open(out_path, "wb") as fout:
        fin.seek(offset)
        i = 0
        while True:
            b = fin.read(1)
            if not b:
                break
            fout.write(bytes([b[0] ^ (i & 0xFF)]))
            i += 1

    return str(out_path)


# ============================================================
#  QMC0 / QMC3 / QMC4 / MGG / MFLAC / QMCFLAC / QMCOGG（QQ音乐）
# ============================================================

_QMC_STATIC_CIPHER = bytes([
    0x77, 0x48, 0x32, 0x73, 0xDE, 0xF2, 0xC0, 0xC8,
    0x95, 0xEC, 0x30, 0xB2, 0x51, 0xC3, 0xE1, 0xA0,
    0x9E, 0xE6, 0x9D, 0xCF, 0xFA, 0x7F, 0x14, 0xD1,
    0xCE, 0xB8, 0xDC, 0xC3, 0x4A, 0x67, 0x93, 0xD6,
    0x28, 0xC2, 0x91, 0x70, 0xCA, 0x8D, 0xA2, 0xA4,
    0xF0, 0x08, 0x61, 0x90, 0x7E, 0x6F, 0xA2, 0xE0,
    0xEB, 0xAE, 0x3E, 0xB6, 0x67, 0xC7, 0x92, 0xF4,
    0x91, 0xB5, 0xF6, 0x6C, 0x5E, 0x84, 0x40, 0xF7,
    0xF3, 0x1B, 0x02, 0x7F, 0xD5, 0xAB, 0x41, 0x89,
    0x28, 0xF4, 0x25, 0xCC, 0x52, 0x11, 0xAD, 0x43,
    0x68, 0xA6, 0x41, 0x8B, 0x84, 0xB5, 0xFF, 0x2C,
    0x92, 0x4A, 0x26, 0xD8, 0x47, 0x6A, 0x7C, 0x95,
    0x61, 0xCC, 0xE9, 0x97, 0xEE, 0x3D, 0x53, 0xEB,
    0xDA, 0x1D, 0x20, 0x40, 0x42, 0x35, 0x3B, 0x5A,
    0xA0, 0x5F, 0x11, 0x3C, 0xB9, 0xCC, 0x33, 0x00,
    0x6F, 0xE5, 0x49, 0x4D, 0x32, 0x6D, 0x5B, 0xC4,
])


def _qmc_derive_key(seed: bytes) -> bytearray:
    """从文件头 128 字节派生解密密钥"""
    key = bytearray(len(seed))
    for i, b in enumerate(seed):
        key[i] = _QMC_STATIC_CIPHER[b]
    return key


def decode_qmc(file_path: Path) -> Optional[str]:
    """解密 QQ 音乐加密格式（QMC0/3/4, MGG, MFLAC, QMCFLAC, QMCOGG）"""
    with open(file_path, "rb") as f:
        # QMC 文件总是以 "QQMusic Encrypted" 开头，跳过头部
        data = f.read()
        if len(data) < 128:
            return None

    # 搜索音频数据起始位置（跳过加密元数据区）
    offset = 0
    for tag in (b"OggS", b"fLaC", b"ID3", b"\xFF"):
        pos = data.find(tag)
        if 0 < pos < 1024:
            offset = pos
            break
    if offset == 0:
        offset = 128  # fallback

    seed = data[:offset]
    key = _qmc_derive_key(seed)

    # 检测原始格式
    magic = bytearray(data[offset:offset + 16])
    for i in range(len(magic)):
        magic[i] ^= key[(offset + i) % len(key)]

    if magic[:4] == b"fLaC":
        ext = ".flac"
    elif magic[:4] == b"OggS":
        ext = ".ogg"
    elif magic[:3] == b"ID3":
        ext = ".mp3"
    elif (magic[0] == 0xFF and (magic[1] & 0xE0) == 0xE0):
        ext = ".mp3"
    else:
        ext = ".mp3"

    out_path = file_path.with_suffix(ext)
    audio = bytearray(data[offset:])
    for i in range(len(audio)):
        audio[i] ^= key[(offset + i) % len(key)]

    with open(out_path, "wb") as fout:
        fout.write(audio)

    return str(out_path)


# ============================================================
#  NCM（网易云音乐）
# ============================================================

_NCM_AES_KEY = bytes([
    0x68, 0x7A, 0x48, 0x52, 0x41, 0x6D, 0x73, 0x6F,
    0x35, 0x6B, 0x49, 0x6E, 0x62, 0x61, 0x78, 0x57,
])

_NCM_META_KEY = b"#14ljk_!\\]&0U<'("


def decode_ncm(file_path: Path) -> Optional[str]:
    """解密网易云音乐 NCM 文件"""
    try:
        from Crypto.Cipher import AES
    except ImportError:
        raise ImportError("NCM 解密需要 pycryptodome 库，请执行: pip install pycryptodome")

    with open(file_path, "rb") as f:
        header = f.read(10)
        if header[:8] != b"CTENFDAM":
            return None

        # 读取密钥长度
        key_len = _read_uint32_le(f.read(4))

        # 读取加密的 RC4 密钥
        key_data = bytearray(f.read(key_len))
        for i in range(len(key_data)):
            key_data[i] ^= 0x64

        # AES-128-ECB 解密得到真正的 RC4 密钥
        cipher = AES.new(_NCM_AES_KEY, AES.MODE_ECB)
        rc4_key = bytearray(cipher.decrypt(bytes(key_data)))
        rc4_key = rc4_key[:rc4_key.find(b'\x00') if b'\x00' in rc4_key else len(rc4_key)]
        # 去除非 ASCII 字符
        rc4_key = bytearray(b for b in rc4_key if 32 <= b < 127)

        # RC4 解密准备
        S = list(range(256))
        j = 0
        for i in range(256):
            j = (j + S[i] + rc4_key[i % len(rc4_key)]) & 0xFF
            S[i], S[j] = S[j], S[i]

        # 跳过元数据
        metadata_len = _read_uint32_le(f.read(4))
        f.read(metadata_len)  # skip metadata

        # 跳过封面图
        f.read(5)  # skip CRC
        image_len = _read_uint32_le(f.read(4))
        f.read(image_len)  # skip cover image

        # 读取加密音频数据
        audio = bytearray(f.read())

    # RC4 解密
    i = 0
    j = 0
    for idx in range(len(audio)):
        i = (i + 1) & 0xFF
        j = (j + S[i]) & 0xFF
        S[i], S[j] = S[j], S[i]
        audio[idx] ^= S[(S[i] + S[j]) & 0xFF]

    # 检测格式
    if audio[:4] == b"fLaC":
        ext = ".flac"
    elif audio[:3] == b"ID3":
        ext = ".mp3"
    else:
        ext = ".mp3"

    out_path = file_path.with_suffix(ext)
    with open(out_path, "wb") as fout:
        fout.write(audio)

    return str(out_path)


# ============================================================
#  XM（喜马拉雅）
# ============================================================

def decode_xm(file_path: Path) -> Optional[str]:
    """解密喜马拉雅 XM 文件"""
    with open(file_path, "rb") as f:
        data = f.read()

    if len(data) < 1024:
        return None

    header_len = _read_uint32_be(data, 0)
    audio = bytearray(data[header_len:])

    # 简单固定字节异或
    for i in range(len(audio)):
        audio[i] ^= 0xFF

    out_path = file_path.with_suffix(".mp3")
    with open(out_path, "wb") as fout:
        fout.write(audio)

    return str(out_path)


# ============================================================
#  统一解密入口
# ============================================================

DECODER_MAP = {
    ".kgm": decode_kgm,
    ".kgma": decode_kgm,
    ".vpr": decode_kgm,
    ".kwm": decode_kwm,
    ".qmc0": decode_qmc,
    ".qmc3": decode_qmc,
    ".qmc4": decode_qmc,
    ".mgg": decode_qmc,
    ".mflac": decode_qmc,
    ".qmcflac": decode_qmc,
    ".qmcogg": decode_qmc,
    ".ncm": decode_ncm,
    ".xm": decode_xm,
}

# 支持解密的后缀列表
SUPPORTED_DECRYPT_SUFFIXES = tuple(DECODER_MAP.keys())


def decrypt_file(file_path: str | Path) -> Optional[str]:
    """
    自动识别格式并解密，返回解密后的文件路径。
    如果文件格式不支持解密或无加密特征，返回 None。
    解密输出与原文件同目录，自动检测原始格式（FLAC/MP3/OGG）命名。
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    decoder = DECODER_MAP.get(suffix)
    if decoder is None:
        return None

    return decoder(path)


def is_encrypted(file_path: str | Path) -> bool:
    """判断文件是否为支持的加密格式"""
    return Path(file_path).suffix.lower() in SUPPORTED_DECRYPT_SUFFIXES
