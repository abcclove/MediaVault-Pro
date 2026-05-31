"""下载历史 Schema"""
from pydantic import BaseModel


class DownloadHistory(BaseModel):
    id: int = 0
    title: str = ""
    status: str = ""