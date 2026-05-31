# MediaVault Pro API 接口文档

> 基础路径：`/api/v1`

所有接口（除特别标注外）均需 JWT Token 认证，在请求头中携带 `Authorization: Bearer <token>`。

---

## 1. 基础信息（电影/电视剧）

### 1.1 媒体识别

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/media/recognize` | 根据标题/副标题识别媒体信息（种子） |
| GET | `/media/recognize2` | 同上，使用 API_TOKEN 认证（?token=xxx） |
| GET | `/media/recognize_file` | 根据文件路径识别媒体信息 |
| GET | `/media/recognize_file2` | 同上，API_TOKEN 认证 |
| GET | `/media/search` | 模糊搜索媒体/人物信息 |
| GET | `/media/{mediaid}` | 查询媒体详情（TMDB/豆瓣/Bangumi ID） |

**参数说明：**
- `title`：媒体标题
- `subtitle`：副标题（可选）
- `type`：搜索类型，`media`（媒体）/ `person`（人物）/ `collection`（合集）
- `mediaid`：格式为 `tmdb:12345`、`douban:12345` 或 `bangumi:12345`

### 1.2 刮削

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/media/scrape/{storage}` | 刮削媒体信息 |

**参数：** 请求体为 `FileItem` 对象，`storage` 路径参数为 `local` 或自定义存储。

### 1.3 剧集组与季

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/media/group/seasons/{episode_group}` | 查询剧集组季信息 |
| GET | `/media/groups/{tmdbid}` | 查询媒体剧集组列表 |
| GET | `/media/seasons` | 查询媒体季信息 |

### 1.4 分类

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/media/category/config` | 获取分类策略配置 |
| POST | `/media/category/config` | 保存分类策略配置 |
| GET | `/media/category` | 查询自动分类配置 |

---

## 2. 搜索

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/search/` | 搜索媒体资源（聚合多站点） |

---

## 3. TMDB

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/tmdb/seasons/{tmdbid}` | 查询 TMDB 所有季信息 |
| GET | `/tmdb/similar/{tmdbid}/{type_name}` | 查询类似电影/电视剧 |
| GET | `/tmdb/recommend/{tmdbid}/{type_name}` | 查询 TMDB 推荐 |
| GET | `/tmdb/credits/{tmdbid}/{type_name}` | 查询 TMDB 演职员表 |
| GET | `/tmdb/images/{tmdbid}` | 查询 TMDB 图片 |

---

## 4. 豆瓣

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/douban/person/{person_id}` | 人物详情 |
| GET | `/douban/person/credits/{person_id}` | 人物参演作品 |
| GET | `/douban/recognize` | 豆瓣媒体识别 |
| GET | `/douban/search` | 豆瓣搜索 |
| GET | `/douban/{doubanid}` | 豆瓣媒体详情 |

---

## 5. Bangumi（动漫元数据）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/bangumi/credits/{bangumiid}` | 查询 Bangumi 演职员表 |
| GET | `/bangumi/recommend/{bangumiid}` | 查询 Bangumi 推荐 |

---

## 6. 订阅

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/subscribe/` | 查询所有订阅 |
| POST | `/subscribe/` | 新增订阅 |
| GET | `/subscribe/{subscribe_id}` | 查询单个订阅 |
| PUT | `/subscribe/{subscribe_id}` | 更新订阅 |
| DELETE | `/subscribe/{subscribe_id}` | 删除订阅 |
| GET | `/subscribe/check` | 检查订阅是否存在 |
| DELETE | `/subscribe/history/{history_id}` | 删除订阅历史 |

---

## 7. 下载

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/download/` | 查询正在下载的任务 |
| POST | `/download/` | 添加下载任务 |
| GET | `/download/history` | 查询下载历史 |

---

## 8. 整理（Transfer）

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/transfer/name` | 查询整理后的名称 |
| GET | `/transfer/` | 查询整理历史 |
| POST | `/transfer/` | 手动整理 |
| DELETE | `/transfer/{transfer_id}` | 删除整理记录 |

---

## 9. 媒体服务器

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/mediaserver/` | 查询媒体服务器状态 |

---

## 10. 插件

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/plugin/` | 获取插件列表 |
| GET | `/plugin/{plugin_id}` | 获取插件详情 |
| PUT | `/plugin/{plugin_id}` | 更新插件配置 |
| GET | `/plugin/form/{plugin_id}` | 获取插件表单 |
| GET | `/plugin/market` | 获取插件市场列表 |
| POST | `/plugin/install/{plugin_id}` | 安装插件 |
| DELETE | `/plugin/{plugin_id}` | 卸载插件 |

---

## 11. 仪表盘与发现

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | `/dashboard/` | 获取仪表盘数据 |
| GET | `/discover/` | 获取发现页数据 |
| GET | `/discover/{tmdbid}` | 获取媒体发现详情 |
| GET | `/recommend/` | 获取推荐内容 |

---

## 12. 其他通用端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/login/access-token` | 登录获取 Token |
| GET | `/user/` | 用户相关操作 |
| GET/POST | `/mfa/` | 多因素认证 |
| GET/POST | `/site/` | 站点管理 |
| GET/POST | `/message/` | 消息管理 |
| POST | `/webhook/` | Webhook 接收 |
| GET/POST | `/history/` | 历史记录 |
| GET/POST | `/system/` | 系统设置 |
| GET/POST | `/notification/` | 通知渠道配置 |
| GET/POST | `/llm/` | LLM 配置与对话 |
| GET/POST | `/storage/` | 存储管理 |
| GET/POST | `/workflow/` | 工作流管理 |
| GET/POST | `/torrent/` | 种子管理 |
| POST | `/mcp/` | MCP 协议端点 |
| GET/POST | `/openai/v1/` | OpenAI 兼容 API |
| GET/POST | `/anthropic/v1/` | Anthropic 兼容 API |

---

## 13. 动漫（/anime）

> 数据源：Bangumi / AniList

### 13.1 刮削与搜索

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/anime/scrape` | `title`(必填), `year`(可选) | 刮削动漫元数据 |
| GET | `/anime/scrape/{source}/{source_id}` | `source`: 数据源, `source_id`: 源ID | 通过数据源ID刮削 |
| GET | `/anime/search` | `query`(必填), `page`, `size` | 搜索动漫 |

**返回值示例：**
```json
{
  "success": true,
  "data": { "id": 123, "title": "...", "year": 2024, ... }
}
```

### 13.2 季番日历

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/anime/calendar` | `year`, `season`(spring/summer/autumn/winter) | 获取动漫开播日历 |
| GET | `/anime/seasonal` | `year`(必填), `season`(必填), `limit` | 获取季番列表 |

### 13.3 剧集

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/anime/{anime_id}/episodes` | `anime_id`: 动漫ID | 获取剧集列表 |
| GET | `/anime/episodes/{episode_id}` | `episode_id`: 剧集ID | 获取单集详情 |

### 13.4 分类与排行

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/anime/genres` | 无 | 获取动漫分类列表 |
| GET | `/anime/ranking` | `rank_type`(all/tv/movie/ova), `limit` | 动漫排行榜 |

### 13.5 统计

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/anime/stats/year` | `year`(必填) | 年度统计（四季度分别统计） |
| GET | `/anime/stats/genre` | 无 | 分类统计（Top10分类作品数） |

---

## 14. 音乐（/music）

> 数据源：MusicBrainz / Spotify / AudD

### 14.1 刮削与搜索

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/music/scrape` | `title`(必填), `artist`(可选), `album`(可选), `year`(可选) | 刮削音乐元数据 |
| GET | `/music/search` | `query`(必填), `page`, `size` | 搜索音乐 |
| GET | `/music/album/{album_id}` | `album_id`: MusicBrainz Release Group ID | 获取专辑详情 |
| GET | `/music/artist/{artist_id}` | `artist_id`: MusicBrainz Artist ID | 获取艺术家详情 |

### 14.2 音频识别与标签

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| POST | `/music/recognize` | `file_path`(必填,音频文件绝对路径) | 音频指纹识别（自动解密加密格式） |
| POST | `/music/tag` | `file_path`(必填), `title`(必填), `artist`, `album`, `year` | 写入音频标签 |
| POST | `/music/batch/tag` | 请求体: `[{"file_path":"...", "title":"...", ...}]` | 批量写入音频标签 |

**支持的格式：**
- 标准格式：MP3、FLAC、WAV、OGG、M4A、AAC
- 自动解密格式：NCM、QMC0/QMC3/QMC4/MGG/MFLAC/QMCFLAC/QMCOGG、KGM/KGMA/VPR/KWM、XM

**recognize 返回值示例：**
```json
{
  "success": true,
  "data": { "title": "...", "artist": "...", "album": "..." },
  "decrypted_path": "/path/to/decrypted.flac"
}
```

---

## 15. 短剧（/shortdrama）

> 数据源：抖音 / 快手 / 微视

### 15.1 刮削与搜索

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/shortdrama/scrape` | `title`(必填), `platform`(douyin/kuaishou/weishi), `creator` | 刮削短剧元数据 |
| GET | `/shortdrama/scrape/url` | `url`(必填,短剧播放链接) | 通过URL刮削短剧 |
| GET | `/shortdrama/search` | `query`(必填), `platform`, `page`, `size` | 搜索短剧 |
| POST | `/shortdrama/batch/scrape` | 请求体: `["标题1", "标题2"]`, `platform`(Query) | 批量刮削短剧 |

### 15.2 平台

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/shortdrama/platforms` | 无 | 获取支持的平台列表 |
| GET | `/shortdrama/trending/{platform}` | `platform`: 平台ID, `limit` | 获取平台热门短剧 |

### 15.3 创作者

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/shortdrama/creator/{creator_id}` | `creator_id`, `platform`(可选) | 获取创作者详情 |
| GET | `/shortdrama/creator/{creator_id}/works` | `creator_id`, `platform`, `page`, `size` | 获取创作者作品列表 |

### 15.4 统计与下载

| 方法 | 路径 | 参数 | 说明 |
|------|------|------|------|
| GET | `/shortdrama/stats/platform` | `platform`(可选) | 平台统计（各平台热门数量） |
| GET | `/shortdrama/stats/creator` | `platform`(可选) | 创作者统计（聚合去重） |
| GET | `/shortdrama/download` | `url`(必填) | 下载短剧视频文件 |

---

## 通用错误响应格式

```json
{
  "detail": "错误描述信息"
}
```

HTTP 状态码遵循标准语义：`200` 成功、`400` 请求参数错误、`404` 未找到、`500` 服务器内部错误。
