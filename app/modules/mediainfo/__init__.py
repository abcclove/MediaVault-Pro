"""
媒体信息模块
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def root():
    return {"module": "mediainfo", "status": "ok"}