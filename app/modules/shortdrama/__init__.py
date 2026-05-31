"""
短剧模块

提供多平台短剧元数据获取能力（抖音/快手/微视/TikTok/YouTube Shorts）。
当前平台 API 为 Mock 实现，待后续对接各平台真实 API。
"""

from typing import Optional, Tuple, Union

from app.log import logger
from app.modules import _ModuleBase
from app.modules.shortdrama.scraper import ShortDramaScraper
from app.schemas.types import ModuleType, OtherModulesType


class ShortDramaModule(_ModuleBase):

    # 短剧刮削器
    scraper: ShortDramaScraper = None

    def init_module(self) -> None:
        self.scraper = ShortDramaScraper()
        logger.info("短剧模块初始化完成")

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    @staticmethod
    def get_name() -> str:
        return "短剧"

    @staticmethod
    def get_type() -> ModuleType:
        return ModuleType.ShortDrama

    @staticmethod
    def get_subtype():
        return OtherModulesType.ShortDrama

    def stop(self) -> None:
        if self.scraper and self.scraper.api:
            self.scraper.api.close()
        logger.info("短剧模块已停止")

    def test(self) -> Optional[Tuple[bool, str]]:
        try:
            from app.modules.shortdrama.platform_api import ShortDramaApi
            api = ShortDramaApi()
            result = api.search_video("测试", platform="douyin", limit=1)
            api.close()
            if result is not None:
                return True, ""
            return False, "短剧平台 API 返回异常"
        except Exception as e:
            return False, str(e)
