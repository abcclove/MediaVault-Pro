"""
订阅管理模块
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/")
async def root():
    return {"module": "subscribe", "status": "ok"}