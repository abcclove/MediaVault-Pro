import json
from typing import Union, Tuple, Optional, Dict

from app.modules import _ModuleBase, _MessageBase
from app.schemas import Notification, CommingMessage
from app.schemas.types import ModuleType, MessageChannel


class OneBot11Module(_ModuleBase, _MessageBase):

    def init_module(self) -> None:
        """
        初始化模块
        """
        super().init_service(service_name=self.get_name().lower())
        self._channel = MessageChannel.OneBot11

    @staticmethod
    def get_name() -> str:
        return "OneBot-11"

    @staticmethod
    def get_type() -> ModuleType:
        """
        获取模块类型
        """
        return ModuleType.Notification

    @staticmethod
    def get_subtype() -> MessageChannel:
        """
        获取模块子类型
        """
        return MessageChannel.OneBot11

    @staticmethod
    def get_priority() -> int:
        """
        获取模块优先级，数字越小优先级越高，只有同一接口下优先级才生效
        """
        return 10

    def stop(self):
        """
        停止模块
        """
        for client in self.get_instances().values():
            if hasattr(client, "stop"):
                client.stop()

    def test(self) -> Optional[Tuple[bool, str]]:
        """
        测试模块连接性
        """
        if not self.get_instances():
            return None
        for name, client in self.get_instances().items():
            if not client.get_state():
                return False, f"OneBot-11 {name} 未就绪"
        return True, ""

    def init_setting(self) -> Tuple[str, Union[str, bool]]:
        pass

    def message_parser(self, source, body, form, args) -> Optional[CommingMessage]:
        """
        消息解析
        """
        # OneBot-11 通常只发不收，返回 None
        return None

    def post_message(self, message: Notification, **kwargs) -> None:
        """
        发送消息
        :param message: 消息内容
        :return: 成功或失败
        """
        for conf in self.get_configs().values():
            if not self.check_message(message, conf.name):
                continue
            client = self.get_instance(conf.name)
            if client:
                client.send_msg(
                    title=message.title,
                    text=message.text,
                    image=message.image,
                    userid=message.userid,
                    link=message.link,
                )

    def post_medias_message(self, message, medias):
        """
        发送媒体消息
        """
        pass

    def post_torrents_message(self, message, torrents):
        """
        发送种子消息
        """
        pass

    def register_commands(self, commands: Dict[str, dict]):
        """
        注册命令
        """
        pass