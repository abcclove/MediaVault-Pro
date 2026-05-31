# MediaVault Pro

全能媒体管理平台 —— 基于 MoviePilot-V2 Fork 二次开发。

## 项目简介

MediaVault Pro 是一站式媒体资产管理中心，覆盖电影、电视剧、动漫、音乐、短剧五大媒体类型的元数据刮削、媒体搜索、订阅下载、自动化整理等全生命周期管理。项目在 MoviePilot-V2 基础上扩展了动漫（Bangumi/AniList）、音乐（MusicBrainz/Spotify）、短剧（抖音/快手/微视）等模块，提供统一的 Web 管理界面与 REST API。

### 支持的媒体类型

| 类型 | 数据源 | 说明 |
|------|--------|------|
| 电影 | TMDB、豆瓣 | 元数据刮削、搜索、订阅、季/组信息 |
| 电视剧 | TMDB、豆瓣 | 剧集组、季信息、分集刮削 |
| 动漫 | Bangumi、AniList、萌番、动漫花园、Nyaa | 季番日历、排行榜、剧集列表、分类统计 |
| 音乐 | MusicBrainz、Spotify、AudD | 专辑/艺术家刮削、音频指纹识别、加密格式解密、批量标签写入 |
| 短剧 | 抖音、快手、微视 | 多平台刮削、热门排行、创作者作品、视频下载 |

## 技术栈

- **后端**：Python 3.11+ / FastAPI 0.109+ / SQLAlchemy 2.0 (async) / Pydantic 2.5 / Redis 5.0
- **前端**：Vue.js（基于 MoviePilot-Frontend）
- **数据库**：PostgreSQL (asyncpg) + Alembic 迁移
- **调度**：APScheduler 3.10
- **日志**：Loguru
- **认证**：JWT (python-jose) + Passlib + bcrypt

## 快速开始

### 环境要求

- Python 3.11 或更高版本
- PostgreSQL 14+
- Redis 6+
- FFmpeg（音乐模块音频处理）

### 安装步骤

1. 克隆项目并进入目录：

```bash
git clone <repo-url> MediaVault_Pro
cd MediaVault_Pro
```

2. 创建并激活虚拟环境：

```bash
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/macOS
```

3. 安装依赖：

```bash
pip install -r requirements.txt
```

4. 配置环境变量：

```bash
cp .env.example .env
# 编辑 .env 文件，填入数据库、API Key 等配置
```

5. 初始化数据库：

```bash
alembic upgrade head
```

6. 启动服务：

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 3000
```

### 访问

- Web 界面：`http://localhost:3000`
- API 文档：`http://localhost:3000/docs`（Swagger UI）

## 目录结构

```
MediaVault_Pro/
├── app/
│   ├── api/              # API 层（端点定义、依赖注入）
│   │   ├── apiv1.py      # 路由汇总注册
│   │   └── endpoints/    # 各模块端点（media/anime/music/shortdrama 等）
│   ├── chain/            # 业务逻辑链（每个媒体类型的核心处理逻辑）
│   ├── core/             # 核心模块（配置、事件、安全、元数据识别）
│   ├── db/               # 数据库模型与操作
│   ├── helper/           # 辅助工具（目录管理、订阅辅助等）
│   ├── modules/          # 功能模块（解密、刮削、识别等）
│   ├── plugins/          # 插件系统
│   ├── schemas/          # Pydantic 数据模型
│   ├── startup/          # 启动初始化
│   ├── utils/            # 通用工具函数
│   ├── agent/            # AI Agent 子系统
│   ├── workflow/         # 工作流引擎
│   └── main.py           # FastAPI 应用入口
├── config/               # 配置文件
├── database/             # 数据库迁移脚本
├── docker/               # Docker 部署相关（Dockerfile/Nginx/entrypoint）
├── frontend/             # 前端源码
├── public/               # 前端构建产物
├── scripts/              # 工具脚本
├── skills/               # AI 技能定义
├── tests/                # 测试用例
├── .env.example          # 环境变量模板
├── pyproject.toml        # 项目元数据与依赖声明
├── requirements.txt      # Python 依赖锁定
├── setup.py              # 安装配置
└── version.py            # 版本号定义
```

## 主要功能

### 电影/电视剧

- TMDB / 豆瓣双源元数据刮削
- 种子/文件名称自动识别媒体信息
- 搜索、订阅、下载、自动整理
- 剧集组与季信息查询
- 分类策略配置

### 动漫

- Bangumi / AniList 刮削与搜索
- 季番日历与列表（春/夏/秋/冬）
- 全类型/TV/电影/OVA 排行榜
- 剧集列表与单集详情
- 年度统计与分类统计
- 萌番 / 动漫花园 / Nyaa 订阅源支持

### 音乐

- MusicBrainz 元数据刮削与搜索
- 专辑详情 / 艺术家详情
- 音频指纹识别（AudD）
- 音频标签写入（单曲/批量）
- 加密格式自动解密（NCM/QMC/KGM/KWM/VPR/XM）
- 支持格式：MP3/FLAC/WAV/OGG/M4A/AAC 及上述加密格式

### 短剧

- 抖音 / 快手 / 微视多平台刮削
- URL 直接提取元数据
- 平台热门短剧排行
- 创作者详情与作品列表
- 批量刮削
- 平台统计与创作者统计
- 视频下载

### 通用功能

- 插件系统（可扩展）
- 多通知渠道（Telegram/企业微信/Bark/Server酱/PushDeer/Gotify/飞书）
- AI Agent 集成（LLM 对话、工具调用）
- OpenAI / Anthropic 兼容 API
- MCP 协议支持
- 工作流引擎

## 许可证

MIT License

本项目基于 MoviePilot-V2 (MIT) 进行二次开发。感谢原项目作者 jxxghp 及所有贡献者。
