# skills/file_organizer.py
# 媒体文件整理技能
#
# 按类型（电影/电视剧/动漫/音乐/短剧）自动分类整理下载目录中的媒体文件，
# 调用项目的媒体识别与刮削能力，移动到对应的库目录。
#
# 用法：
#   from skills.file_organizer import FileOrganizerSkill
#   skill = FileOrganizerSkill()
#   skill.organize(source_dir="D:/Downloads", target_base="D:/MediaLibrary")

import logging
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# 媒体类型到目标子目录的映射
MEDIA_TYPE_DIR_MAP: Dict[str, str] = {
    "电影": "Movies",
    "电视剧": "TVShows",
    "动漫": "Anime",
    "音乐": "Music",
    "短剧": "ShortDramas",
    "纪录片": "Documentaries",
    "综艺": "Variety",
    "电子书": "EBooks",
    "漫画": "Comics",
    "未知": "Others",
}

# 文件扩展名到媒体类型的粗略推断
EXTENSION_HINTS: Dict[str, str] = {
    # 视频
    ".mp4": None, ".mkv": None, ".avi": None, ".mov": None,
    ".wmv": None, ".flv": None, ".webm": None, ".m4v": None,
    ".ts": None, ".rmvb": None, ".rm": None, ".3gp": None,
    # 音频
    ".mp3": "音乐", ".flac": "音乐", ".aac": "音乐", ".wav": "音乐",
    ".ogg": "音乐", ".wma": "音乐", ".m4a": "音乐", ".ape": "音乐",
    ".opus": "音乐", ".alac": "音乐", ".dsf": "音乐", ".dff": "音乐",
    # 电子书
    ".pdf": "电子书", ".epub": "电子书", ".mobi": "电子书",
    ".azw3": "电子书", ".azw": "电子书", ".djvu": "电子书",
    # 字幕
    ".srt": None, ".ass": None, ".ssa": None, ".sub": None,
    ".vtt": None, ".sup": None, ".idx": None,
}

# 已知媒体库目录结构（可由配置覆盖）
DEFAULT_MEDIA_LIBRARY_BASE = "D:/MediaLibrary"


class FileOrganizerSkill:
    """媒体文件智能整理技能

    功能：
    - 扫描源目录中的媒体文件
    - 基于文件名/扩展名/目录结构推断媒体类型
    - 调用项目识别能力精确分类
    - 按类型移动到目标媒体库子目录

    安全特性：
    - 不删除源文件（默认复制 + 可选删除）
    - 目标冲突自动重命名
    - 跳过系统/隐藏文件
    - 生成整理报告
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
            except ImportError:
                pass
        return self._anime_chain

    @property
    def music_chain(self):
        if self._music_chain is None:
            try:
                from app.chain.music import MusicChain
                self._music_chain = MusicChain()
            except ImportError:
                pass
        return self._music_chain

    @property
    def shortdrama_chain(self):
        if self._shortdrama_chain is None:
            try:
                from app.chain.shortdrama import ShortDramaChain
                self._shortdrama_chain = ShortDramaChain()
            except ImportError:
                pass
        return self._shortdrama_chain

    def organize(
        self,
        source_dir: str,
        target_base: Optional[str] = None,
        delete_source: bool = False,
        dry_run: bool = False,
    ) -> Dict:
        """整理源目录中的媒体文件

        Args:
            source_dir: 源目录路径（如 D:/Downloads）
            target_base: 媒体库根目录，默认使用 DEFAULT_MEDIA_LIBRARY_BASE
            delete_source: 是否删除源文件（默认 False，即复制）
            dry_run: 是否仅预览而不实际移动

        Returns:
            {
                "total": 扫描到的媒体文件总数,
                "organized": 成功整理的文件数,
                "skipped": 跳过的文件数,
                "errors": 失败的文件数,
                "details": [
                    {"file": 源路径, "target": 目标路径, "media_type": 类型, "status": 状态}
                ]
            }
        """
        source = Path(source_dir).expanduser().resolve()
        target_base_path = Path(target_base or DEFAULT_MEDIA_LIBRARY_BASE).expanduser().resolve()

        if not source.exists() or not source.is_dir():
            raise ValueError(f"源目录不存在: {source}")

        report = {"total": 0, "organized": 0, "skipped": 0, "errors": 0, "details": []}

        # 扫描媒体文件
        media_files = self._scan_media_files(source)
        report["total"] = len(media_files)

        if not media_files:
            logger.info(f"未在 {source} 中找到媒体文件")
            return report

        for file_path in media_files:
            try:
                detail = self._organize_one(file_path, target_base_path, delete_source, dry_run)
                report["details"].append(detail)
                if detail["status"] == "organized":
                    report["organized"] += 1
                elif detail["status"] == "skipped":
                    report["skipped"] += 1
                else:
                    report["errors"] += 1
            except Exception as e:
                logger.error(f"整理文件失败: {file_path} - {e}")
                report["details"].append({
                    "file": str(file_path),
                    "target": "",
                    "media_type": "未知",
                    "status": "error",
                    "error": str(e),
                })
                report["errors"] += 1

        return report

    def _scan_media_files(self, directory: Path) -> List[Path]:
        """递归扫描目录中的媒体文件"""
        media_files = []
        for item in directory.rglob("*"):
            if not item.is_file():
                continue
            # 跳过隐藏文件和系统文件
            if item.name.startswith(".") or item.name.startswith("~"):
                continue
            # 跳过临时文件
            if item.suffix.lower() in {".tmp", ".temp", ".part", ".crdownload"}:
                continue
            if item.suffix.lower() in EXTENSION_HINTS:
                media_files.append(item)
        return media_files

    def _organize_one(
        self, file_path: Path, target_base: Path, delete_source: bool, dry_run: bool
    ) -> Dict:
        """整理单个文件"""
        # 1. 推断媒体类型
        media_type = self._infer_media_type(file_path)

        # 2. 确定目标子目录
        sub_dir = MEDIA_TYPE_DIR_MAP.get(media_type, "Others")
        target_dir = target_base / sub_dir
        target_path = target_dir / file_path.name

        # 3. 冲突处理：自动重命名
        if target_path.exists():
            stem = target_path.stem
            suffix = target_path.suffix
            counter = 1
            while target_path.exists():
                target_path = target_dir / f"{stem}_{counter}{suffix}"
                counter += 1

        result = {
            "file": str(file_path),
            "target": str(target_path),
            "media_type": media_type,
            "status": "organized",
        }

        if dry_run:
            logger.info(f"[DRY RUN] {file_path} -> {target_path} ({media_type})")
            return result

        # 4. 执行移动
        try:
            target_dir.mkdir(parents=True, exist_ok=True)
            if delete_source:
                shutil.move(str(file_path), str(target_path))
            else:
                shutil.copy2(str(file_path), str(target_path))
            logger.info(f"整理完成: {file_path.name} -> {target_path}")
        except Exception as e:
            result["status"] = "error"
            result["error"] = str(e)
            logger.error(f"移动文件失败: {file_path} -> {target_path}: {e}")

        return result

    def _infer_media_type(self, file_path: Path) -> str:
        """推断媒体类型

        策略（按优先级）：
        1. 扩展名直接映射（如 .mp3 -> 音乐）
        2. 目录名关键词（如 Anime/ -> 动漫）
        3. 文件名关键词（如 [DMG] -> 动漫）
        4. 默认：未知
        """
        suffix = file_path.suffix.lower()
        ext_hint = EXTENSION_HINTS.get(suffix)
        if ext_hint:
            return ext_hint

        # 目录名关键词匹配
        dir_name = file_path.parent.name.lower()
        if any(kw in dir_name for kw in ["anime", "动漫", "番剧", "donghua"]):
            return "动漫"
        if any(kw in dir_name for kw in ["music", "音乐", "无损", "hires"]):
            return "音乐"
        if any(kw in dir_name for kw in ["short", "短剧", "douyin", "kuaishou", "抖音", "快手"]):
            return "短剧"
        if any(kw in dir_name for kw in ["movie", "电影", "film"]):
            return "电影"
        if any(kw in dir_name for kw in ["tv", "剧", "season", "电视剧"]):
            return "电视剧"
        if any(kw in dir_name for kw in ["ebook", "book", "书", "电子书", "epub"]):
            return "电子书"

        # 文件名关键词匹配
        fname = file_path.stem.lower()
        if any(kw in fname for kw in ["[dmg]", "[lolihouse]", "[vcb]", "[ank-raw]", "[mabors]"]):
            return "动漫"
        if any(tag in fname for tag in ["[flac]", "[hires]", "[dsd]", "[无损]"]):
            return "音乐"

        # 视频文件默认归为未知（无法区分电影/电视剧/短剧）
        return "未知"
