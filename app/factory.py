"""Application Factory - MediaVault Pro"""
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.startup.lifecycle import lifespan


def create_app() -> FastAPI:
    """创建并配置 FastAPI 应用实例"""
    _app = FastAPI(
        title="MediaVault Pro",
        openapi_url=f"{settings.API_V1_STR}/openapi.json",
        description="全能媒体管理平台 - 基于 MoviePilot-V2",
        version="0.1.0",
        lifespan=lifespan,
    )

    # CORS
    _app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_HOSTS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # MoviePilot-V2 核心 API 路由
    from app.api.apiv1 import api_router
    _app.include_router(api_router, prefix=settings.API_V1_STR)

    # 前端适配器路由 (映射前端期望路径到标准 API)
    from app.api.endpoints.adapter import router as adapter_router
    _app.include_router(adapter_router, prefix="/api/v1")

    # MediaVault Pro 扩展模块路由
    _register_extensions(_app)

    # 挂载前端静态文件
    _mount_frontend(_app)

    return _app


def _mount_frontend(app: FastAPI):
    """挂载前端静态文件 + SPA 回退"""
    frontend_dir = settings.ROOT_PATH / "public"

    # 挂载 assets 目录
    assets_dir = frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend_assets")

    @app.get("/", include_in_schema=False)
    async def serve_index():
        index_path = frontend_dir / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path), media_type="text/html")
        return JSONResponse({"detail": "Frontend not built"}, status_code=503)

    @app.exception_handler(404)
    async def spa_fallback(request: Request, exc):
        """SPA 回退：非 API 路径的 404 返回 index.html"""
        if request.url.path.startswith("/api/"):
            # API 404 保持原样
            return JSONResponse({"detail": "Not Found"}, status_code=404)
        index_path = frontend_dir / "index.html"
        if index_path.exists():
            return FileResponse(str(index_path), media_type="text/html")
        return JSONResponse({"detail": "Not Found"}, status_code=404)


def _register_extensions(app: FastAPI):
    """MediaVault Pro 扩展模块"""
    from app.api.endpoints.anime import router as anime_router
    from app.api.endpoints.music import router as music_router
    from app.api.endpoints.shortdrama import router as shortdrama_router
    from app.api.endpoints.player import router as player_router
    from app.modules.subscribe import router as subscribe_router
    from app.modules.mediainfo import router as mediainfo_router

    app.include_router(anime_router, prefix="/api/anime", tags=["anime"])
    app.include_router(music_router, prefix="/api/music", tags=["music"])
    app.include_router(shortdrama_router, prefix="/api/shortdrama", tags=["shortdrama"])
    app.include_router(subscribe_router, prefix="/api/subscribe", tags=["subscribe"])
    app.include_router(mediainfo_router, prefix="/api/mediainfo", tags=["mediainfo"])
    app.include_router(player_router, prefix="/api/player", tags=["player"])


app = create_app()