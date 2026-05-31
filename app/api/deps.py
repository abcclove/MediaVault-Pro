"""API 鉴权依赖

提供 FastAPI 依赖注入的认证函数。
"""
from app.db.user_oper import (
    get_current_user,
    get_current_user_async,
    get_current_active_user,
    get_current_active_user_async,
    get_current_active_superuser,
    get_current_active_superuser_async,
)
from app.core.security import verify_token, verify_apitoken, verify_apikey