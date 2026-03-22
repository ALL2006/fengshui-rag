# 风水RAG前端 - AI交接文档

> 文档版本：V2.0
> 更新时间：2026-03-21
> 状态：**已部署上线**

---

## 当前状态

### 已完成 ✅
1. ✅ 创建 Next.js 15 + React 19 + TypeScript 项目
2. ✅ 配置静态导出 (`output: 'export'`, `basePath: '/rag'`)
3. ✅ 创建 UI 组件库（shadcn/ui 风格）
4. ✅ 实现登录注册页面
5. ✅ 实现聊天主界面（支持 SSE 流式响应）
6. ✅ 实现完整 API 客户端（JWT 认证 + Token 刷新）
7. ✅ **修复 TypeScript 构建错误**（HeadersInit 类型问题）
8. ✅ **成功部署到服务器** https://www.masyun.site/rag/

### 待完成 ⏳
1. ⏳ 创建管理员页面（app/admin/knowledge/）- 知识库管理

---

## 项目结构

```
E:/工作区/rag_system/rag_system_pro/frontend-new/
├── app/
│   ├── globals.css          # 全局样式（绿色主题）
│   ├── layout.tsx           # 根布局（ThemeProvider）
│   ├── page.tsx             # 首页聊天界面
│   └── auth/login/page.tsx  # 登录注册页面
├── components/
│   ├── ui/                  # UI 组件（9个）
│   │   ├── button.tsx
│   │   ├── input.tsx
│   │   ├── card.tsx
│   │   ├── badge.tsx
│   │   ├── tabs.tsx
│   │   ├── textarea.tsx
│   │   ├── avatar.tsx
│   │   ├── separator.tsx
│   │   └── label.tsx
│   └── theme-provider.tsx   # 主题切换
├── lib/
│   ├── utils.ts             # 工具函数（cn）
│   └── api/client.ts        # API 客户端
├── stores/
│   ├── auth-store.ts        # 认证状态
│   └── chat-store.ts        # 聊天状态
├── types/index.ts           # TypeScript 类型定义
├── next.config.ts           # Next.js 配置
├── tailwind.config.ts       # Tailwind CSS 配置
├── postcss.config.mjs       # PostCSS 配置
├── tsconfig.json            # TypeScript 配置
├── package.json             # 依赖配置
└── .gitignore               # Git 忽略配置
```

---

## 技术栈

| 类别 | 技术 |
|------|------|
| 框架 | Next.js 15.5.14 |
| UI 库 | React 19.2.4 |
| 语言 | TypeScript 5.8.2 |
| 样式 | Tailwind CSS 3.4.19 |
| 状态管理 | Zustand 5.0.12 |
| UI 组件 | Radix UI + shadcn/ui 风格 |
| 主题 | next-themes 0.4.6 |
| 图标 | Lucide React |
| Markdown | react-markdown + remark-gfm |

---

## 已解决的问题

### 1. TypeScript HeadersInit 类型错误
**问题**：`headers['Authorization']` 报错 `Element implicitly has an 'any' type`
**原因**：HeadersInit 类型不支持索引赋值
**解决**：将 `HeadersInit` 改为 `Record<string, string>`

```typescript
// 修改前
const headers: HeadersInit = { ... }
headers['Authorization'] = `Bearer ${token}` // 报错

// 修改后
const headers: Record<string, string> = { ... }
headers['Authorization'] = `Bearer ${token}` // 正常
```

### 2. Next.js 15 + Google Fonts 兼容性
**问题**：`generate is not a function`
**原因**：Next.js 15 中 Google Fonts 的导入方式变化
**解决**：移除 Google Fonts，使用系统字体栈

```typescript
// 修改前
import { Inter } from "next/font/google"
const inter = Inter({ subsets: ["latin"] })

// 修改后
// 使用系统字体，在 globals.css 中定义 font-sans
```

### 3. Windows 本地 npm 安装 tailwindcss 失败
**问题**：`npm install` 后 tailwindcss 未被安装
**解决**：直接在服务器（Linux）上进行 `npm install` 和构建

---

## 后端 API 信息

### 基础配置
- 后端路径: `/rag/api/`
- 后端端口: 8001
- 后端代码: `E:/工作区/rag_system/rag_system_pro/backend/`

### API 端点

```
认证:
- POST /auth/login      → {username, password} → {user, token}
- POST /auth/register   → {username, password, email?} → {message}
- POST /auth/logout     → → {message}
- POST /auth/refresh    → {refresh_token} → {access_token, refresh_token}

聊天:
- POST /chat/ask        → {question, history?} → {answer, sources, context_used}
- POST /chat/ask/stream → SSE 流式响应
- POST /chat/ask/public → 公开问答（无需认证）

知识库:
- GET  /knowledge/status   → {documents, chunks, last_update}
- POST /knowledge/upload   → FormData(file) → {message}
- POST /knowledge/rebuild  → → {message}
```

### 默认用户
| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| user | user123 | 普通用户 |

---

## 部署信息

### 服务器
| 项目 | 值 |
|------|-----|
| IP | 42.193.116.137 |
| 域名 | www.masyun.site |
| 用户 | ubuntu |
| 密码 | 22524368041HHbbjj!! |
| SSH 脚本 | `E:/工作区/masyun-homepage/scripts/ssh_exec.py` |

### 部署路径
| 项目 | 路径 |
|------|------|
| 源代码 | `/var/www/rag/frontend-new/` |
| 静态文件 | `/var/www/rag-frontend/dist/` |
| 网站地址 | https://www.masyun.site/rag/ |

### 部署流程

```bash
# 1. 上传代码（使用 upload_to_server.py）
python frontend-new/upload_to_server.py

# 2. SSH 到服务器安装依赖并构建
cd /var/www/rag/frontend-new
npm install
npm run build

# 3. 复制构建产物到 nginx 目录
rm -rf /var/www/rag-frontend/dist/*
cp -r /var/www/rag/frontend-new/out/* /var/www/rag-frontend/dist/
```

### Nginx 配置
已配置在 `/etc/nginx/sites-enabled/masyun.conf`:

```nginx
# RAG API
location ^~ /rag/api/ {
    proxy_pass http://127.0.0.1:8001/api/;
    proxy_http_version 1.1;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
}

# RAG Frontend
location ^~ /rag/ {
    alias /var/www/rag-frontend/dist/;
    try_files $uri $uri/ /rag/index.html;
}
```

---

## 代码仓库

| 项目 | 值 |
|------|-----|
| 平台 | Gitee |
| 仓库 | https://gitee.com/haobinjun/fengshui-rag.git |
| 分支 | main |

### Git 提交记录

```
d9423fd - fix: 修复 TypeScript HeadersInit 类型错误
a5a8100 - feat: 添加 Next.js 15 前端项目
```

---

## 下一步开发

### 1. 管理员页面（app/admin/knowledge/）

需要实现：
- 知识库状态展示
- 文档上传功能
- 知识库重建功能

### 2. 可选优化

- 添加聊天历史记录
- 添加用户设置页面
- 添加深色模式优化
- 添加移动端适配

---

## 注意事项

1. **静态导出限制**：Next.js 使用 `output: 'export'`，不支持 API Routes 和服务端功能
2. **路径前缀**：`basePath` 是 `/rag`，所有路由都在这个路径下
3. **Token 存储**：使用 localStorage 存储 JWT Token
4. **主题**：使用 next-themes，与知识共享平台一致

---

## 相关文档

| 文档 | 路径 |
|------|------|
| 后端交接文档 | `docs/AI_HANDOVER_V2.md` |
| 项目 README | `README.md` |
| 优化报告 | `docs/P1_P2_OPTIMIZATION_REPORT.md` |
| 部署指南 | `部署指南.md` |

---

**祝开发顺利！** 🚀
