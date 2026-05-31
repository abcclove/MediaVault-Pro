# tests/test_integration.py
# 端到端集成测试
#
# 测试各模块导入、API 客户端基本功能、跨模块协作。

import os
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

# 确保项目根目录在 sys.path 中
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


class TestModuleImports(unittest.TestCase):
    """测试各模块导入是否正常"""

    def test_import_musicbrainz(self):
        """测试 musicbrainz 模块导入"""
        try:
            from app.modules.musicbrainz import MusicBrainzApi
            self.assertTrue(callable(MusicBrainzApi))
        except ImportError as e:
            self.fail(f"musicbrainz 模块导入失败: {e}")

    def test_import_shortdrama(self):
        """测试 shortdrama 模块导入"""
        try:
            from app.modules.shortdrama import ShortDramaModule
            self.assertTrue(hasattr(ShortDramaModule, "init_module"))
        except ImportError as e:
            self.fail(f"shortdrama 模块导入失败: {e}")

    def test_import_anime(self):
        """测试 anime 模块导入"""
        try:
            from app.modules.anime import AnimeModule
            self.assertTrue(hasattr(AnimeModule, "init_module"))
        except ImportError as e:
            self.fail(f"anime 模块导入失败: {e}")

    def test_import_player(self):
        """测试 player 模块导入"""
        try:
            from app.modules.player import PlayerDecoder, PlayerModule
            self.assertTrue(callable(PlayerDecoder))
            self.assertTrue(hasattr(PlayerModule, "init_module"))
        except ImportError as e:
            self.fail(f"player 模块导入失败: {e}")

    def test_import_player_types(self):
        """测试 player 模块类型导入"""
        try:
            from app.modules.player import (
                DecoderType,
                HardwareAccelType,
                VideoStreamInfo,
                AudioTrack,
                SubtitleTrack,
            )
            self.assertTrue(hasattr(DecoderType, "FFMPEG"))
            self.assertTrue(hasattr(HardwareAccelType, "NVIDIA_NVENC"))
        except ImportError as e:
            self.fail(f"player 类型导入失败: {e}")

    def test_import_mediainfo(self):
        """测试 mediainfo 模块导入"""
        try:
            from app.modules.mediainfo import router
            self.assertIsNotNone(router)
        except ImportError as e:
            self.fail(f"mediainfo 模块导入失败: {e}")

    def test_import_skills(self):
        """测试 skills 模块导入"""
        try:
            from skills.batch_scraper import BatchScraperSkill
            from skills.file_organizer import FileOrganizerSkill
            from skills.library_scanner import LibraryScannerSkill
            self.assertTrue(callable(BatchScraperSkill))
            self.assertTrue(callable(FileOrganizerSkill))
            self.assertTrue(callable(LibraryScannerSkill))
        except ImportError as e:
            self.fail(f"skills 模块导入失败: {e}")


class TestMusicBrainzApi(unittest.TestCase):
    """测试 MusicBrainz API 客户端基本功能"""

    def setUp(self):
        from app.modules.musicbrainz.mbapi import MusicBrainzApi
        self.api = MusicBrainzApi(user_agent="MediaVault_Pro_Test/1.0")

    def tearDown(self):
        if self.api:
            self.api.close()

    def test_init_default_user_agent(self):
        """测试默认 User-Agent"""
        from app.modules.musicbrainz.mbapi import MusicBrainzApi
        api = MusicBrainzApi()
        self.assertIn("MediaVault_Pro", api._user_agent)
        api.close()

    def test_constants(self):
        """测试 API 常量"""
        self.assertEqual(self.api.BASE_URL, "https://musicbrainz.org/ws/2")
        self.assertEqual(self.api.COVER_ART_BASE, "https://coverartarchive.org")
        self.assertGreater(self.api._RATE_LIMIT_INTERVAL, 0)

    @patch("app.modules.musicbrainz.mbapi.requests.Session.get")
    def test_search_release_group_mock(self, mock_get):
        """测试搜索 Release Group（Mock HTTP）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "release-groups": [
                {
                    "id": "test-rg-id-001",
                    "title": "Abbey Road",
                    "artist-credit": [{"name": "The Beatles"}],
                }
            ]
        }
        mock_get.return_value = mock_response

        results = self.api.search_release_group(release="Abbey Road", artist="Beatles", limit=1)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Abbey Road")

    @patch("app.modules.musicbrainz.mbapi.requests.Session.get")
    def test_search_artist_mock(self, mock_get):
        """测试搜索艺术家（Mock HTTP）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "artists": [
                {"id": "test-artist-001", "name": "The Beatles", "type": "Group"}
            ]
        }
        mock_get.return_value = mock_response

        results = self.api.search_artist("Beatles", limit=1)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["name"], "The Beatles")

    @patch("app.modules.musicbrainz.mbapi.requests.Session.get")
    def test_search_release_group_empty(self, mock_get):
        """测试搜索无结果"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"release-groups": []}
        mock_get.return_value = mock_response

        results = self.api.search_release_group(release="NonexistentAlbum12345", limit=1)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 0)

    @patch("app.modules.musicbrainz.mbapi.requests.Session.get")
    def test_search_no_params(self, mock_get):
        """测试无参数搜索应返回 None"""
        results = self.api.search_release_group()
        self.assertIsNone(results)

    @patch("app.modules.musicbrainz.mbapi.requests.Session.get")
    def test_get_cover_art_mock(self, mock_get):
        """测试获取封面（Mock HTTP）"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "images": [
                {
                    "front": True,
                    "back": False,
                    "image": "https://coverartarchive.org/release/xxx/front.jpg",
                    "thumbnails": {"250": "https://coverartarchive.org/release/xxx/front-250.jpg"},
                }
            ]
        }
        mock_get.return_value = mock_response

        cover = self.api.get_cover_art("test-rg-001")
        self.assertIsNotNone(cover)
        self.assertIn("front", cover)

    def test_extract_tracklist(self):
        """测试曲目提取"""
        releases = [
            {
                "status": "Official",
                "media": [
                    {
                        "position": 1,
                        "tracks": [
                            {"number": "1", "title": "Come Together", "length": 259000, "position": 1},
                            {"number": "2", "title": "Something", "length": 182000, "position": 2},
                        ],
                    }
                ],
            }
        ]
        tracks = self.api._extract_tracklist(releases)
        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0]["title"], "Come Together")
        self.assertEqual(tracks[0]["disc_number"], 1)

    def test_extract_tracklist_empty(self):
        """测试空曲目列表"""
        tracks = self.api._extract_tracklist([])
        self.assertEqual(tracks, [])
        tracks = self.api._extract_tracklist([{"status": "Official"}])
        self.assertEqual(tracks, [])


class TestShortDramaApi(unittest.TestCase):
    """测试 ShortDramaApi Mock 客户端基本功能"""

    def setUp(self):
        from app.modules.shortdrama.platform_api import ShortDramaApi
        self.api = ShortDramaApi()

    def tearDown(self):
        if self.api:
            self.api.close()

    def test_supported_platforms(self):
        """测试支持的平台"""
        expected = {"douyin", "kuaishou", "weishi", "tiktok", "youtube"}
        self.assertEqual(set(self.api.SUPPORTED_PLATFORMS), expected)

    def test_platform_names(self):
        """测试平台显示名称"""
        self.assertEqual(self.api.PLATFORM_NAMES["douyin"], "抖音")
        self.assertEqual(self.api.PLATFORM_NAMES["kuaishou"], "快手")

    def test_get_video_info_valid_platform(self):
        """测试获取视频信息（有效平台）"""
        info = self.api.get_video_info("douyin", "123456")
        self.assertIsNotNone(info)
        self.assertEqual(info["platform"], "douyin")
        self.assertIn("title", info)
        self.assertIn("duration", info)
        self.assertIn("creator", info)
        self.assertIn("episode_info", info)

    def test_get_video_info_invalid_platform(self):
        """测试获取视频信息（无效平台）"""
        info = self.api.get_video_info("invalid_platform", "123")
        self.assertIsNone(info)

    def test_search_video(self):
        """测试搜索短剧"""
        results = self.api.search_video("逆袭人生", platform="douyin", limit=5)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 5)
        for r in results:
            self.assertEqual(r["platform"], "douyin")

    def test_search_video_all_platforms(self):
        """测试跨平台搜索"""
        results = self.api.search_video("豪门", limit=6)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 6)

    def test_search_video_invalid_platform(self):
        """测试无效平台搜索"""
        results = self.api.search_video("测试", platform="invalid")
        self.assertIsNone(results)

    def test_get_creator_info(self):
        """测试获取创作者信息"""
        info = self.api.get_creator_info("douyin", "creator_001")
        self.assertIsNotNone(info)
        self.assertEqual(info["name"], "短剧达人阿强")
        self.assertEqual(info["follower_count"], 1200000)

    def test_get_creator_info_unknown(self):
        """测试获取未知创作者"""
        info = self.api.get_creator_info("douyin", "unknown_999")
        self.assertIsNotNone(info)
        self.assertIn("creator_id", info)

    def test_get_trending(self):
        """测试获取热门短剧"""
        results = self.api.get_trending("douyin", count=10)
        self.assertIsNotNone(results)
        self.assertEqual(len(results), 10)
        for r in results:
            self.assertTrue(r["is_hot"])
            self.assertIn("ranking", r)

    def test_get_creator_videos(self):
        """测试获取创作者作品"""
        results = self.api.get_creator_videos("douyin", "creator_001")
        self.assertIsNotNone(results)
        self.assertGreater(len(results), 0)

    def test_download_drama_mock(self):
        """测试下载短剧（Mock 返回 None）"""
        result = self.api.download_drama("douyin", "12345", "/tmp/test.mp4")
        self.assertIsNone(result)

    def test_mock_drama_structure(self):
        """测试 Mock 数据结构完整性"""
        drama = self.api._mock_drama("douyin", "test_001")
        required_keys = {
            "video_id", "platform", "platform_name", "title",
            "description", "cover_url", "duration", "play_count",
            "like_count", "comment_count", "share_count",
            "create_time", "creator", "tags", "episode_info", "is_hot",
        }
        self.assertTrue(required_keys.issubset(set(drama.keys())))


class TestPlayerDecoder(unittest.TestCase):
    """测试 PlayerDecoder 功能"""

    def setUp(self):
        from app.modules.player.decoder import PlayerDecoder
        self.decoder = PlayerDecoder()

    def test_decoder_initialization(self):
        """测试解码器初始化"""
        self.assertIsNotNone(self.decoder)
        status = self.decoder.get_decoder_status()
        self.assertIn("primary", status)
        self.assertIn("available", status)
        self.assertIn("hardware_accels", status)

    def test_available_decoders_list(self):
        """测试可用解码器列表非空"""
        decoders = self.decoder.available_decoders
        self.assertIsInstance(decoders, list)
        # 至少 DirectShow（Windows）应该可用
        from app.modules.player.decoder import DecoderType
        if sys.platform == "win32":
            self.assertIn(DecoderType.DIRECTSHOW, decoders)

    def test_hardware_accels_list(self):
        """测试硬件加速列表"""
        accels = self.decoder.hardware_accels
        self.assertIsInstance(accels, list)
        # 硬件加速器数量取决于系统环境，可能为 0

    def test_get_decoder_status(self):
        """测试解码器状态摘要"""
        status = self.decoder.get_decoder_status()
        self.assertIsInstance(status["primary"], str)
        self.assertIsInstance(status["available"], list)

    def test_is_supported_container(self):
        """测试容器格式判断"""
        self.assertTrue(self.decoder.is_supported_container("test.mp4"))
        self.assertTrue(self.decoder.is_supported_container("test.mkv"))
        self.assertTrue(self.decoder.is_supported_container("test.avi"))
        self.assertFalse(self.decoder.is_supported_container("test.txt"))
        self.assertFalse(self.decoder.is_supported_container("test.jpg"))

    def test_get_stream_info_nonexistent(self):
        """测试不存在的文件"""
        info = self.decoder.get_stream_info("Z:/nonexistent_file_99999.mp4")
        self.assertIsNone(info)

    def test_extract_thumbnail_nonexistent(self):
        """测试不存在的文件缩略图"""
        result = self.decoder.extract_thumbnail("Z:/nonexistent_file.mp4")
        self.assertIsNone(result)

    def test_convert_nonexistent(self):
        """测试不存在的文件转换"""
        result = self.decoder.convert("Z:/nonexistent.mp4", "Z:/out.mkv")
        self.assertIsNone(result)

    def test_ffmpeg_path_property(self):
        """测试 FFmpeg 路径属性"""
        path = self.decoder.ffmpeg_path
        # 可能为 None（未安装 FFmpeg）
        if path is not None:
            self.assertTrue(os.path.isabs(path) if path else True)

    def test_video_stream_info_model(self):
        """测试 VideoStreamInfo 数据模型"""
        from app.modules.player.decoder import VideoStreamInfo, AudioTrack, SubtitleTrack

        info = VideoStreamInfo(file_path="test.mp4")
        info.width = 1920
        info.height = 1080
        info.video_codec = "h264"
        info.duration = 3600.0

        self.assertEqual(info.resolution, "1080p")

        # 添加音轨
        track = AudioTrack(index=0, codec="aac", language="chi", channels=2)
        info.audio_tracks.append(track)
        self.assertEqual(len(info.audio_tracks), 1)

        # to_dict
        d = info.to_dict()
        self.assertEqual(d["resolution"], "1080p")
        self.assertEqual(len(d["audio_tracks"]), 1)

    def test_resolution_labels(self):
        """测试分辨率标签"""
        from app.modules.player.decoder import VideoStreamInfo

        cases = [
            (3840, 2160, "4K"),
            (2560, 1440, "2K"),
            (1920, 1080, "1080p"),
            (1280, 720, "720p"),
            (720, 480, "480p"),
            (320, 240, "240p"),
        ]
        for w, h, expected in cases:
            info = VideoStreamInfo(file_path="test.mp4", width=w, height=h)
            self.assertEqual(info.resolution, expected, f"{w}x{h} should be {expected}")

    def test_hardware_accel_enum(self):
        """测试硬件加速枚举值"""
        from app.modules.player.decoder import HardwareAccelType

        self.assertEqual(HardwareAccelType.NVIDIA_NVENC.value, "nvidia_nvenc")
        self.assertEqual(HardwareAccelType.INTEL_QSV.value, "intel_qsv")
        self.assertEqual(HardwareAccelType.AMD_AMF.value, "amd_amf")
        self.assertEqual(HardwareAccelType.NONE.value, "none")


class TestMediaInfoModule(unittest.TestCase):
    """测试 MediaInfo 模块"""

    def test_module_import(self):
        """测试模块导入"""
        try:
            from app.modules.mediainfo import router
            self.assertIsNotNone(router)
        except ImportError as e:
            self.fail(f"mediainfo 模块导入失败: {e}")

    def test_module_router(self):
        """测试路由配置"""
        from app.modules.mediainfo import router
        self.assertTrue(hasattr(router, "routes"))

    def test_media_info_schemas(self):
        """测试媒体信息相关 Schema"""
        from app.schemas.types import MediaType, ModuleType

        # 验证扩展媒体类型
        self.assertEqual(MediaType.MOVIE.value, "电影")
        self.assertEqual(MediaType.TV.value, "电视剧")
        self.assertEqual(MediaType.ANIME.value, "动漫")
        self.assertEqual(MediaType.MUSIC.value, "音乐")
        self.assertEqual(MediaType.SHORT_DRAMA.value, "短剧")

        # MediaType.from_agent
        self.assertEqual(MediaType.from_agent("movie"), MediaType.MOVIE)
        self.assertEqual(MediaType.from_agent("anime"), MediaType.ANIME)
        self.assertEqual(MediaType.from_agent("short_drama"), MediaType.SHORT_DRAMA)

        # to_agent
        self.assertEqual(MediaType.MOVIE.to_agent(), "movie")
        self.assertEqual(MediaType.ANIME.to_agent(), "anime")

        # ModuleType
        self.assertEqual(ModuleType.Anime.value, "anime")
        self.assertEqual(ModuleType.ShortDrama.value, "shortdrama")
        self.assertEqual(ModuleType.Music.value, "music")


if __name__ == "__main__":
    unittest.main()
