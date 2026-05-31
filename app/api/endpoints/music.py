# app/api/endpoints/music.py
# 音乐相关 API 端点

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.schemas.types import MediaType
from app.core.context import MediaInfo
from app.chain.music import MusicChain
from app.modules.decrypt import auto_decrypt, is_encrypted
from app.log import logger

router = APIRouter()

# 标准音频格式 + 可解密格式
SUPPORTED_SUFFIXES = (
    '.mp3', '.flac', '.wav', '.ogg', '.m4a', '.aac',
    '.kgm', '.kgma', '.vpr', '.kwm',
    '.qmc0', '.qmc3', '.qmc4', '.mgg', '.mflac', '.qmcflac', '.qmcogg',
    '.ncm', '.xm',
)


@router.get("/scrape", summary="刮削音乐元数据")
async def scrape_music(
    title: str = Query(..., description="音乐标题（专辑名或曲目名）"),
    artist: Optional[str] = Query(None, description="艺术家/乐队名"),
    album: Optional[str] = Query(None, description="专辑名"),
    year: Optional[int] = Query(None, description="发行年份"),
) -> dict:
    """刮削音乐元数据"""
    media_info = MediaInfo(
        type=MediaType.MUSIC,
        title=title,
        artist=artist,
        album_name=album or title,
        year=str(year) if year else None,
        release_year=year,
    )
    result = await MusicChain().scrape(media_info)
    if not result:
        raise HTTPException(status_code=404, detail="未找到匹配的音乐元数据")
    return {"success": True, "data": result.__dict__}


@router.post("/recognize", summary="音频文件识别")
async def recognize_music(
    file_path: str = Query(..., description="音频文件绝对路径"),
) -> dict:
    """通过音频指纹识别音乐（支持加密格式自动解密）"""
    from pathlib import Path
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="音频文件不存在")
    if path.suffix.lower() not in SUPPORTED_SUFFIXES:
        raise HTTPException(status_code=400, detail="不支持的音频格式")

    # 自动解密加密格式
    real_path = Path(auto_decrypt(file_path))
    if is_encrypted(file_path):
        logger.info(f"已解密: {file_path} -> {real_path}")

    result = await MusicChain().recognize(real_path)
    if not result:
        raise HTTPException(status_code=404, detail="音频识别失败，未匹配到音乐信息")
    return {"success": True, "data": result, "decrypted_path": str(real_path) if str(real_path) != file_path else None}


@router.post("/tag", summary="写入音频标签")
async def write_audio_tags(
    file_path: str = Query(..., description="音频文件绝对路径"),
    title: str = Query(..., description="曲目标题"),
    artist: Optional[str] = Query(None, description="艺术家"),
    album: Optional[str] = Query(None, description="专辑名"),
    year: Optional[int] = Query(None, description="发行年份"),
) -> dict:
    """将音乐元数据写入音频文件标签（支持加密格式自动解密）"""
    from pathlib import Path
    path = Path(file_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="音频文件不存在")

    real_path = Path(auto_decrypt(file_path))

    media_info = MediaInfo(
        type=MediaType.MUSIC,
        title=title,
        artist=artist or "",
        album_name=album,
        release_year=year,
    )
    success = await MusicChain().write_tags(real_path, media_info)
    if not success:
        raise HTTPException(status_code=500, detail="音频标签写入失败")
    return {"success": True, "message": "音频标签写入成功", "decrypted_path": str(real_path) if str(real_path) != file_path else None}


@router.get("/search", summary="搜索音乐")
async def search_music(
    query: str = Query(..., description="搜索关键词（专辑名/艺术家）"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
) -> dict:
    """搜索音乐（MusicBrainz）"""
    results = await MusicChain().search(query, page=page, size=size)
    return {"success": True, "query": query, "page": page, "size": size, "results": results}


@router.get("/album/{album_id}", summary="获取专辑详情")
async def get_album(album_id: str) -> dict:
    """获取专辑详情（MusicBrainz Release Group ID）"""
    album_info = await MusicChain().get_album(album_id)
    if not album_info:
        raise HTTPException(status_code=404, detail="专辑不存在")
    return {"success": True, "data": album_info}


@router.get("/artist/{artist_id}", summary="获取艺术家详情")
async def get_artist(artist_id: str) -> dict:
    """获取艺术家详情（MusicBrainz Artist ID）"""
    artist_info = await MusicChain().get_artist(artist_id)
    if not artist_info:
        raise HTTPException(status_code=404, detail="艺术家不存在")
    return {"success": True, "data": artist_info}


@router.post("/batch/tag", summary="批量写入音频标签")
async def batch_write_tags(
    files: List[dict],
) -> dict:
    """批量写入音频标签（支持加密格式自动解密）。
    请求体格式: [{"file_path": "/path/to/file.kgm", "title": "...", "artist": "...", ...}, ...]
    """
    from pathlib import Path
    chain = MusicChain()
    results = []
    for item in files:
        path = Path(item["file_path"])
        if not path.exists():
            results.append({"file": item["file_path"], "success": False, "error": "文件不存在"})
            continue
        real_path = Path(auto_decrypt(str(path)))
        media_info = MediaInfo(
            type=MediaType.MUSIC,
            title=item.get("title", real_path.stem),
            artist=item.get("artist", ""),
            album_name=item.get("album"),
            release_year=item.get("year"),
        )
        success = await chain.write_tags(real_path, media_info)
        results.append({
            "file": item["file_path"],
            "success": success,
            "decrypted_path": str(real_path) if str(real_path) != str(path) else None,
        })
    return {"success": True, "results": results}