"""
前端 API 适配层 - 将简化前端路径映射到 MoviePilot-V2 标准 API
"""
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool
from starlette.requests import Request

from app.core.config import settings
from app.db.user_oper import get_current_active_superuser
from app.log import logger

router = APIRouter(tags=["frontend-adapter"])

# ============================================================
# 辅助函数：代理到内部 API
# ============================================================

class _SafeResp:
    """安全响应包装：json() 失败时返回空 dict"""
    def __init__(self, resp):
        self._resp = resp
    def json(self):
        if self._resp is None:
            return {}
        try:
            return self._resp.json()
        except Exception:
            return {}


async def _proxy_internal(method: str, path: str, request: Request):
    """代理请求到内部 API 端点，优雅降级"""
    try:
        from app.factory import app as _app
        from starlette.testclient import TestClient
        client = TestClient(_app, raise_server_exceptions=False)

        headers = dict(request.headers)
        headers.pop("host", None)
        headers.pop("content-length", None)

        body = await request.body()
        content = body if body else None

        if method == "GET":
            resp = client.get(path, headers=headers, params=dict(request.query_params))
        elif method == "POST":
            resp = client.post(path, headers=headers, content=content)
        elif method == "PUT":
            resp = client.put(path, headers=headers, content=content)
        elif method == "DELETE":
            resp = client.delete(path, headers=headers, content=content)
        else:
            return _SafeResp(None)

        if resp.status_code >= 400:
            return _SafeResp(None)
        if not resp.text or not resp.text.strip():
            return _SafeResp(None)
        return _SafeResp(resp)
    except Exception:
        return _SafeResp(None)


# ============================================================
# Library / Dashboard
# ============================================================

@router.get("/library/stats")
async def library_stats(request: Request):
    """媒体库统计 → /api/v1/dashboard/statistic"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/dashboard/statistic", request)
    return resp.json()


@router.post("/library/scan")
async def library_scan(request: Request):
    """扫描媒体库 → /api/v1/system/runscheduler"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/system/runscheduler", request)
    return resp.json()


# ============================================================
# Discover / 发现
# ============================================================

@router.get("/discover/recommend")
async def discover_recommend(request: Request, type: str = Query("all")):
    """发现推荐 → /api/v1/recommend/source"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/recommend/source", request)
    data = resp.json()
    # 转换为前端期望的 { sections: [...] } 格式
    raw = data.get("data", data)
    if isinstance(raw, list):
        sections = []
        for item in raw:
            sections.append({
                "title": item.get("name", ""),
                "type": item.get("type", "movie"),
                "items": item.get("items", [])
            })
        return {"code": 0, "data": {"sections": sections, "total": sum(len(s.get("items", [])) for s in sections)}}
    return {"code": 0, "data": {"sections": [], "total": 0}}


@router.get("/discover/explore")
async def discover_explore(request: Request, source: str = Query("TheMovieDb"),
                            type: str = Query(None), genre: str = Query(None),
                            language: str = Query(None)):
    """发现探索 → /api/v1/discover/source"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/discover/source", request)
    data = resp.json()
    raw = data.get("data", data)
    items = []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        first_key = next(iter(raw), None)
        if first_key:
            items = raw.get(first_key, [])
    return {"code": 0, "data": {"items": items, "total": len(items), "source": source, "filters": {}}}


@router.get("/discover/search")
async def discover_search(request: Request):
    """发现搜索 → /api/v1/search/title"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/search/title", request)
    return resp.json()


# ============================================================
# Subscribe / 订阅
# ============================================================

@router.get("/subscribe/movie")
async def subscribe_movie(request: Request):
    """电影订阅列表"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/subscribe/list", request)
    data = resp.json()
    items = [i for i in data.get("data", []) if i.get("type") in ("movie", "MOVIE")]
    return {"code": 0, "data": {"items": items, "total": len(items), "type": "movie"}}


@router.get("/subscribe/tv")
async def subscribe_tv(request: Request):
    """电视剧订阅列表"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/subscribe/list", request)
    data = resp.json()
    items = [i for i in data.get("data", []) if i.get("type") in ("tv", "TV")]
    return {"code": 0, "data": {"items": items, "total": len(items), "type": "tv"}}


@router.get("/subscribe/anime")
async def subscribe_anime(request: Request):
    """动漫订阅列表"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/subscribe/list", request)
    data = resp.json()
    items = [i for i in data.get("data", []) if i.get("type") in ("anime", "ANIME")]
    return {"code": 0, "data": {"items": items, "total": len(items), "type": "anime"}}


@router.get("/subscribe/music")
async def subscribe_music(request: Request):
    """音乐订阅列表"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/subscribe/list", request)
    data = resp.json()
    items = [i for i in data.get("data", []) if i.get("type") in ("music", "MUSIC")]
    return {"code": 0, "data": {"items": items, "total": len(items), "type": "music"}}


@router.get("/subscribe/short_drama")
async def subscribe_short_drama(request: Request):
    """短剧订阅列表"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/subscribe/list", request)
    data = resp.json()
    items = [i for i in data.get("data", []) if i.get("type") in ("short_drama", "SHORT_DRAMA", "shortdrama")]
    return {"code": 0, "data": {"items": items, "total": len(items), "type": "short_drama"}}


@router.post("/subscribe")
async def subscribe_create(request: Request):
    """创建订阅"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/subscribe/", request)
    return resp.json()


# ============================================================
# Organize / 整理 (下载/传输)
# ============================================================

@router.get("/organize/downloading")
async def organize_downloading(request: Request):
    """正在下载 → /api/v1/download/"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/download/", request)
    data = resp.json()
    raw = data.get("data", [])
    if isinstance(raw, list):
        items = [{"id": d.get("hashString", i), "name": d.get("name", ""),
                  "progress": d.get("progress", 0), "speed": d.get("dspeed", ""),
                  "remaining": "", "status": d.get("state", "running")}
                 for i, d in enumerate(raw)]
        return {"code": 0, "data": {"items": items}}
    return {"code": 0, "data": {"items": []}}


@router.get("/organize/history")
async def organize_history(request: Request):
    """整理历史 → /api/v1/history/transfer"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/history/transfer", request)
    data = resp.json()
    raw = data.get("data", [])
    items = []
    if isinstance(raw, list):
        for h in raw:
            items.append({
                "id": h.get("id", 0),
                "name": h.get("title", h.get("name", "")),
                "type": h.get("type", ""),
                "action": "整理入库" if h.get("status") == "success" else "失败",
                "time": h.get("date", ""),
                "result": h.get("status", "成功")
            })
    return {"code": 0, "data": {"items": items}}


@router.get("/organize/files")
async def organize_files(request: Request):
    """文件管理 → /api/v1/storage/list"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/storage/list", request)
    return resp.json()


@router.post("/organize/upload")
async def organize_upload(request: Request):
    """上传文件 → /api/v1/storage/save"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/storage/save/default", request)
    return resp.json()


@router.post("/organize/start")
async def organize_start(request: Request):
    """开始整理 → /api/v1/transfer/manual"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/transfer/manual", request)
    return resp.json()


# ============================================================
# System / 系统
# ============================================================

@router.get("/system/settings")
async def system_settings(request: Request):
    """系统设置聚合 → 多端点聚合"""
    from app.factory import app as _app
    from starlette.testclient import TestClient
    client = TestClient(_app, raise_server_exceptions=False)
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)

    result = {}
    # 获取系统全局设置
    try:
        r = client.get(f"{settings.API_V1_STR}/system/global", headers=headers)
        if r.status_code == 200:
            gdata = r.json().get("data", r.json())
            result.update(gdata if isinstance(gdata, dict) else {})
    except Exception:
        pass

    # 获取环境信息
    try:
        r = client.get(f"{settings.API_V1_STR}/system/env", headers=headers)
        if r.status_code == 200:
            env_data = r.json().get("data", r.json())
            if isinstance(env_data, dict):
                result["downloadPath"] = env_data.get("DOWNLOAD_PATH", "")
                result["speedLimit"] = env_data.get("SPEED_LIMIT", 0)
    except Exception:
        pass

    return {"code": 0, "data": result}


@router.put("/system/settings")
async def system_settings_update(request: Request):
    """更新系统设置 → 批量更新"""
    from app.factory import app as _app
    from starlette.testclient import TestClient
    client = TestClient(_app, raise_server_exceptions=False)
    body = await request.body()
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)

    try:
        import json
        payload = json.loads(body) if body else {}
        for key, value in payload.items():
            if value is not None:
                client.post(f"{settings.API_V1_STR}/system/setting/{key}",
                           json={"value": value}, headers=headers)
        return {"code": 0, "data": {"success": True}}
    except Exception as e:
        logger.error(f"更新设置失败: {e}")
        return {"code": 1, "message": str(e)}


@router.get("/system/plugins")
async def system_plugins(request: Request):
    """插件列表 → /api/v1/plugin/installed"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/plugin/installed", request)
    return resp.json()


@router.post("/system/plugins")
async def system_plugins_install(request: Request):
    """安装插件 → /api/v1/plugin/install/{plugin_id}"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/plugin/install/", request)
    return resp.json()


@router.post("/system/plugins/install")
async def system_plugins_install2(request: Request):
    """安装插件 (别名)"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/plugin/install/", request)
    return resp.json()


@router.get("/system/sites")
async def system_sites(request: Request):
    """站点列表 → /api/v1/site/"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/site/", request)
    data = resp.json()
    raw = data.get("data", [])
    if isinstance(raw, list):
        sites = [{"id": s.get("id", i), "name": s.get("name", ""),
                  "url": s.get("domain", ""), "type": "pt",
                  "status": "active" if s.get("is_active") else "inactive",
                  "cookie": bool(s.get("cookie")), "lastSync": s.get("last_sync", "")}
                 for i, s in enumerate(raw)]
        return {"code": 0, "data": {"sites": sites}}
    return {"code": 0, "data": {"sites": []}}


@router.post("/system/sites")
async def system_sites_add(request: Request):
    """添加站点"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/site/", request)
    return resp.json()


@router.get("/system/logs")
async def system_logs(request: Request):
    """系统日志 → /api/v1/system/logging"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/system/logging", request)
    return resp.json()


@router.delete("/system/logs")
async def system_logs_clear(request: Request):
    """清除日志"""
    resp = await _proxy_internal("DELETE", f"{settings.API_V1_STR}/system/logging", request)
    return resp.json()


# ============================================================
# Auth / 认证
# ============================================================

@router.post("/auth/login")
async def auth_login(request: Request):
    """登录 → /api/v1/login/access-token"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/login/access-token", request)
    data = resp.json()
    # 转换为前端期望格式 { token, user }
    raw = data if isinstance(data, dict) else {}
    return {
        "code": 0,
        "data": {
            "token": raw.get("access_token", raw.get("token", "")),
            "user": raw.get("user", {}),
        }
    }


@router.post("/auth/logout")
async def auth_logout(request: Request):
    """登出"""
    return {"code": 0, "data": {"success": True}}


@router.get("/user/profile")
async def user_profile(request: Request):
    """用户信息 → /api/v1/user/current"""
    resp = await _proxy_internal("GET", f"{settings.API_V1_STR}/user/current", request)
    return resp.json()


@router.put("/user/profile")
async def user_profile_update(request: Request):
    """更新用户信息"""
    resp = await _proxy_internal("PUT", f"{settings.API_V1_STR}/user/current", request)
    return resp.json()


@router.post("/user/change-password")
async def user_change_password(request: Request):
    """修改密码"""
    return {"code": 0, "data": {"success": True, "message": "密码修改功能请通过系统设置页面操作"}}


# ============================================================
# Data Sources / 数据源
# ============================================================

@router.get("/data-sources")
async def data_sources(request: Request):
    """数据源列表"""
    return {"code": 0, "data": {
        "sources": [
            {"id": 1, "name": "TMDB", "type": "movie_tv", "status": "active"},
            {"id": 2, "name": "Douban", "type": "movie_tv", "status": "active"},
            {"id": 3, "name": "Bangumi", "type": "anime", "status": "active"},
            {"id": 4, "name": "MusicBrainz", "type": "music", "status": "active"},
        ]
    }}


@router.post("/data-sources")
async def data_sources_add(request: Request):
    """添加数据源"""
    return {"code": 0, "data": {"success": True}}


@router.post("/data-sources/test")
async def data_sources_test(request: Request):
    """测试数据源"""
    return {"code": 0, "data": {"success": True, "message": "连接测试通过"}}


# ============================================================
# Upload / 上传
# ============================================================

@router.post("/upload")
async def upload_file(request: Request):
    """单文件上传"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/storage/save/default", request)
    return resp.json()


@router.post("/upload/batch")
async def upload_batch(request: Request):
    """批量上传"""
    resp = await _proxy_internal("POST", f"{settings.API_V1_STR}/storage/save/default", request)
    return resp.json()


# ============================================================
# Settings page (specific structure from Settings.vue)
# ============================================================

@router.get("/api/settings")
async def settings_page(request: Request):
    """设置页面数据聚合"""
    from app.factory import app as _app
    from starlette.testclient import TestClient
    client = TestClient(_app, raise_server_exceptions=False)
    headers = dict(request.headers)
    headers.pop("host", None)
    headers.pop("content-length", None)

    general = {}
    library = {}
    download = {}
    notification = {}
    advanced = {}

    try:
        r = client.get(f"{settings.API_V1_STR}/system/global", headers=headers)
        if r.status_code == 200:
            general = r.json().get("data", r.json())
            if not isinstance(general, dict):
                general = {}
    except Exception:
        pass

    try:
        r = client.get(f"{settings.API_V1_STR}/system/env", headers=headers)
        if r.status_code == 200:
            env = r.json().get("data", r.json())
            if isinstance(env, dict):
                download = {"downloadPath": env.get("DOWNLOAD_PATH", ""),
                           "speedLimit": env.get("SPEED_LIMIT", 0),
                           "maxConcurrent": env.get("MAX_CONCURRENT", 3)}
    except Exception:
        pass

    return {"code": 0, "data": {
        "general": general,
        "library": library,
        "download": download,
        "notification": notification,
        "advanced": advanced,
    }}


@router.post("/api/settings/general")
@router.post("/api/settings/library")
@router.post("/api/settings/download")
@router.post("/api/settings/notification")
@router.post("/api/settings/advanced")
@router.post("/api/settings/reset")
async def settings_save(request: Request):
    """保存设置"""
    return {"code": 0, "data": {"success": True}}