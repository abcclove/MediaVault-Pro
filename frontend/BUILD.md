# MediaVault Pro 前端构建说明

## 环境要求

| 依赖项 | 版本要求 | 说明 |
|--------|----------|------|
| Node.js | >= 18.0.0 (推荐 20 LTS) | JavaScript 运行时 |
| npm | >= 9.0.0 | 包管理器（随 Node.js 附带） |

验证环境：
```bash
node --version   # 应输出 v18.x 或 v20.x
npm --version    # 应输出 9.x 或更高
```

## 安装依赖

```bash
cd frontend
npm install
```

首次安装约需 2-5 分钟，依赖包会安装到 `frontend/node_modules/`。

## 开发模式

```bash
cd frontend
npm run dev
```

启动 Vite 开发服务器，默认监听 `http://localhost:5173`。
特性：
- 热模块替换 (HMR)：修改源码后浏览器自动刷新
- API 代理：开发服务器自动将 `/api/*` 请求代理到后端 (默认 `http://localhost:3001`)
- TypeScript 类型检查

可用的开发命令：
```bash
npm run dev           # 启动开发服务器
npm run lint          # ESLint 代码检查
npm run format        # Prettier 代码格式化
npm run type-check    # TypeScript 类型检查（无发射）
```

## 生产构建

```bash
cd frontend
npm run build
```

构建产物输出到 `frontend/dist/`。构建过程：
1. TypeScript 编译与类型检查
2. Vite 打包（代码分割、Tree Shaking、压缩混淆）
3. 静态资源处理（CSS 提取、图片优化、哈希命名）

构建完成后，需将 `dist/` 内容复制到项目根目录的 `public/` 目录供后端服务：

```bash
# Windows
xcopy /E /Y frontend\dist\* public\

# Linux/macOS
cp -r frontend/dist/* public/
```

也可以使用项目提供的构建脚本：
```bash
# 构建并自动部署到 public/
npm run build:deploy
```

## dist 目录结构说明

```
dist/
├── index.html              # 应用入口 HTML
├── assets/                 # 静态资源
│   ├── css/                # 提取的 CSS 文件（含哈希命名）
│   │   ├── index-abc123.css
│   │   └── ...
│   ├── js/                 # 编译后的 JavaScript 文件
│   │   ├── index-xyz789.js # 主入口 chunk
│   │   ├── vendor-*.js     # 第三方库 chunk
│   │   └── ...
│   └── images/             # 图片资源
│       └── ...
└── favicon.ico             # 网站图标
```

关键说明：
- 所有 JS/CSS 文件名包含内容哈希，用于缓存破坏
- `index.html` 通过 `<script>` 和 `<link>` 标签引用对应的哈希文件
- 生产环境下 SPA 路由由后端 `public/index.html` 回退处理（参见 `app/factory.py` 中的 SPA fallback）

## 如何新增页面路由

### 1. 创建页面组件

在 `frontend/src/views/` 下创建新页面文件，例如 `PlayerView.vue`：

```vue
<template>
  <div class="player-page">
    <h1>视频播放</h1>
    <!-- 页面内容 -->
  </div>
</template>

<script setup lang="ts">
// 页面逻辑
</script>
```

### 2. 注册路由

编辑 `frontend/src/router/index.ts`，添加路由条目：

```typescript
{
  path: '/player',
  name: 'Player',
  component: () => import('@/views/PlayerView.vue'),
  meta: { title: '视频播放', requiresAuth: true }
}
```

### 3. 添加导航入口（可选）

编辑 `frontend/src/layouts/` 中的导航菜单配置，添加侧边栏或顶栏菜单项：

```typescript
{
  path: '/player',
  title: '播放器',
  icon: 'play-circle',
}
```

### 4. 验证

```bash
npm run dev
# 访问 http://localhost:5173/player 确认新页面正常渲染
```

## 技术栈

| 类别 | 技术 | 版本 |
|------|------|------|
| 框架 | Vue 3 | ^3.4 |
| 构建工具 | Vite | ^5.x |
| 语言 | TypeScript | ^5.x |
| 状态管理 | Pinia | ^2.x |
| 路由 | Vue Router | ^4.x |
| CSS 框架 | Tailwind CSS | ^3.x |
| UI 组件 | 自研组件库 | — |
| HTTP 客户端 | Axios | ^1.x |
