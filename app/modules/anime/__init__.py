"""
动漫模块

提供动漫元数据刮削（Bangumi 数据源）和 TMDB 辅助匹配能力。
"""

from typing import Optional, Tuple, Union

from app.log import logger
from app.modules import _ModuleBase
from app.modules.anime.scraper import BangumiScraper
from app.modules.anime.tmdb_helper import TmdbAnimeHelper
from app.schemas.types import ModuleType, OtherModulesType


class AnimeModule(_ModuleBase):

    # Bangumi 刮削器
    scraper: BangumiScraper = None
    # TMDB 动漫辅助匹配
    tmdb_helper: TmdbAnimeHelper = None

    def init_module(self) -> None:
        self.scraper = BangumiScraper()
        self.tmdb_helper = TmdbAnimeHelper()
        logger.info("动漫模块初始化完成")

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    @staticmethod
    def get_name() -> str:
        return "动漫"

    @staticmethod
    def get_type() -> ModuleType:
        return ModuleType.Anime

    @staticmethod
    def get_subtype():
        return OtherModulesType.Anime

    def stop(self) -> None:
        if self.scraper and self.scraper.api:
            self.scraper.api.close()
        logger.info("动漫模块已停止")

    def test(self) -> Optional[Tuple[bool, str]]:
        try:
            from app.modules.bangumi.bangumi import BangumiApi
            api = BangumiApi()
            result = api.search("测试")
            api.close()
            if result is not None:
                return True, ""
            return False, "Bangumi API 返回异常"
        except Exception as e:
            return False, str(e)
