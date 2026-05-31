"""音乐搜索与识别工具"""

import json
from pathlib import Path
from typing import Optional, Type

from pydantic import BaseModel, Field

from app.agent.tools.base import MoviePilotTool
from app.chain.music import MusicChain
from app.log import logger


class SearchMusicInput(BaseModel):
    """搜索音乐工具的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    keyword: str = Field(..., description="搜索关键词（歌名、专辑名或艺术家名）")
    page: Optional[int] = Field(1, description="页码")
    size: Optional[int] = Field(20, description="每页数量")


class SearchMusicTool(MoviePilotTool):
    name: str = "search_music"
    description: str = "搜索音乐信息。通过 MusicBrainz 数据源搜索音乐作品、专辑和艺术家。"
    args_schema: Type[BaseModel] = SearchMusicInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        keyword = kwargs.get("keyword", "")
        return f"搜索音乐: {keyword}"

    async def run(self, keyword: str, page: int = 1, size: int = 20, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, keyword={keyword}")
        try:
            chain = MusicChain()
            results = await chain.search(query=keyword, page=page, size=size)
            if results:
                total = len(results)
                limited = results[:30]
                result_json = json.dumps(limited, ensure_ascii=False, indent=2)
                if total > 30:
                    return f"搜索到 {total} 条结果，显示前 30 条:\n{result_json}"
                return result_json
            return f"未找到与 '{keyword}' 相关的音乐"
        except Exception as e:
            logger.error(f"搜索音乐失败: {e}", exc_info=True)
            return f"搜索音乐失败: {str(e)}"


class IdentifyAudioInput(BaseModel):
    """音频指纹识别的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    file_path: str = Field(..., description="音频文件的绝对路径")


class IdentifyAudioTool(MoviePilotTool):
    name: str = "identify_audio"
    description: str = "通过音频指纹识别未知音乐文件。支持 AudD 音频识别服务，可识别歌曲名、艺术家、专辑等信息。"
    args_schema: Type[BaseModel] = IdentifyAudioInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        file_path = kwargs.get("file_path", "")
        return f"识别音频文件: {Path(file_path).name if file_path else ''}"

    async def run(self, file_path: str, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, file_path={file_path}")
        try:
            chain = MusicChain()
            result = await chain.recognize(file_path=Path(file_path))
            if result:
                return json.dumps(result, ensure_ascii=False, indent=2)
            return f"无法识别音频文件: {file_path}"
        except Exception as e:
            logger.error(f"音频识别失败: {e}", exc_info=True)
            return f"音频识别失败: {str(e)}"


class SearchAlbumInput(BaseModel):
    """搜索专辑的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    album_name: str = Field(..., description="专辑名称")


class SearchAlbumTool(MoviePilotTool):
    name: str = "search_album"
    description: str = "搜索音乐专辑信息。通过 MusicBrainz 获取专辑详情，包括曲目列表、发行年份、封面等。"
    args_schema: Type[BaseModel] = SearchAlbumInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        album_name = kwargs.get("album_name", "")
        return f"搜索专辑: {album_name}"

    async def run(self, album_name: str, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, album_name={album_name}")
        try:
            chain = MusicChain()
            results = await chain.search(query=f'release:"{album_name}"', size=10)
            if results:
                # 尝试获取专辑详情（取第一个结果的 ID）
                first_id = results[0].get("id")
                if first_id:
                    detail = await chain.get_album(album_id=first_id)
                    if detail:
                        return json.dumps(detail, ensure_ascii=False, indent=2)
                return json.dumps(results[:5], ensure_ascii=False, indent=2)
            return f"未找到专辑 '{album_name}' 的信息"
        except Exception as e:
            logger.error(f"搜索专辑失败: {e}", exc_info=True)
            return f"搜索专辑失败: {str(e)}"


class SearchArtistInput(BaseModel):
    """搜索艺术家的输入参数"""
    explanation: Optional[str] = Field(None, description="使用此工具的原因说明")
    artist_name: str = Field(..., description="艺术家名称")


class SearchArtistTool(MoviePilotTool):
    name: str = "search_artist"
    description: str = "搜索音乐艺术家信息。通过 MusicBrainz 获取艺术家详情、作品列表等。"
    args_schema: Type[BaseModel] = SearchArtistInput

    def get_tool_message(self, **kwargs) -> Optional[str]:
        artist_name = kwargs.get("artist_name", "")
        return f"搜索艺术家: {artist_name}"

    async def run(self, artist_name: str, **kwargs) -> str:
        logger.info(f"执行工具: {self.name}, artist_name={artist_name}")
        try:
            chain = MusicChain()
            results = await chain.search(query=f'artist:"{artist_name}"', size=10)
            if results:
                # 提取艺术家 ID 并获取详情
                for r in results[:5]:
                    artist_id = r.get("artist_id") or r.get("artist-credit", [{}])[0].get("artist", {}).get("id")
                    if artist_id:
                        detail = await chain.get_artist(artist_id=artist_id)
                        if detail:
                            return json.dumps(detail, ensure_ascii=False, indent=2)
                return json.dumps(results[:5], ensure_ascii=False, indent=2)
            return f"未找到艺术家 '{artist_name}' 的信息"
        except Exception as e:
            logger.error(f"搜索艺术家失败: {e}", exc_info=True)
            return f"搜索艺术家失败: {str(e)}"
