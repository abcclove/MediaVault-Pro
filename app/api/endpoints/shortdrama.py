# app/api/endpoints/shortdrama.py
# 短剧相关 API 端点

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.schemas.types import MediaType
from app.core.context import MediaInfo
from app.chain.shortdrama import ShortDramaChain
from app.log import logger

router = APIRouter()


@router.get("/scrape", summary="刮削短剧元数据")
async def scrape_short_drama(
    title: str = Query(..., description="短剧标题"),
    platform: Optional[str] = Query(None, description="平台: douyin/kuaishou/weishi"),
    creator: Optional[str] = Query(None, description="创作者/作者名"),
) -> dict:
    """刮削短剧元数据（多平台）"""
    media_info = MediaInfo(
        type=MediaType.SHORT_DRAMA,
        title=title,
        artist=creator or "",
    )
    # 通过 platform 推断来源
    if platform:
        media_info.external_source = platform
    result = await ShortDramaChain().scrape(media_info)
    if not result:
        raise HTTPException(status_code=404, detail="未找到匹配的短剧元数据")
    return {"success": True, "data": result.__dict__}


@router.get("/scrape/url", summary="通过URL刮削短剧")
async def scrape_short_drama_by_url(
    url: str = Query(..., description="短剧播放链接"),
) -> dict:
    """通过短剧链接提取元数据"""
    # 从 URL 推断平台
    url_lower = url.lower()
    if "douyin.com" in url_lower:
        platform = "douyin"
    elif "kuaishou.com" in url_lower:
        platform = "kuaishou"
    elif "weishi.qq.com" in url_lower:
        platform = "weishi"
    else:
        raise HTTPException(status_code=400, detail="不支持的短剧平台，请提供 抖音/快手/微视 链接")
    
    media_info = MediaInfo(
        type=MediaType.SHORT_DRAMA,
        title="",
        external_source=platform,
    )
    result = await ShortDramaChain().scrape(media_info)
    if not result:
        raise HTTPException(status_code=404, detail="短剧刮削失败")
    return {"success": True, "data": result.__dict__}


@router.get("/search", summary="搜索短剧")
async def search_short_drama(
    query: str = Query(..., description="搜索关键词"),
    platform: Optional[str] = Query(None, description="限定平台: douyin/kuaishou/weishi"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
) -> dict:
    """搜索短剧"""
    results = await ShortDramaChain().search(query, platform=platform, page=page, size=size)
    return {"success": True, "query": query, "platform": platform, "page": page, "size": size, "results": results}


@router.get("/platforms", summary="获取支持的平台列表")
async def get_platforms() -> dict:
    """获取所有支持的短剧平台"""
    results = await ShortDramaChain().get_supported_platforms()
    return {"success": True, "data": results}


@router.get("/trending/{platform}", summary="获取平台热门短剧")
async def get_platform_trending(
    platform: str,
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
) -> dict:
    """获取指定平台的热门短剧"""
    results = await ShortDramaChain().get_trending(platform, limit=limit)
    return {"success": True, "platform": platform, "data": results}


@router.get("/creator/{creator_id}", summary="获取创作者详情")
async def get_creator(
    creator_id: str,
    platform: Optional[str] = Query(None, description="平台"),
) -> dict:
    """获取创作者详细信息"""
    result = await ShortDramaChain().get_creator(creator_id, platform=platform)
    if not result:
        raise HTTPException(status_code=404, detail="创作者不存在")
    return {"success": True, "data": result}


@router.get("/creator/{creator_id}/works", summary="获取创作者作品列表")
async def get_creator_works(
    creator_id: str,
    platform: Optional[str] = Query(None, description="平台"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
) -> dict:
    """获取创作者的作品列表"""
    results = await ShortDramaChain().get_creator_works(creator_id, platform=platform, page=page, size=size)
    return {"success": True, "creator_id": creator_id, "page": page, "size": size, "results": results}


@router.post("/batch/scrape", summary="批量刮削短剧")
async def batch_scrape_short_drama(
    titles: List[str],
    platform: Optional[str] = Query(None, description="平台"),
) -> dict:
    """批量刮削短剧"""
    chain = ShortDramaChain()
    media_infos = [
        MediaInfo(type=MediaType.SHORT_DRAMA, title=t, external_source=platform or "")
        for t in titles
    ]
    results = await chain.scrape_batch(media_infos)
    return {
        "success": True,
        "total": len(results),
        "results": [r.__dict__ if r else None for r in results],
    }


@router.get("/stats/platform", summary="平台统计")
async def get_platform_stats(platform: Optional[str] = Query(None, description="指定平台")) -> dict:
    """获取平台统计信息"""
    chain = ShortDramaChain()

    try:
        all_platforms = await chain.get_supported_platforms()
    except Exception as e:
        logger.error(f"获取平台列表失败: {e}")
        return {"success": True, "platforms": [], "total": 0}

    if not all_platforms:
        return {"success": True, "platforms": [], "total": 0}

    # 指定平台时过滤
    if platform:
        all_platforms = [p for p in all_platforms if p.get("id") == platform]
        if not all_platforms:
            return {"success": True, "platforms": [], "total": 0, "message": f"未找到平台: {platform}"}

    platform_stats = []
    total = 0

    for p in all_platforms:
        pid = p.get("id", "")
        pname = p.get("name", "")
        try:
            items = await chain.get_trending(pid, limit=30)
        except Exception as e:
            logger.error(f"获取平台 {pid} 热门短剧失败: {e}")
            items = []

        count = len(items)
        total += count
        platform_stats.append({"platform": pid, "name": pname, "count": count})

    return {"success": True, "platforms": platform_stats, "total": total}


@router.get("/stats/creator", summary="创作者统计")
async def get_creator_stats(platform: Optional[str] = Query(None, description="指定平台")) -> dict:
    """获取创作者统计信息"""
    chain = ShortDramaChain()

    try:
        all_platforms = await chain.get_supported_platforms()
    except Exception as e:
        logger.error(f"获取平台列表失败: {e}")
        return {"success": True, "creators": [], "total": 0}

    if not all_platforms:
        return {"success": True, "creators": [], "total": 0}

    # 指定平台时过滤
    if platform:
        all_platforms = [p for p in all_platforms if p.get("id") == platform]

    # 按 creator 聚合统计
    creator_map: dict = {}

    for p in all_platforms:
        pid = p.get("id", "")
        try:
            items = await chain.search(query="", platform=pid, page=1, size=30)
        except Exception as e:
            logger.error(f"搜索平台 {pid} 创作者失败: {e}")
            items = []

        for item in items:
            creator = item.get("creator") or item.get("author") or {}
            if isinstance(creator, dict):
                cid = creator.get("id") or creator.get("name", "unknown")
                cname = creator.get("name", cid)
            elif isinstance(creator, str):
                cid = creator
                cname = creator
            else:
                continue

            key = (cid, pid)
            if key not in creator_map:
                creator_map[key] = {
                    "creator_id": cid,
                    "name": cname,
                    "platform": pid,
                    "works_count": 0,
                }
            creator_map[key]["works_count"] += 1

    creators = list(creator_map.values())
    total = len(creators)

    return {"success": True, "creators": creators, "total": total}


@router.get("/download", summary="下载短剧")
async def download_short_drama(
    url: str = Query(..., description="短剧播放链接"),
) -> dict:
    """下载短剧视频文件"""
    result = await ShortDramaChain().download(url)
    if not result:
        raise HTTPException(status_code=500, detail="短剧下载失败")
    return {"success": True, "data": result}