# app/api/endpoints/anime.py
# 动漫相关 API 端点

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Query
from app.schemas.types import MediaType
from app.core.context import MediaInfo
from app.chain.anime import AnimeChain
from app.log import logger

router = APIRouter()


@router.get("/scrape", summary="刮削动漫元数据")
async def scrape_anime(
    title: str = Query(..., description="动漫标题"),
    year: Optional[int] = Query(None, description="播出年份"),
) -> dict:
    """刮削动漫元数据（Bangumi）"""
    media_info = MediaInfo(
        type=MediaType.ANIME,
        title=title,
        year=str(year) if year else None,
    )
    result = await AnimeChain().scrape(media_info)
    if not result:
        raise HTTPException(status_code=404, detail="未找到匹配的动漫元数据")
    return {"success": True, "data": result.__dict__}


@router.get("/scrape/{source}/{source_id}", summary="通过数据源ID刮削动漫")
async def scrape_anime_by_id(source: str, source_id: str) -> dict:
    """通过 Bangumi Subject ID 直接刮削"""
    result = await AnimeChain().scrape_by_id(source, source_id)
    if not result:
        raise HTTPException(status_code=404, detail=f"未找到 source={source}, id={source_id} 的动漫")
    return {"success": True, "data": result.__dict__}


@router.get("/search", summary="搜索动漫")
async def search_anime(
    query: str = Query(..., description="搜索关键词"),
    page: int = Query(1, ge=1, description="页码"),
    size: int = Query(20, ge=1, le=100, description="每页数量"),
) -> dict:
    """搜索动漫（Bangumi）"""
    results = await AnimeChain().search(query, page=page, size=size)
    return {"success": True, "query": query, "page": page, "size": size, "results": results}


@router.get("/calendar", summary="动漫开播日历")
async def get_anime_calendar(
    year: Optional[int] = Query(None, description="年份"),
    season: Optional[str] = Query(None, description="季节: spring/summer/autumn/winter"),
) -> dict:
    """获取动漫开播日历"""
    results = await AnimeChain().get_calendar(year=year, season=season)
    return {"success": True, "data": results}


@router.get("/seasonal", summary="季番列表")
async def get_seasonal_anime(
    year: int = Query(..., description="年份"),
    season: str = Query(..., description="季节: spring/summer/autumn/winter"),
    limit: int = Query(50, ge=1, le=200, description="返回数量"),
) -> dict:
    """获取指定年份/季节的季番列表"""
    results = await AnimeChain().get_seasonal(year, season, limit=limit)
    return {"success": True, "year": year, "season": season, "data": results}


@router.get("/{anime_id}/episodes", summary="获取剧集列表")
async def get_episodes(anime_id: int) -> dict:
    """获取动漫的剧集列表"""
    results = await AnimeChain().get_episodes(anime_id)
    return {"success": True, "anime_id": anime_id, "data": results}


@router.get("/episodes/{episode_id}", summary="获取单集详情")
async def get_episode_detail(episode_id: int) -> dict:
    """获取单集详细信息"""
    result = await AnimeChain().get_episode_detail(episode_id)
    if not result:
        raise HTTPException(status_code=404, detail="剧集不存在")
    return {"success": True, "data": result}


@router.get("/genres", summary="获取动漫分类列表")
async def get_genres() -> dict:
    """获取所有动漫分类"""
    results = await AnimeChain().get_genres()
    return {"success": True, "data": results}


@router.get("/ranking", summary="动漫排行榜")
async def get_anime_ranking(
    rank_type: str = Query("all", description="排行类型: all/tv/movie/ova"),
    limit: int = Query(20, ge=1, le=100, description="返回数量"),
) -> dict:
    """获取动漫排行榜"""
    results = await AnimeChain().get_ranking(rank_type=rank_type, limit=limit)
    return {"success": True, "rank_type": rank_type, "data": results}


@router.get("/stats/year", summary="年度统计")
async def get_year_stats(year: int = Query(..., description="统计年份")) -> dict:
    """获取某年份动漫统计"""
    chain = AnimeChain()
    seasons_order = ["spring", "summer", "autumn", "winter"]
    seasons_data = []
    total = 0

    for season in seasons_order:
        try:
            items = await chain.get_seasonal(year, season, limit=50)
        except Exception as e:
            logger.error(f"获取季番列表失败 year={year} season={season}: {e}")
            items = []

        count = len(items)
        total += count
        seasons_data.append({
            "season": season,
            "count": count,
            "items": [
                {
                    "id": item.get("id"),
                    "title": item.get("title") or item.get("name", ""),
                    "rating": item.get("rating") or item.get("score", ""),
                    "date": item.get("date") or item.get("air_date", ""),
                }
                for item in items
            ],
        })

    return {"success": True, "year": year, "seasons": seasons_data, "total": total}


@router.get("/stats/genre", summary="分类统计")
async def get_genre_stats() -> dict:
    """获取各分类动漫统计"""
    chain = AnimeChain()

    try:
        genres = await chain.get_genres()
    except Exception as e:
        logger.error(f"获取分类列表失败: {e}")
        return {"success": True, "genres": [], "total": 0}

    if not genres:
        return {"success": True, "genres": [], "total": 0}

    # 取前10个主要分类
    top_genres = genres[:10]
    genre_stats = []
    total = 0

    for g in top_genres:
        genre_name = g.get("name") or g.get("title", "")
        try:
            items = await chain.search(query=genre_name, page=1, size=50)
        except Exception as e:
            logger.error(f"搜索分类 {genre_name} 失败: {e}")
            items = []

        count = len(items)
        total += count
        genre_stats.append({"genre": genre_name, "count": count})

    return {"success": True, "genres": genre_stats, "total": total}