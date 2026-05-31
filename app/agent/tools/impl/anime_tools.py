"""动漫搜索与查询工具"""

import json
from typing import Optional, Type

from pydantic import BaseModel, Field

from app.agent.tools.base import MoviePilotTool
from app.chain.anime import AnimeChain
from app.log import logger


class SearchAnimeInput(BaseModel):
    """搜索动漫工具的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    keyword: str = Field(..., description="搜索关键词")
    page: Optional[int] = Field(1, description="页码")
    size: Optional[int] = Field(20, description="每页数量")


class SearchAnimeTool(MoviePilotTool):
    name: str = "search_anime"
    description: str = "搜索动漫信息。通过 Bangumi 数据源搜索动漫作品，返回作品列表。"
    args_schema: Type[BaseModel] = SearchAnimeInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        keyword = kwargs.get("keyword", "")
        return f"搜索动漫: {keyword}"

    async def run(self, keyword: str, page: int = 1, size: int = 20, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, keyword={keyword}")
        try:
            chain = AnimeChain()
            results = await chain.search(query=keyword, page=page, size=size)
            if results:
                total = len(results)
                limited = results[:30]
                result_json = json.dumps(limited, ensure_ascii=False, indent=2)
                if total > 30:
                    return f"搜索到 {total} 条结果，显示前 30 条:\n{result_json}"
                return result_json
            return f"未找到与 '{keyword}' 相关的动漫"
        except Exception as e:
            logger.error(f"搜索动漫失败: {e}", exc_info=True)
            return f"搜索动漫失败: {str(e)}"


class AnimeCalendarInput(BaseModel):
    """获取动漫开播日历的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    year: Optional[int] = Field(None, description="年份")
    season: Optional[str] = Field(None, description="季度: winter/spring/summer/fall")


class AnimeCalendarTool(MoviePilotTool):
    name: str = "get_anime_calendar"
    description: str = "获取动漫开播日历（Bangumi 每日放送），可指定年份和季度。"
    args_schema: Type[BaseModel] = AnimeCalendarInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        year = kwargs.get("year", "")
        season = kwargs.get("season", "")
        msg = "获取动漫开播日历"
        if year:
            msg += f" ({year})"
        if season:
            msg += f" [{season}]"
        return msg

    async def run(self, year: Optional[int] = None, season: Optional[str] = None, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, year={year}, season={season}")
        try:
            chain = AnimeChain()
            results = await chain.get_calendar(year=year, season=season)
            if results:
                return json.dumps(results, ensure_ascii=False, indent=2)
            return "暂无开播日历数据"
        except Exception as e:
            logger.error(f"获取动漫日历失败: {e}", exc_info=True)
            return f"获取动漫日历失败: {str(e)}"


class AnimeDetailInput(BaseModel):
    """获取动漫详情的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    title: str = Field(..., description="动漫标题")


class AnimeDetailTool(MoviePilotTool):
    name: str = "get_anime_detail"
    description: str = "获取指定动漫的详细信息，包括简介、评分、剧集列表等。"
    args_schema: Type[BaseModel] = AnimeDetailInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        title = kwargs.get("title", "")
        return f"获取动漫详情: {title}"

    async def run(self, title: str, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, title={title}")
        try:
            chain = AnimeChain()
            results = await chain.search(query=title, size=1)
            if results:
                return json.dumps(results[0], ensure_ascii=False, indent=2)
            return f"未找到动漫 '{title}' 的详细信息"
        except Exception as e:
            logger.error(f"获取动漫详情失败: {e}", exc_info=True)
            return f"获取动漫详情失败: {str(e)}"


class SeasonAnimeInput(BaseModel):
    """获取季番列表的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    year: int = Field(..., description="年份，如 2026")
    season: str = Field(..., description="季度: winter/spring/summer/fall")
    limit: Optional[int] = Field(50, description="返回数量上限")


class SeasonAnimeTool(MoviePilotTool):
    name: str = "get_season_anime"
    description: str = "获取指定年份和季度的新番列表。"
    args_schema: Type[BaseModel] = SeasonAnimeInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        year = kwargs.get("year", "")
        season = kwargs.get("season", "")
        return f"获取季番列表: {year} {season}"

    async def run(self, year: int, season: str, limit: int = 50, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, year={year}, season={season}")
        try:
            chain = AnimeChain()
            results = await chain.get_seasonal(year=year, season=season, limit=limit)
            if results:
                total = len(results)
                limited = results[:limit]
                result_json = json.dumps(limited, ensure_ascii=False, indent=2)
                if total > limit:
                    return f"共 {total} 部，显示前 {limit} 部:\n{result_json}"
                return result_json
            return f"未找到 {year} {season} 的新番数据"
        except Exception as e:
            logger.error(f"获取季番列表失败: {e}", exc_info=True)
            return f"获取季番列表失败: {str(e)}"
