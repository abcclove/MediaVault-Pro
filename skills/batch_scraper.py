# skills/batch_scraper.py
# 批量刮削技能
#
# 对指定目录下的所有媒体文件执行批量刮削，支持按媒体类型过滤，输出刮削报告。
#
# 用法：
#   from skills.batch_scraper import BatchScraperSkill
#   skill = BatchScraperSkill()
#   report = await skill.scrape_directory("D:/MediaLibrary/Music", media_type="音乐")
#   report = await skill.scrape_directory("D:/MediaLibrary/Anime", media_type="动漫")

import asyncio
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime

logger = logging.getLogger(__name__)

# 媒体类型 -> 文件扩展名过滤
MEDIA_TYPE_EXTENSIONS: Dict[str, List[str]] = {
    "动漫": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts", ".rmvb"],
    "音乐": [".mp3", ".flac", ".aac", ".wav", ".ogg", ".wma", ".m4a", ".ape", ".opus", ".alac", ".dsf", ".dff"],
    "短剧": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts"],
    "电影": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts", ".rmvb", ".iso", ".bdmv"],
    "电视剧": [".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v", ".ts", ".rmvb"],
}


class BatchScraperSkill:
    """批量刮削技能

    功能：
    - 扫描指定目录中的媒体文件
    - 按媒体类型过滤文件
    - 调用对应链的刮削能力获取元数据
    - 生成刮削报告（JSON 格式）
    """

    def __init__(self):
        self._anime_chain = None
        self._music_chain = None
        self._shortdrama_chain = None

    @property
    def anime_chain(self):
        if self._anime_chain is None:
            try:
                from app.chain.anime import AnimeChain
                self._anime_chain = AnimeChain()
            except ImportError as e:
                logger.warning(f"AnimeChain 加载失败: {e}")
        return self._anime_chain

    @property
    def music_chain(self):
        if self._music_chain is None:
            try:
                from app.chain.music import MusicChain
                self._music_chain = MusicChain()
            except ImportError as e:
                logger.warning(f"MusicChain 加载失败: {e}")
        return self._music_chain

    @property
    def shortdrama_chain(self):
        if self._shortdrama_chain is None:
            try:
                from app.chain.shortdrama import ShortDramaChain
                self._shortdrama_chain = ShortDramaChain()
            except ImportError as e:
                logger.warning(f"ShortDramaChain 加载失败: {e}")
        return self._shortdrama_chain

    async def scrape_directory(
        self,
        directory: str,
        media_type: str,
        recursive: bool = True,
    ) -> Dict[str, Any]:
        """批量刮削目录中的媒体文件

        Args:
            directory: 目标目录路径
            media_type: 媒体类型（电影/电视剧/动漫/音乐/短剧）
            recursive: 是否递归扫描子目录

        Returns:
            {
                "timestamp": 执行时间,
                "directory": 扫描目录,
                "media_type": 媒体类型,
                "total_files": 扫描到的文件总数,
                "success_count": 刮削成功数,
                "fail_count": 刮削失败数,
                "results": [
                    {"file": 文件路径, "title": 标题, "artist": 艺术家, "year": 年份, "status": "success/fail", "error": 错误信息}
                ]
            }
        """
        dir_path = Path(directory).expanduser().resolve()
        if not dir_path.exists() or not dir_path.is_dir():
            raise ValueError(f"目录不存在: {directory}")

        # 收集文件
        extensions = set(MEDIA_TYPE_EXTENSIONS.get(media_type, []))
        if not extensions:
            raise ValueError(f"不支持的媒体类型: {media_type}")

        files = self._collect_files(dir_path, extensions, recursive)

        report = {
            "timestamp": datetime.now().isoformat(),
            "directory": str(dir_path),
            "media_type": media_type,
            "total_files": len(files),
            "success_count": 0,
            "fail_count": 0,
            "results": [],
        }

        if not files:
            logger.info(f"未在 {directory} 中找到 {media_type} 类型文件")
            return report

        # 获取对应链
        chain = self._get_chain(media_type)
        if chain is None:
            logger.warning(f"未找到 {media_type} 的刮削链，仅记录文件名")
            for f in files:
                report["results"].append({
                    "file": str(f),
                    "title": f.stem,
                    "artist": "",
                    "year": None,
                    "status": "fail",
                    "error": f"无可用刮削链: {media_type}",
                })
            report["fail_count"] = len(files)
            return report

        # 逐文件刮削
        from app.core.context import MediaInfo

        for file_path in files:
            try:
                info = MediaInfo(
                    title=file_path.stem,
                    file_source=str(file_path),
                )
                result = await self._scrape_one(chain, info, media_type)

                if result:
                    report["success_count"] += 1
                    report["results"].append({
                        "file": str(file_path),
                        "title": result.title or file_path.stem,
                        "artist": getattr(result, "artist", ""),
                        "year": getattr(result, "year", None),
                        "album": getattr(result, "album_name", ""),
                        "status": "success",
                    })
                else:
                    report["fail_count"] += 1
                    report["results"].append({
                        "file": str(file_path),
                        "title": file_path.stem,
                        "artist": "",
                        "year": None,
                        "status": "fail",
                        "error": "未匹配到元数据",
                    })
            except Exception as e:
                logger.error(f"刮削失败: {file_path} - {e}")
                report["fail_count"] += 1
                report["results"].append({
                    "file": str(file_path),
                    "title": file_path.stem,
                    "artist": "",
                    "year": None,
                    "status": "fail",
                    "error": str(e),
                })

        return report

    async def scrape_files(
        self,
        file_paths: List[str],
        media_type: str,
    ) -> Dict[str, Any]:
        """批量刮削指定文件列表

        Args:
            file_paths: 文件路径列表
            media_type: 媒体类型

        Returns:
            与 scrape_directory 相同格式的报告
        """
        dir_path = Path(file_paths[0]).parent if file_paths else Path(".")
        files = [Path(p).expanduser().resolve() for p in file_paths]

        report = {
            "timestamp": datetime.now().isoformat(),
            "directory": str(dir_path),
            "media_type": media_type,
            "total_files": len(files),
            "success_count": 0,
            "fail_count": 0,
            "results": [],
        }

        chain = self._get_chain(media_type)
        if chain is None:
            for f in files:
                report["results"].append({
                    "file": str(f),
                    "title": f.stem,
                    "artist": "",
                    "year": None,
                    "status": "fail",
                    "error": f"无可用刮削链: {media_type}",
                })
            report["fail_count"] = len(files)
            return report

        from app.core.context import MediaInfo

        for file_path in files:
            try:
                info = MediaInfo(
                    title=file_path.stem,
                    file_source=str(file_path),
                )
                result = await self._scrape_one(chain, info, media_type)

                if result:
                    report["success_count"] += 1
                    report["results"].append({
                        "file": str(file_path),
                        "title": result.title or file_path.stem,
                        "artist": getattr(result, "artist", ""),
                        "year": getattr(result, "year", None),
                        "status": "success",
                    })
                else:
                    report["fail_count"] += 1
                    report["results"].append({
                        "file": str(file_path),
                        "title": file_path.stem,
                        "artist": "",
                        "year": None,
                        "status": "fail",
                        "error": "未匹配到元数据",
                    })
            except Exception as e:
                logger.error(f"刮削失败: {file_path} - {e}")
                report["fail_count"] += 1
                report["results"].append({
                    "file": str(file_path),
                    "title": file_path.stem,
                    "artist": "",
                    "year": None,
                    "status": "fail",
                    "error": str(e),
                })

        return report

    def _collect_files(self, dir_path: Path, extensions: set, recursive: bool) -> List[Path]:
        """收集目录中的媒体文件"""
        files = []
        iterator = dir_path.rglob("*") if recursive else dir_path.glob("*")
        for item in iterator:
            if not item.is_file():
                continue
            if item.name.startswith(".") or item.name.startswith("~"):
                continue
            if item.suffix.lower() in extensions:
                files.append(item)
        return sorted(files)

    def _get_chain(self, media_type: str):
        """根据媒体类型返回对应链"""
        chain_map = {
            "动漫": self.anime_chain,
            "音乐": self.music_chain,
            "短剧": self.shortdrama_chain,
        }
        return chain_map.get(media_type)

    async def _scrape_one(self, chain, info, media_type: str) -> Optional[Any]:
        """对单个文件执行刮削"""
        if media_type == "动漫":
            return await chain.scrape(info)
        elif media_type == "音乐":
            # MusicChain.scrape 接受 MediaInfo 并返回带元数据的 MediaInfo
            return await chain.scrape(info)
        elif media_type == "短剧":
            return await chain.scrape(info)
        return None
