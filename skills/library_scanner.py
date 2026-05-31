# skills/library_scanner.py
# 媒体库扫描技能
#
# 扫描媒体库目录，建立索引，检测新增/删除/变更的文件，生成媒体库状态报告。
#
# 用法：
#   from skills.library_scanner import LibraryScannerSkill
#   skill = LibraryScannerSkill()
#   report = skill.scan("D:/MediaLibrary")
#   diff = skill.diff(baseline_report)

import hashlib
import json
import logging
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Set
from datetime import datetime

logger = logging.getLogger(__name__)

# 支持的媒体文件扩展名
MEDIA_EXTENSIONS: Set[str] = {
    # 视频
    ".mp4", ".mkv", ".avi", ".mov", ".wmv", ".flv", ".webm", ".m4v",
    ".ts", ".rmvb", ".rm", ".3gp", ".iso", ".bdmv",
    # 音频
    ".mp3", ".flac", ".aac", ".wav", ".ogg", ".wma", ".m4a", ".ape",
    ".opus", ".alac", ".dsf", ".dff",
    # 电子书
    ".pdf", ".epub", ".mobi", ".azw3", ".azw", ".djvu",
    # 字幕
    ".srt", ".ass", ".ssa", ".sub", ".vtt",
}

# 图片扩展名（海报/封面）
IMAGE_EXTENSIONS: Set[str] = {
    ".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff",
}

# NFO 元数据文件
META_EXTENSIONS: Set[str] = {
    ".nfo", ".json", ".xml",
}


class LibraryScannerSkill:
    """媒体库扫描技能

    功能：
    - 递归扫描媒体库目录
    - 记录文件路径、大小、修改时间、哈希值（可选）
    - 按媒体类型分类统计
    - 生成索引 JSON
    - 与基线快照对比，检测变更

    性能考虑：
    - 大目录可选择跳过哈希计算
    - 支持增量扫描（仅检查 mtime 变化的文件）
    """

    def __init__(self):
        self._current_scan: Dict[str, Any] = {}

    def scan(
        self,
        base_dir: str,
        recursive: bool = True,
        compute_hash: bool = False,
        hash_algorithm: str = "md5",
        baseline_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """扫描媒体库目录并生成索引

        Args:
            base_dir: 媒体库根目录
            recursive: 是否递归扫描子目录
            compute_hash: 是否计算文件哈希（大文件较慢）
            hash_algorithm: 哈希算法（md5/sha1/sha256）
            baseline_path: 基线快照 JSON 路径，提供后会在结果中包含 diff

        Returns:
            {
                "timestamp": 扫描时间,
                "base_dir": 扫描根目录,
                "statistics": {
                    "total_files": 文件总数,
                    "total_size": 总大小（字节）,
                    "by_type": {"电影": 12, "动漫": 5, ...},
                    "by_extension": {".mp4": 100, ...}
                },
                "files": [{"path": ..., "size": ..., "mtime": ..., "hash": ...}],
                "diff": {  # 仅当 baseline_path 提供时
                    "added": [...],
                    "removed": [...],
                    "modified": [...]
                }
            }
        """
        base = Path(base_dir).expanduser().resolve()
        if not base.exists() or not base.is_dir():
            raise ValueError(f"媒体库目录不存在: {base_dir}")

        start_time = time.monotonic()

        # 扫描文件
        all_files = []
        type_stats: Dict[str, int] = {}
        ext_stats: Dict[str, int] = {}
        total_size = 0

        for item in self._walk(base, recursive):
            if not item.is_file():
                continue
            if item.name.startswith(".") or item.name.startswith("~"):
                continue

            suffix = item.suffix.lower()
            if suffix not in MEDIA_EXTENSIONS and suffix not in IMAGE_EXTENSIONS and suffix not in META_EXTENSIONS:
                continue

            stat = item.stat()
            file_info = {
                "path": str(item),
                "relative_path": str(item.relative_to(base)),
                "size": stat.st_size,
                "mtime": int(stat.st_mtime),
                "extension": suffix,
                "media_type": self._infer_media_type(item),
            }

            if compute_hash and suffix in MEDIA_EXTENSIONS:
                try:
                    file_info["hash"] = self._hash_file(item, hash_algorithm)
                except Exception as e:
                    logger.warning(f"哈希计算失败: {item} - {e}")
                    file_info["hash"] = ""

            all_files.append(file_info)
            total_size += stat.st_size

            # 统计
            mt = file_info["media_type"]
            type_stats[mt] = type_stats.get(mt, 0) + 1
            ext_stats[suffix] = ext_stats.get(suffix, 0) + 1

        elapsed = time.monotonic() - start_time

        report = {
            "timestamp": datetime.now().isoformat(),
            "base_dir": str(base),
            "scan_duration_seconds": round(elapsed, 2),
            "statistics": {
                "total_files": len(all_files),
                "total_size": total_size,
                "total_size_human": self._format_size(total_size),
                "by_type": type_stats,
                "by_extension": ext_stats,
            },
            "files": all_files,
        }

        # 基线对比
        if baseline_path:
            try:
                baseline = self._load_baseline(baseline_path)
                if baseline:
                    report["diff"] = self._compute_diff(baseline.get("files", []), all_files)
            except Exception as e:
                logger.warning(f"基线对比失败: {e}")

        self._current_scan = report
        return report

    def diff(self, baseline: Dict[str, Any]) -> Dict[str, Any]:
        """与基线快照对比

        Args:
            baseline: 之前的扫描报告（scan() 的输出）

        Returns:
            {
                "added": 新增文件列表,
                "removed": 已删除文件列表,
                "modified": 已修改文件列表（大小或 mtime 变化）
            }
        """
        current_files = self._current_scan.get("files", [])
        if not current_files:
            raise RuntimeError("未执行扫描，请先调用 scan()")

        baseline_files = baseline.get("files", [])
        return self._compute_diff(baseline_files, current_files)

    def save_baseline(self, output_path: str) -> str:
        """保存当前扫描结果为基线快照

        Args:
            output_path: 输出 JSON 文件路径

        Returns:
            保存的文件路径
        """
        if not self._current_scan:
            raise RuntimeError("未执行扫描，请先调用 scan()")

        out = Path(output_path).expanduser().resolve()
        out.parent.mkdir(parents=True, exist_ok=True)

        # 移除 files 列表中的冗余字段以减小体积（保留 path/size/mtime 用于 diff）
        compact_files = []
        for f in self._current_scan.get("files", []):
            compact_files.append({
                "path": f["path"],
                "size": f["size"],
                "mtime": f["mtime"],
                "media_type": f["media_type"],
            })

        output = dict(self._current_scan)
        output["files"] = compact_files

        with open(out, "w", encoding="utf-8") as f:
            json.dump(output, f, ensure_ascii=False, indent=2)

        logger.info(f"基线快照已保存: {out}")
        return str(out)

    def _walk(self, base: Path, recursive: bool):
        """遍历目录"""
        if recursive:
            yield from base.rglob("*")
        else:
            yield from base.iterdir()

    def _infer_media_type(self, file_path: Path) -> str:
        """根据目录名推断媒体类型"""
        parts = file_path.parent.parts
        for part in parts:
            p = part.lower()
            if p in {"movies", "电影", "films"}:
                return "电影"
            if p in {"tvshows", "tv", "电视剧", "剧集"}:
                return "电视剧"
            if p in {"anime", "动漫", "番剧", "donghua"}:
                return "动漫"
            if p in {"music", "音乐", "无损"}:
                return "音乐"
            if p in {"shortdramas", "短剧"}:
                return "短剧"
            if p in {"documentaries", "纪录片"}:
                return "纪录片"
            if p in {"variety", "综艺"}:
                return "综艺"
            if p in {"ebooks", "电子书", "books"}:
                return "电子书"
            if p in {"comics", "漫画"}:
                return "漫画"

        suffix = file_path.suffix.lower()
        if suffix in {".mp3", ".flac", ".aac", ".wav", ".ogg", ".wma", ".m4a", ".ape", ".opus", ".alac", ".dsf", ".dff"}:
            return "音乐"
        if suffix in {".epub", ".mobi", ".azw3", ".azw"}:
            return "电子书"

        return "未知"

    def _hash_file(self, file_path: Path, algorithm: str) -> str:
        """计算文件哈希"""
        h = hashlib.new(algorithm)
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """格式化文件大小"""
        for unit in ["B", "KB", "MB", "GB", "TB"]:
            if size_bytes < 1024:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024
        return f"{size_bytes:.1f} PB"

    @staticmethod
    def _load_baseline(path: str) -> Optional[Dict[str, Any]]:
        """加载基线快照"""
        p = Path(path).expanduser().resolve()
        if not p.exists():
            logger.warning(f"基线文件不存在: {path}")
            return None
        with open(p, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _compute_diff(
        baseline_files: List[Dict],
        current_files: List[Dict],
    ) -> Dict[str, List]:
        """对比两组文件列表"""
        baseline_map: Dict[str, Dict] = {f["path"]: f for f in baseline_files}
        current_map: Dict[str, Dict] = {f["path"]: f for f in current_files}

        added = []
        removed = []
        modified = []

        # 新增 / 修改
        for path, curr in current_map.items():
            if path not in baseline_map:
                added.append(curr)
            else:
                prev = baseline_map[path]
                if curr["size"] != prev["size"] or curr["mtime"] != prev["mtime"]:
                    modified.append({
                        "path": path,
                        "previous_size": prev["size"],
                        "current_size": curr["size"],
                        "previous_mtime": prev["mtime"],
                        "current_mtime": curr["mtime"],
                    })

        # 删除
        for path in baseline_map:
            if path not in current_map:
                removed.append(baseline_map[path])

        return {
            "added": added,
            "removed": removed,
            "modified": modified,
            "summary": {
                "added_count": len(added),
                "removed_count": len(removed),
                "modified_count": len(modified),
            },
        }
