"""站点用户数据 Schema"""
from pydantic import BaseModel


class SiteUserData(BaseModel):
    id: int = 0
    site_id: int = 0
    data: dict = {}