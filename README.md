# MediaVault Pro
# 基于 MoviePilot-V2 Fork 二次开发的全能媒体管理平台

## 支持的媒体类型

| 类型 | 识别 | 刮削 | 订阅 | 播放 |
|------|:--:|:--:|:--:|:--:|
| 电影 Movie | ✅ | ✅ | ✅ | ✅ |
| 电视剧 TV | ✅ | ✅ | ✅ | ✅ |
| 动漫 Anime | ✅ | ✅ | ✅ | ✅ |
| 音乐 Music | ✅ | ✅ | ✅ | ✅ |
| 短剧 Short Drama | ✅ | ✅ | ✅ | ✅ |

## 快速开始

```bash
# 克隆仓库
git clone https://github.com/your-org/MediaVault_Pro.git
cd MediaVault_Pro

# 配置环境变量
cp .env.example .env
# 编辑 .env 填入 API Keys

# Docker 部署
docker-compose up -d
```

## 项目结构

基于 MoviePilot-V2 架构，`app/` 核心层原封不动，新增模块在 `app/modules/` 下扩展。

## 设计原则

- **只增不改**：MoviePilot-V2 原有功能（插件系统、站点管理、订阅下载）100% 保留
- **类型可扩展**：MediaType 枚举支持动态注册
- **责任链调度**：ScrapeChain / IdentifyChain / SubscribeChain 统一调度
- **事件驱动**：所有关键节点发出事件，支持自定义订阅处理
