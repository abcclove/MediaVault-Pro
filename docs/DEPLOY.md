# MediaVault Pro 部署文档

## 1. Docker 部署（推荐）

### 1.1 镜像构建

项目根目录包含多阶段 Dockerfile（`docker/Dockerfile`），可直接构建：

```bash
# 在项目根目录执行
docker build -t mediavault-pro:latest -f docker/Dockerfile .
```

### 1.2 使用 Docker Compose

创建 `docker-compose.yml`：

```yaml
version: '3.8'
services:
  mediavault:
    image: mediavault-pro:latest
    container_name: mediavault-pro
    ports:
      - "3000:3000"
    volumes:
      - ./config:/config
      - ./data:/data
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:password@postgres:5432/mediavault
      - REDIS_URL=redis://redis:6379/0
      - TMDB_API_KEY=${TMDB_API_KEY}
      - SECRET_KEY=${SECRET_KEY}
      - DEBUG=false
      - LOG_LEVEL=INFO
    depends_on:
      - postgres
      - redis
    restart: unless-stopped

  postgres:
    image: postgres:16-alpine
    container_name: mediavault-db
    environment:
      - POSTGRES_USER=user
      - POSTGRES_PASSWORD=password
      - POSTGRES_DB=mediavault
    volumes:
      - ./pgdata:/var/lib/postgresql/data
    restart: unless-stopped

  redis:
    image: redis:7-alpine
    container_name: mediavault-redis
    restart: unless-stopped
```

启动：

```bash
docker-compose up -d
```

### 1.3 Docker 镜像内建组件

镜像内置了以下组件，无需额外安装或配置：

- Nginx（反向代理 + 静态文件服务）
- FFmpeg（音频处理）
- Playwright Chromium（浏览器自动化）
- rclone（远程存储挂载）
- cron（定时任务）

镜像暴露端口 `3000`，配置文件挂载到 `/config`。

---

## 2. 直接部署

### 2.1 系统要求

- Python 3.11 或更高版本
- PostgreSQL 14+
- Redis 6+
- FFmpeg（`ffmpeg` 命令需在 PATH 中可用）

### 2.2 安装步骤

```bash
# 1. 克隆项目
git clone <repo-url> MediaVault_Pro
cd MediaVault_Pro

# 2. 创建虚拟环境
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

# 3. 安装 Python 依赖
pip install -r requirements.txt

# 4. 配置环境变量
cp .env.example .env
nano .env  # 编辑配置
```

### 2.3 数据库初始化

```bash
# 确保 PostgreSQL 中已创建对应数据库
alembic upgrade head
```

### 2.4 启动服务

```bash
# 开发模式
uvicorn app.main:app --host 0.0.0.0 --port 3000 --reload

# 生产模式（推荐使用 Gunicorn + Uvicorn workers）
gunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:3000
```

### 2.5 前端部署

前端为 Vue.js SPA，构建产物位于 `public/` 目录。直接部署时需额外配置 Nginx 指向该目录（参见第 3 节）。

---

## 3. 环境变量配置说明

完整环境变量列表（参见 `.env.example`）：

### 基础设施

| 变量 | 说明 | 示例 |
|------|------|------|
| `DATABASE_URL` | PostgreSQL 连接字符串 | `postgresql+asyncpg://user:password@localhost:5432/mediavault` |
| `REDIS_URL` | Redis 连接字符串 | `redis://localhost:6379/0` |

### 电影/电视剧数据源

| 变量 | 说明 |
|------|------|
| `TMDB_API_KEY` | TMDB API 密钥（https://www.themoviedb.org/settings/api） |

### 动漫数据源

| 变量 | 说明 |
|------|------|
| `BANGUMI_ACCESS_TOKEN` | Bangumi OAuth Access Token |
| `ANILIST_CLIENT_ID` | AniList API Client ID |
| `ANILIST_CLIENT_SECRET` | AniList API Client Secret |

### 音乐数据源

| 变量 | 说明 |
|------|------|
| `MUSICBRAINZ_APP_NAME` | MusicBrainz 应用名称（默认 `MediaVault_Pro`） |
| `MUSICBRAINZ_APP_VERSION` | MusicBrainz 应用版本号 |
| `AUDD_API_KEY` | AudD 音频指纹识别 API Key |
| `SPOTIFY_CLIENT_ID` | Spotify API Client ID |
| `SPOTIFY_CLIENT_SECRET` | Spotify API Client Secret |

### 短剧数据源

| 变量 | 说明 |
|------|------|
| `DOUYIN_COOKIE` | 抖音 Cookie（用于 API 请求认证） |
| `KUAISHOU_COOKIE` | 快手 Cookie（用于 API 请求认证） |

### 动漫订阅源

| 变量 | 说明 |
|------|------|
| `MIOGAN_RSS_URL` | 萌番 RSS 订阅地址 |
| `DMHY_RSS_URL` | 动漫花园 RSS 订阅地址 |
| `NYAA_RSS_URL` | Nyaa RSS 订阅地址 |

### 音乐订阅源

| 变量 | 说明 |
|------|------|
| `LASTFM_API_KEY` | Last.fm API Key |
| `LASTFM_SHARED_SECRET` | Last.fm Shared Secret |

### 通知渠道（可选）

| 变量 | 说明 |
|------|------|
| `TELEGRAM_BOT_TOKEN` | Telegram Bot Token |
| `TELEGRAM_CHAT_ID` | Telegram Chat ID |
| `WECHAT_CORP_ID` | 企业微信 Corp ID |
| `WECHAT_CORP_SECRET` | 企业微信 Corp Secret |
| `WECHAT_AGENT_ID` | 企业微信 Agent ID |
| `BARK_URL` | Bark 推送 URL |
| `SERVERCHAN_KEY` | Server酱 Key |
| `PUSHDEER_KEY` | PushDeer Key |
| `GOTIFY_URL` | Gotify 服务地址 |
| `GOTIFY_TOKEN` | Gotify Token |

### 其他

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `SECRET_KEY` | JWT 签名密钥（生产环境务必修改） | `change-me-to-a-random-string` |
| `DEBUG` | 调试模式开关 | `false` |
| `LOG_LEVEL` | 日志级别 | `INFO` |

---

## 4. Nginx 反向代理配置

直接部署时，需要配置 Nginx 将前端静态文件与后端 API 统一代理。

```nginx
server {
    listen 80;
    server_name mediavault.example.com;

    # 前端静态文件
    root /path/to/MediaVault_Pro/public;
    index index.html;

    # API 反向代理
    location /api/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket（如需要）
    location /ws/ {
        proxy_pass http://127.0.0.1:3000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }

    # SPA fallback
    location / {
        try_files $uri $uri/ /index.html;
    }

    # 上传大小限制
    client_max_body_size 100m;
}
```

Docker 部署时镜像已内置 Nginx，无需额外配置。

---

## 5. 常见问题排查

### 5.1 数据库连接失败

```
sqlalchemy.exc.OperationalError: could not connect to server
```

- 确认 PostgreSQL 服务已启动
- 检查 `DATABASE_URL` 配置是否正确（用户名/密码/主机/端口）
- Docker 部署时确保 `postgres` 服务在 `mediavault` 之前就绪

### 5.2 音乐模块报错

```
ModuleNotFoundError: No module named 'musicbrainzngs'
```

完整安装所有可选依赖：

```bash
pip install -r requirements.txt
```

如需音频解密功能，确认 `pycryptodome` 已安装。

### 5.3 FFmpeg 未找到

音乐模块的音频处理依赖 FFmpeg：

```bash
# Ubuntu/Debian
sudo apt install ffmpeg

# macOS
brew install ffmpeg

# Windows
# 下载 https://ffmpeg.org/download.html 并添加到 PATH
```

### 5.4 动漫刮削返回 404

- 确认 Bangumi Access Token 已配置（`BANGUMI_ACCESS_TOKEN`）
- 检查动漫标题是否正确（建议使用日文原名或中文译名）
- 可尝试使用 `/anime/scrape/{source}/{source_id}` 通过 Bangumi Subject ID 直接刮削

### 5.5 短剧刮削失败

- 确认 `DOUYIN_COOKIE` 或 `KUAISHOU_COOKIE` 已正确配置
- Cookie 可能已过期，需重新获取
- 部分短剧可能已下架或限制访问

### 5.6 前端页面空白

- 确认 `public/` 目录下存在 `index.html`
- Docker 部署：确认镜像构建时前端产物已正确下载
- 直接部署：检查 Nginx `root` 路径指向正确

### 5.7 端口冲突

默认端口 `3000`。如需修改：

- 直接部署：启动时指定 `--port` 参数
- Docker 部署：修改 `docker-compose.yml` 中的 `ports` 映射
