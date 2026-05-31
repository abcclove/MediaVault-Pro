"""用户配置 Schema"""
from pydantic import BaseModel


class UserConfig(BaseModel):
    user_id: int = 0
    config: dict = {}