"""短剧搜索与查询工具"""

import json
from typing import Optional, Type

from pydantic import BaseModel, Field

from app.agent.tools.base import MoviePilotTool
from app.chain.shortdrama import ShortDramaChain
from app.log import logger


class SearchShortDramaInput(BaseModel):
    """搜索短剧的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    keyword: str = Field(..., description="搜索关键词")
    platform: Optional[str] = Field(None, description="平台筛选: douyin/kuaishou/weishi/xiaohongshu 等")
    page: Optional[int] = Field(1, description="页码")
    size: Optional[int] = Field(20, description="每页数量")


class SearchShortDramaTool(MoviePilotTool):
    name: str = "search_short_drama"
    description: str = "搜索短剧信息。支持多平台（抖音/快手/微视/小红书等）短剧搜索，返回作品列表。"
    args_schema: Type[BaseModel] = SearchShortDramaInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        keyword = kwargs.get("keyword", "")
        platform = kwargs.get("platform", "")
        msg = f"搜索短剧: {keyword}"
        if platform:
            msg += f" [{platform}]"
        return msg

    async def run(self, keyword: str, platform: Optional[str] = None,
                  page: int = 1, size: int = 20, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, keyword={keyword}, platform={platform}")
        try:
            chain = ShortDramaChain()
            results = await chain.search(query=keyword, platform=platform, page=page, size=size)
            if results:
                total = len(results)
                limited = results[:30]
                result_json = json.dumps(limited, ensure_ascii=False, indent=2)
                if total > 30:
                    return f"搜索到 {total} 条结果，显示前 30 条:\n{result_json}"
                return result_json
            return f"未找到与 '{keyword}' 相关的短剧"
        except Exception as e:
            logger.error(f"搜索短剧失败: {e}", exc_info=True)
            return f"搜索短剧失败: {str(e)}"


class TrendingShortDramasInput(BaseModel):
    """获取热门短剧的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    platform: str = Field(..., description="平台: douyin/kuaishou/weishi/xiaohongshu")
    limit: Optional[int] = Field(20, description="返回数量上限")


class TrendingShortDramasTool(MoviePilotTool):
    name: str = "get_trending_short_dramas"
    description: str = "获取指定平台的热门/趋势短剧列表。"
    args_schema: Type[BaseModel] = TrendingShortDramasInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        platform = kwargs.get("platform", "")
        return f"获取热门短剧: {platform}"

    async def run(self, platform: str, limit: int = 20, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, platform={platform}, limit={limit}")
        try:
            chain = ShortDramaChain()
            results = await chain.get_trending(platform=platform, limit=limit)
            if results:
                return json.dumps(results, ensure_ascii=False, indent=2)
            return f"未获取到 {platform} 的热门短剧数据"
        except Exception as e:
            logger.error(f"获取热门短剧失败: {e}", exc_info=True)
            return f"获取热门短剧失败: {str(e)}"


class DramaDetailInput(BaseModel):
    """获取短剧详情的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    title: str = Field(..., description="短剧标题")


class DramaDetailTool(MoviePilotTool):
    name: str = "get_drama_detail"
    description: str = "获取指定短剧的详细信息，包括简介、创作者、平台链接等。"
    args_schema: Type[BaseModel] = DramaDetailInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        title = kwargs.get("title", "")
        return f"获取短剧详情: {title}"

    async def run(self, title: str, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, title={title}")
        try:
            chain = ShortDramaChain()
            results = await chain.search(query=title, size=1)
            if results:
                return json.dumps(results[0], ensure_ascii=False, indent=2)
            return f"未找到短剧 '{title}' 的详细信息"
        except Exception as e:
            logger.error(f"获取短剧详情失败: {e}", exc_info=True)
            return f"获取短剧详情失败: {str(e)}"


class CreatorDramasInput(BaseModel):
    """获取创作者作品的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    creator: str = Field(..., description="创作者名称或 ID")
    platform: Optional[str] = Field(None, description="平台: douyin/kuaishou/weishi/xiaohongshu")
    page: Optional[int] = Field(1, description="页码")
    size: Optional[int] = Field(20, description="每页数量")


class CreatorDramasTool(MoviePilotTool):
    name: str = "get_creator_dramas"
    description: str = "获取指定创作者的所有短剧作品列表。"
    args_schema: Type[BaseModel] = CreatorDramasInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        creator = kwargs.get("creator", "")
        return f"获取创作者作品: {creator}"

    async def run(self, creator: str, platform: Optional[str] = None,
                  page: int = 1, size: int = 20, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, creator={creator}, platform={platform}")
        try:
            chain = ShortDramaChain()
            results = await chain.get_creator_works(
                creator_id=creator, platform=platform, page=page, size=size
            )
            if results:
                total = len(results)
                limited = results[:30]
                result_json = json.dumps(limited, ensure_ascii=False, indent=2)
                if total > 30:
                    return f"共 {total} 部作品，显示前 30 部:\n{result_json}"
                return result_json
            return f"未找到创作者 '{creator}' 的作品"
        except Exception as e:
            logger.error(f"获取创作者作品失败: {e}", exc_info=True)
            return f"获取创作者作品失败: {str(e)}"
