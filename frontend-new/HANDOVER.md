# 风水RAG前端重写 - AI交接文档

## 当前状态

### 已完成
1. ✅ 创建Next.js项目 `E:/工作区/rag_system/rag_system_pro/frontend-new/`
2. ✅ 安装所有依赖（npm install 已完成）
3. ✅ 创建配置文件：package.json, tsconfig.json, next.config.ts, tailwind.config.ts, postcss.config.mjs
4. ✅ 创建UI组件（components/ui/）：button, input, card, badge, tabs, textarea, avatar, separator, label
5. ✅ 创建globals.css（绿色主题）
6. ✅ 创建lib/utils.ts（cn函数）
7. ✅ 创建types/index.ts（完整类型定义）
8. ✅ 创建lib/api/client.ts（完整API客户端，含SSE流式处理）
9. ✅ 创建stores/auth-store.ts（认证状态）
10. ✅ 创建stores/chat-store.ts（聊天状态）
11. ✅ 创建components/theme-provider.tsx
12. ✅ 创建app/layout.tsx（根布局）
13. ✅ 创建app/page.tsx（首页聊天界面，完整功能）
14. ✅ 创建app/auth/login/page.tsx（登录注册页面）

### 待完成
1. ⏳ 修复构建问题（Next.js 15 + React 19兼容性）
2. ⏳ 创建管理员页面（app/admin/knowledge/）
3. ⏳ 构建部署到服务器

## 项目结构（当前状态）

```
E:/工作区/rag_system/rag_system_pro/frontend-new/
├── app/
│   ├── globals.css         ✅
│   ├── layout.tsx          ✅
│   ├── page.tsx            ✅ (完整聊天界面)
│   └── auth/login/page.tsx ✅ (登录注册)
├── components/
│   ├── ui/                 ✅ (9个组件)
│   └── theme-provider.tsx  ✅
├── lib/
│   ├── utils.ts            ✅
│   └── api/client.ts       ✅ (完整API客户端)
├── stores/
│   ├── auth-store.ts       ✅
│   └── chat-store.ts       ✅
├── types/index.ts          ✅
├── package.json            ✅
├── tsconfig.json           ✅
├── tailwind.config.ts      ✅
├── next.config.ts          ✅ (需要配置basePath)
└── HANDOVER.md             ✅ (本文件)
```

## 后端API信息

### 基础配置
- 后端路径: `/rag/api/`
- 后端代码: `E:/工作区/rag_system/rag_system_pro/backend/`

### API端点
```
认证:
- POST /auth/login      → {username, password} → {token: {access_token, refresh_token}}
- POST /auth/register   → {username, password, email?} → {message}
- POST /auth/refresh    → {refresh_token} → {access_token, refresh_token}

聊天:
- POST /chat/ask        → {question, history} → {answer, sources, context_used}
- POST /chat/ask/stream → SSE流式响应
- POST /chat/ask/public → 公开问答（无需认证）

知识库:
- GET  /knowledge/status   → {documents, chunks, last_update}
- POST /knowledge/upload   → FormData(file) → {message}
- POST /knowledge/rebuild  → {message}
```

### 默认用户
- 管理员: admin / admin123
- 用户: user / user123

## 关键实现要点

### 1. API客户端 (lib/api/client.ts)
```typescript
const BASE_URL = '/rag/api'
const TOKEN_KEY = 'rag_access_token'

// 需要实现:
// - fetch with Bearer Token
// - 401自动刷新Token
// - SSE流式响应处理
```

### 2. 状态管理 (stores/)
使用Zustand:
- auth-store.ts: 用户认证状态、Token管理
- chat-store.ts: 消息历史、加载状态

### 3. 聊天组件 (components/chat/)
- ChatInterface: 主容器
- MessageList: 消息列表
- MessageItem: 单条消息（Markdown渲染）
- ChatInput: 输入框
- SourceDisplay: 参考来源展示

### 4. 流式响应处理
```typescript
async function streamChat(question: string, history: Message[]) {
  const response = await fetch('/rag/api/chat/ask/stream', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify({ question, history })
  })

  const reader = response.body?.getReader()
  const decoder = new TextDecoder()

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    const chunk = decoder.decode(value)
    // 解析 SSE: "data: {...}\n\n"
    // 处理 content, sources, [DONE]
  }
}
```

## 部署信息

### 服务器
- IP: 42.193.116.137
- 用户: ubuntu
- 密码: 22524368041HHbbjj!!
- SSH脚本: `E:/工作区/masyun-homepage/scripts/ssh_exec.py`

### Nginx配置
已配置在 `/etc/nginx/sites-enabled/masyun.conf`:
```nginx
# RAG API
location ^~ /rag/api/ {
    proxy_pass http://127.0.0.1:8001/api/;
    # ...
}

# RAG Frontend (需要更新)
location ^~ /rag/ {
    alias /var/www/rag-frontend/dist/;
    try_files $uri $uri/ /rag/index.html;
}
```

### 部署流程
1. `npm run build` 生成静态文件到 `out/` 目录
2. 使用paramiko上传到服务器 `/var/www/rag-frontend/dist/`
3. 测试 https://www.masyun.site/rag/

## 参考文件

### 知识共享平台（UI风格参考）
- 位置: `E:/工作区/knowledge-share-platform/`
- 参考文件:
  - app/layout.tsx (ThemeProvider)
  - app/page.tsx (页面结构)
  - components/ui/ (更多组件)

### 现有Vue前端（功能参考）
- 位置: `E:/工作区/rag_system/rag_system_pro/frontend/`
- 参考文件:
  - src/services/api.ts (API调用)
  - src/components/ (组件结构)

## 下一步操作

1. 创建 `types/index.ts` - 定义API响应类型
2. 创建 `lib/api/client.ts` - API客户端
3. 创建 `stores/auth-store.ts` - 认证状态
4. 创建 `stores/chat-store.ts` - 聊天状态
5. 创建 `components/layout/header.tsx` - 导航栏
6. 创建 `components/theme-provider.tsx` - 主题切换
7. 创建 `app/layout.tsx` - 根布局
8. 创建 `app/page.tsx` - 首页（聊天界面）
9. 创建 `app/auth/login/page.tsx` - 登录页面
10. 创建 `components/chat/` - 聊天组件
11. 构建测试
12. 部署

## 注意事项

1. Next.js使用 `output: 'export'` 静态导出，不支持API Routes
2. 所有API调用都是客户端fetch
3. basePath是 `/rag`，所有路由都在这个路径下
4. 主题使用next-themes，与知识共享平台一致
5. 需要安装@radix-ui相关依赖（已在package.json中）
