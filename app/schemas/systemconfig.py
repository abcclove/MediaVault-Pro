"""系统配置 Schema"""
from pydantic import BaseModel


class SystemConfig(BaseModel):
    key: str = ""
    value: str = ""