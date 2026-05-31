"""
音乐模块

提供音乐元数据刮削能力（MusicBrainz 数据源），支持专辑、艺术家、曲目信息获取。
"""

from typing import Optional, Tuple, Union

from app.core.config import settings
from app.log import logger
from app.modules import _ModuleBase
from app.modules.music.scraper import MusicBrainzScraper
from app.schemas.types import ModuleType, OtherModulesType


class MusicModule(_ModuleBase):

    # MusicBrainz 刮削器
    scraper: MusicBrainzScraper = None

    def init_module(self) -> None:
        self.scraper = MusicBrainzScraper()
        logger.info("音乐模块初始化完成")

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    @staticmethod
    def get_name() -> str:
        return "音乐"

    @staticmethod
    def get_type() -> ModuleType:
        return ModuleType.Music

    @staticmethod
    def get_subtype():
        return OtherModulesType.Music

    def stop(self) -> None:
        if self.scraper and self.scraper._api:
            self.scraper._api.close()
        logger.info("音乐模块已停止")

    def test(self) -> Optional[Tuple[bool, str]]:
        try:
            from app.modules.musicbrainz.mbapi import MusicBrainzApi
            ua = getattr(settings, "musicbrainz_user_agent", None)
            api = MusicBrainzApi(user_agent=ua)
            result = api.search_artist("The Beatles", limit=1)
            api.close()
            if result is not None:
                return True, ""
            return False, "MusicBrainz API 返回异常"
        except Exception as e:
            return False, str(e)
