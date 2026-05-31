"""转移历史 Schema"""
from pydantic import BaseModel


class TransferHistory(BaseModel):
    id: int = 0
    title: str = ""
    status: str = ""