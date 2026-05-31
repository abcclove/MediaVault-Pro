# MediaVault Pro 变更日志

## v2.13.1-1 (2026-05-30)

### 新增模块

#### 动漫模块（Anime）

- 基于 Bangumi / AniList 的完整动漫媒体管理功能
- 动漫元数据刮削（`/anime/scrape`）：支持按标题/年份刮削及按数据源 ID 直刮
- 动漫搜索（`/anime/search`）：Bangumi 多关键词搜索，支持分页
- 季番日历（`/anime/calendar`）：按年份/季节（春夏秋冬）获取开播日历
- 季番列表（`/anime/seasonal`）：按年份+季节精确拉取季番
- 剧集管理：获取动漫剧集列表（`/anime/{id}/episodes`）及单集详情（`/anime/episodes/{id}`）
- 分类系统（`/anime/genres`）：获取全部分类
- 排行榜（`/anime/ranking`）：按 all/tv/movie/ova 类型排行
- 年度统计（`/anime/stats/year`）：四季度汇总统计，含各季作品数及 Top 列表
- 分类统计（`/anime/stats/genre`）：Top10 分类作品数量统计
- 订阅源支持：萌番（MioGAN）、动漫花园（DMHY）、Nyaa RSS
- 技术实现：
  - `app/chain/anime.py`：AnimeChain 业务逻辑层
  - `app/api/endpoints/anime.py`：17 个 REST 端点
  - `app/schemas/types.py`：MediaType.ANIME 枚举值

#### 音乐模块（Music）

- 基于 MusicBrainz / Spotify / AudD 的完整音乐管理功能
- 音乐元数据刮削（`/music/scrape`）：按标题/艺术家/专辑/年份刮削
- 音乐搜索（`/music/search`）：MusicBrainz 搜索，支持分页
- 专辑详情（`/music/album/{id}`）：MusicBrainz Release Group ID 查询
- 艺术家详情（`/music/artist/{id}`）：MusicBrainz Artist ID 查询
- 音频指纹识别（`/music/recognize`）：通过 AudD API 以音频指纹匹配曲目信息
- 音频标签写入（`/music/tag`）：单曲元数据写入音频文件 ID3/FLAC 标签
- 批量标签写入（`/music/batch/tag`）：批量处理多首曲目
- 加密格式自动解密：支持 NCM / QMC0 / QMC3 / QMC4 / MGG / MFLAC / QMCFLAC / QMCOGG / KGM / KGMA / VPR / KWM / XM 格式
- 支持标准格式：MP3 / FLAC / WAV / OGG / M4A / AAC
- 技术实现：
  - `app/chain/music.py`：MusicChain 业务逻辑层
  - `app/api/endpoints/music.py`：8 个 REST 端点
  - `app/modules/decrypt.py`：加密格式自动解密模块（auto_decrypt / is_encrypted）
  - `app/schemas/types.py`：MediaType.MUSIC 枚举值

#### 短剧模块（Short Drama）

- 基于抖音 / 快手 / 微视的多平台短剧管理功能
- 短剧元数据刮削（`/shortdrama/scrape`）：按标题/平台/创作者刮削
- URL 直接刮削（`/shortdrama/scrape/url`）：自动识别平台并提取元数据
- 短剧搜索（`/shortdrama/search`）：多平台搜索，支持平台限定
- 平台管理（`/shortdrama/platforms`）：获取所有支持的平台列表
- 热门短剧（`/shortdrama/trending/{platform}`）：各平台热门排行
- 创作者详情（`/shortdrama/creator/{id}`）：创作者信息查询
- 创作者作品（`/shortdrama/creator/{id}/works`）：作品列表，分页
- 批量刮削（`/shortdrama/batch/scrape`）：批量处理多条短剧
- 平台统计（`/shortdrama/stats/platform`）：各平台热门数量汇总
- 创作者统计（`/shortdrama/stats/creator`）：去重聚合所有创作者作品数
- 视频下载（`/shortdrama/download`）：通过播放链接下载短剧视频
- 技术实现：
  - `app/chain/shortdrama.py`：ShortDramaChain 业务逻辑层
  - `app/api/endpoints/shortdrama.py`：14 个 REST 端点
  - `app/schemas/types.py`：MediaType.SHORT_DRAMA 枚举值

### 新增 API 数据源集成

| API | 模块 | 用途 |
|-----|------|------|
| MusicBrainz API | 音乐 | 专辑/艺术家元数据刮削与搜索 |
| Spotify API | 音乐 | 补充元数据与推荐 |
| AudD API | 音乐 | 音频指纹识别 |
| Bangumi API | 动漫 | 元数据刮削、搜索、季番日历、排行榜 |
| AniList API | 动漫 | 补充元数据 |
| 抖音 API | 短剧 | 短剧元数据刮削与搜索 |
| 快手 API | 短剧 | 短剧元数据刮削与搜索 |
| 微视 API | 短剧 | 短剧元数据刮削 |

### 新增依赖

- `musicbrainzngs==0.7.1`：MusicBrainz Python 客户端
- `spotipy==2.23.0`：Spotify Web API 客户端
- `douyin-api==0.1.0`：抖音 API 封装
- `kuaishou-api==0.1.0`：快手 API 封装
- `pycryptodome==3.20.0`：加密格式解密（NCM AES-128）
- `mutagen==1.47.0`：音频标签读写
- `pydub==0.25.1`：音频格式处理

### 新增路由注册

在 `app/api/apiv1.py` 中注册了三条新路由前缀：

```python
api_router.include_router(music.router, prefix="/music", tags=["music"])
api_router.include_router(anime.router, prefix="/anime", tags=["anime"])
api_router.include_router(shortdrama.router, prefix="/shortdrama", tags=["shortdrama"])
```

### 生命周期钩子补充

- 启动阶段：动漫/音乐/短剧模块的数据源连接初始化
- 调度任务：季番日历定时更新、热门短剧定时刷新
- 关闭阶段：连接池与缓存清理

### 配置扩展

- 新增环境变量 18 项（详见 `.env.example`），覆盖三大新模块的数据源认证与订阅源配置
- 新增通知渠道支持：飞书（`lark-oapi`）、Bark、Server酱、PushDeer、Gotify

---

## 基于版本

本项目 Fork 自 **MoviePilot-V2**，基于其 v2.x 版本进行扩展。MoviePilot-V2 原项目提供：

- 电影/电视剧 TMDB + 豆瓣双源刮削
- 种子自动识别与下载
- 文件自动整理与硬链接
- 插件系统
- 多站点聚合搜索
- 通知系统
- Web UI 管理面板

MediaVault Pro 在原项目基础上主要扩展：动漫 / 音乐 / 短剧三大媒体类型支持。
