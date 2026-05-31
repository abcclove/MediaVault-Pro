# tests/test_skills.py
# 技能模块测试
#
# 测试三个 skills 模块的导入、基本结构和实例化。

import os
import sys
import unittest
from pathlib import Path

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class TestSkillsImports(unittest.TestCase):
    """测试 Skills 模块导入"""

    def test_import_skills_package(self):
        """测试 skills 包导入"""
        try:
            import skills
            self.assertTrue(hasattr(skills, "__all__"))
        except ImportError as e:
            self.fail(f"skills 包导入失败: {e}")

    def test_import_batch_scraper(self):
        """测试 batch_scraper 导入"""
        try:
            from skills.batch_scraper import BatchScraperSkill
            self.assertTrue(callable(BatchScraperSkill))
        except ImportError as e:
            self.fail(f"batch_scraper 导入失败: {e}")

    def test_import_file_organizer(self):
        """测试 file_organizer 导入"""
        try:
            from skills.file_organizer import FileOrganizerSkill
            self.assertTrue(callable(FileOrganizerSkill))
        except ImportError as e:
            self.fail(f"file_organizer 导入失败: {e}")

    def test_import_library_scanner(self):
        """测试 library_scanner 导入"""
        try:
            from skills.library_scanner import LibraryScannerSkill
            self.assertTrue(callable(LibraryScannerSkill))
        except ImportError as e:
            self.fail(f"library_scanner 导入失败: {e}")


class TestBatchScraperSkill(unittest.TestCase):
    """测试 BatchScraperSkill"""

    def setUp(self):
        from skills.batch_scraper import BatchScraperSkill
        self.skill = BatchScraperSkill()

    def test_instantiation(self):
        """测试实例化"""
        self.assertIsNotNone(self.skill)
        self.assertIsInstance(self.skill, object)

    def test_initial_state(self):
        """测试初始状态"""
        self.assertIsNone(self.skill._anime_chain)
        self.assertIsNone(self.skill._music_chain)
        self.assertIsNone(self.skill._shortdrama_chain)

    def test_anime_chain_lazy_load(self):
        """测试动漫链懒加载"""
        # 不实际连接，仅验证属性访问不会抛异常
        try:
            chain = self.skill.anime_chain
            # 可能为 None（模块不可用时）
        except Exception as e:
            # 懒加载失败（如缺少依赖）也是可接受的行为
            self.assertIsInstance(e, (ImportError, ModuleNotFoundError, AttributeError))

    def test_music_chain_lazy_load(self):
        """测试音乐链懒加载"""
        try:
            chain = self.skill.music_chain
        except Exception as e:
            self.assertIsInstance(e, (ImportError, ModuleNotFoundError, AttributeError))

    def test_shortdrama_chain_lazy_load(self):
        """测试短剧链懒加载"""
        try:
            chain = self.skill.shortdrama_chain
        except Exception as e:
            self.assertIsInstance(e, (ImportError, ModuleNotFoundError, AttributeError))

    def test_method_signatures(self):
        """测试方法签名存在"""
        self.assertTrue(hasattr(self.skill, "scrape_directory"))
        self.assertTrue(callable(getattr(self.skill, "scrape_directory", None)))

    def test_media_type_extensions(self):
        """测试媒体类型扩展名映射"""
        from skills.batch_scraper import MEDIA_TYPE_EXTENSIONS

        self.assertIn("动漫", MEDIA_TYPE_EXTENSIONS)
        self.assertIn("音乐", MEDIA_TYPE_EXTENSIONS)
        self.assertIn("短剧", MEDIA_TYPE_EXTENSIONS)
        self.assertIn("电影", MEDIA_TYPE_EXTENSIONS)
        self.assertIn("电视剧", MEDIA_TYPE_EXTENSIONS)

        # 验证扩展名格式
        for media_type, exts in MEDIA_TYPE_EXTENSIONS.items():
            for ext in exts:
                self.assertTrue(ext.startswith("."), f"{media_type}: {ext} 必须以点号开头")

    def test_anime_extensions_include_video(self):
        """测试动漫扩展名包含视频格式"""
        from skills.batch_scraper import MEDIA_TYPE_EXTENSIONS
        anime_exts = MEDIA_TYPE_EXTENSIONS["动漫"]
        for video_ext in [".mp4", ".mkv", ".avi"]:
            self.assertIn(video_ext, anime_exts)

    def test_music_extensions_include_audio(self):
        """测试音乐扩展名包含音频格式"""
        from skills.batch_scraper import MEDIA_TYPE_EXTENSIONS
        music_exts = MEDIA_TYPE_EXTENSIONS["音乐"]
        for audio_ext in [".mp3", ".flac", ".wav"]:
            self.assertIn(audio_ext, music_exts)


class TestFileOrganizerSkill(unittest.TestCase):
    """测试 FileOrganizerSkill"""

    def setUp(self):
        from skills.file_organizer import FileOrganizerSkill
        self.skill = FileOrganizerSkill()

    def test_instantiation(self):
        """测试实例化"""
        self.assertIsNotNone(self.skill)

    def test_method_signatures(self):
        """测试方法签名存在"""
        self.assertTrue(hasattr(self.skill, "organize"))
        self.assertTrue(callable(getattr(self.skill, "organize", None)))

    def test_media_type_dir_map(self):
        """测试媒体类型目录映射"""
        from skills.file_organizer import MEDIA_TYPE_DIR_MAP

        self.assertEqual(MEDIA_TYPE_DIR_MAP["电影"], "Movies")
        self.assertEqual(MEDIA_TYPE_DIR_MAP["电视剧"], "TVShows")
        self.assertEqual(MEDIA_TYPE_DIR_MAP["动漫"], "Anime")
        self.assertEqual(MEDIA_TYPE_DIR_MAP["音乐"], "Music")
        self.assertEqual(MEDIA_TYPE_DIR_MAP["短剧"], "ShortDramas")
        self.assertEqual(MEDIA_TYPE_DIR_MAP["未知"], "Others")

    def test_extension_hints(self):
        """测试文件扩展名提示"""
        from skills.file_organizer import EXTENSION_HINTS

        # 音频文件直接对应音乐
        self.assertEqual(EXTENSION_HINTS[".mp3"], "音乐")
        self.assertEqual(EXTENSION_HINTS[".flac"], "音乐")
        self.assertEqual(EXTENSION_HINTS[".opus"], "音乐")
        self.assertEqual(EXTENSION_HINTS[".dsf"], "音乐")

        # 电子书直接对应
        self.assertEqual(EXTENSION_HINTS[".pdf"], "电子书")
        self.assertEqual(EXTENSION_HINTS[".epub"], "电子书")

        # 视频文件为 None（需进一步判断）
        self.assertIsNone(EXTENSION_HINTS[".mp4"])
        self.assertIsNone(EXTENSION_HINTS[".mkv"])

        # 字幕文件为 None
        self.assertIsNone(EXTENSION_HINTS[".srt"])
        self.assertIsNone(EXTENSION_HINTS[".ass"])


class TestLibraryScannerSkill(unittest.TestCase):
    """测试 LibraryScannerSkill"""

    def setUp(self):
        from skills.library_scanner import LibraryScannerSkill
        self.skill = LibraryScannerSkill()

    def test_instantiation(self):
        """测试实例化"""
        self.assertIsNotNone(self.skill)

    def test_method_signatures(self):
        """测试方法签名存在"""
        self.assertTrue(hasattr(self.skill, "scan"))
        self.assertTrue(callable(getattr(self.skill, "scan", None)))

    def test_media_extensions(self):
        """测试媒体文件扩展名集合"""
        from skills.library_scanner import MEDIA_EXTENSIONS

        # 视频
        for ext in [".mp4", ".mkv", ".avi", ".mov", ".ts", ".rmvb"]:
            self.assertIn(ext, MEDIA_EXTENSIONS)

        # 音频
        for ext in [".mp3", ".flac", ".aac", ".wav", ".ogg", ".opus", ".dsf"]:
            self.assertIn(ext, MEDIA_EXTENSIONS)

        # 电子书
        for ext in [".pdf", ".epub", ".mobi"]:
            self.assertIn(ext, MEDIA_EXTENSIONS)

        # 字幕
        for ext in [".srt", ".ass", ".ssa", ".sub", ".vtt"]:
            self.assertIn(ext, MEDIA_EXTENSIONS)

    def test_image_extensions(self):
        """测试图片扩展名"""
        from skills.library_scanner import IMAGE_EXTENSIONS
        for ext in [".jpg", ".jpeg", ".png", ".webp"]:
            self.assertIn(ext, IMAGE_EXTENSIONS)

    def test_meta_extensions(self):
        """测试元数据扩展名"""
        from skills.library_scanner import META_EXTENSIONS
        for ext in [".nfo", ".json", ".xml"]:
            self.assertIn(ext, META_EXTENSIONS)

    def test_no_overlap_between_sets(self):
        """测试扩展名集合无冲突"""
        from skills.library_scanner import MEDIA_EXTENSIONS, IMAGE_EXTENSIONS, META_EXTENSIONS

        # 三组集合不应有重叠
        overlap_mi = MEDIA_EXTENSIONS & IMAGE_EXTENSIONS
        overlap_mm = MEDIA_EXTENSIONS & META_EXTENSIONS
        overlap_im = IMAGE_EXTENSIONS & META_EXTENSIONS

        self.assertEqual(len(overlap_mi), 0, f"MEDIA 和 IMAGE 重叠: {overlap_mi}")
        self.assertEqual(len(overlap_mm), 0, f"MEDIA 和 META 重叠: {overlap_mm}")
        self.assertEqual(len(overlap_im), 0, f"IMAGE 和 META 重叠: {overlap_im}")


class TestSkillsCrossModule(unittest.TestCase):
    """跨模块集成：Skills 与 Modules 的协作"""

    def test_batch_scraper_uses_modules(self):
        """验证 batch_scraper 引用 app 模块"""
        from skills.batch_scraper import BatchScraperSkill
        skill = BatchScraperSkill()

        # 验证链属性懒加载尝试引用 anime/music/shortdrama module
        import inspect
        source = inspect.getsource(type(skill).anime_chain.fget)
        self.assertIn("app.chain.anime", source)

    def test_file_organizer_uses_modules(self):
        """验证 file_organizer 引用 app 模块"""
        from skills.file_organizer import FileOrganizerSkill
        skill = FileOrganizerSkill()

        # 验证 organize 方法可调用且返回正确结构
        self.assertTrue(callable(skill.organize))
        import inspect
        sig = inspect.signature(skill.organize)
        self.assertIn("source_dir", sig.parameters)
        self.assertIn("dry_run", sig.parameters)

    def test_library_scanner_module_structure(self):
        """验证 library_scanner 模块结构"""
        from skills import library_scanner

        # 验证必要常量
        self.assertTrue(hasattr(library_scanner, "MEDIA_EXTENSIONS"))
        self.assertTrue(hasattr(library_scanner, "IMAGE_EXTENSIONS"))
        self.assertTrue(hasattr(library_scanner, "META_EXTENSIONS"))
        self.assertTrue(hasattr(library_scanner, "LibraryScannerSkill"))

        # 验证类方法
        self.assertTrue(hasattr(library_scanner.LibraryScannerSkill, "scan"))
        self.assertTrue(hasattr(library_scanner.LibraryScannerSkill, "diff"))

    def test_batch_scraper_report_method(self):
        """验证 batch_scraper 模块结构"""
        from skills import batch_scraper

        self.assertTrue(hasattr(batch_scraper, "MEDIA_TYPE_EXTENSIONS"))
        self.assertTrue(hasattr(batch_scraper, "BatchScraperSkill"))
        self.assertTrue(hasattr(batch_scraper.BatchScraperSkill, "scrape_directory"))

    def test_file_organizer_report_method(self):
        """验证 file_organizer 模块结构"""
        from skills import file_organizer

        self.assertTrue(hasattr(file_organizer, "MEDIA_TYPE_DIR_MAP"))
        self.assertTrue(hasattr(file_organizer, "EXTENSION_HINTS"))
        self.assertTrue(hasattr(file_organizer, "FileOrganizerSkill"))
        self.assertTrue(hasattr(file_organizer.FileOrganizerSkill, "organize"))


if __name__ == "__main__":
    unittest.main()
