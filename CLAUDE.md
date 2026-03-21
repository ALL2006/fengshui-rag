# 风水 RAG 系统项目指令

> 此文件供 Claude Code 自动读取，包含项目的所有关键信息
> 最后更新：2026-03-21

---

## 项目概述

这是一个**生产级 RAG（检索增强生成）系统**，用于风水知识问答。
- **在线地址**：https://www.masyun.site/rag/
- **状态**：已部署上线，持续开发中

---

## 服务器信息

### 连接方式
| 项目 | 值 |
|------|-----|
| IP | 42.193.116.137 |
| 域名 | www.masyun.site |
| 用户 | ubuntu |
| 密码 | 22524368041HHbbjj!! |
| SSH 脚本 | `E:/工作区/masyun-homepage/scripts/ssh_exec.py` |

### 使用 SSH 脚本执行命令
```python
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "你的命令"
```

### 服务器目录结构
| 项目 | 路径 |
|------|------|
| 项目根目录 | `/var/www/rag/` |
| 前端源代码 | `/var/www/rag/frontend-new/` |
| 后端源代码 | `/var/www/rag/backend/` |
| 静态文件 | `/var/www/rag-frontend/dist/` |
| 知识库 | `/var/www/rag/knowledge_base/` |
| 向量数据库 | `/var/www/rag/chroma_db/` |

### 服务状态
- 后端运行在 **8001** 端口，使用 PM2 管理
- Nginx 配置在 `/etc/nginx/sites-enabled/masyun.conf`

---

## 技术栈

| 层级 | 技术 |
|------|------|
| 前端 | Next.js 15 + React 19 + TypeScript + Tailwind CSS |
| 后端 | FastAPI + Python 3.12 |
| 嵌入 | 智谱 AI Embedding-3 (2048维) |
| LLM | DeepSeek API |
| 向量库 | ChromaDB |
| 稀疏检索 | BM25 + jieba |
| 状态管理 | Zustand |

---

## 本地项目结构

```
E:/工作区/rag_system/rag_system_pro/
├── frontend-new/           # 前端代码（Next.js 15）⭐ 当前使用
│   ├── app/                # 页面路由
│   ├── components/         # UI 组件
│   ├── lib/api/client.ts   # API 客户端
│   ├── stores/             # Zustand 状态
│   ├── HANDOVER.md         # 前端交接文档
│   └── upload_to_server.py # 上传脚本
├── backend/                # 后端代码（FastAPI）
│   ├── app/
│   │   ├── api/endpoints/  # API 路由
│   │   ├── services/       # 业务逻辑
│   │   └── main.py         # 入口
│   └── requirements.txt
├── docs/                   # 项目文档
│   ├── AI_HANDOVER_V2.md   # 主交接文档
│   ├── ISSUE_LOG.md        # 问题解决日志
│   └── ...
├── knowledge_base/         # 知识库文档
├── chroma_db/              # 向量数据库
├── CLAUDE.md               # 本文件
└── README.md
```

---

## 前端部署流程

### 方式一：本地修改后上传
```bash
# 1. 本地修改代码
# 2. 提交到 git
cd E:/工作区/rag_system/rag_system_pro/frontend-new
git add . && git commit -m "your message" && git push origin main

# 3. 上传到服务器（使用 Python 脚本）
python upload_to_server.py

# 4. 在服务器构建
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "cd /var/www/rag/frontend-new && npm run build"

# 5. 部署到 nginx
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "rm -rf /var/www/rag-frontend/dist/* && cp -r /var/www/rag/frontend-new/out/* /var/www/rag-frontend/dist/"
```

### 方式二：服务器直接构建
```bash
# 1. 本地提交推送
# 2. 服务器拉取（需要 token）
# 3. 服务器构建部署
```

---

## 后端操作

### 重启后端服务
```bash
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "pm2 restart knowledge-share"
```

### 查看后端日志
```bash
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "pm2 logs knowledge-share --lines 50"
```

### 重建知识库
```bash
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "cd /var/www/rag/backend && source ../venv/bin/activate && python rebuild_knowledge.py"
```

---

## API 信息

### 基础路径
- 前端调用：`/rag/api/`
- 后端监听：`http://127.0.0.1:8001/api/`

### 主要端点
```
认证：
POST /auth/login      → {username, password} → {user, token}
POST /auth/register   → {username, password} → {message}

聊天：
POST /chat/ask        → {question} → {answer, sources}
POST /chat/ask/stream → SSE 流式响应

知识库：
GET  /knowledge/status   → {documents, chunks}
POST /knowledge/upload   → FormData(file)
POST /knowledge/rebuild  → {message}
```

### 默认用户
| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| user | user123 | 用户 |

---

## Git 仓库

| 项目 | 值 |
|------|-----|
| 平台 | Gitee |
| 地址 | https://gitee.com/haobinjun/fengshui-rag.git |
| 分支 | main |
| Token | 0499a541de0dd3925a6012849589df61 |

---

## 开发规范

### 代码同步原则
**三段代码保持同步**：本地仓库 → 远程 Git → 服务器代码
- 不要直接在服务器上修改代码
- 所有修改在本地完成 → 提交 git → 同步到服务器

### 文档更新
遇到问题时，更新 `docs/ISSUE_LOG.md` 记录解决方案

### 前端注意事项
- Next.js 使用 `output: 'export'` 静态导出
- `basePath` 是 `/rag`
- 不支持 API Routes，所有 API 调用是客户端 fetch

---

## 常见任务速查

### 检查服务器状态
```bash
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "free -h && df -h / && pm2 list"
```

### 测试网站可访问性
```bash
curl -I https://www.masyun.site/rag/
```

### 查看前端构建产物
```bash
python "E:/工作区/masyun-homepage/scripts/ssh_exec.py" "ls -la /var/www/rag-frontend/dist/"
```

---

## 已完成功能

- [x] 管理员页面（app/admin/knowledge/）
  - 知识库状态展示
  - 文档上传
  - 知识库重建
  - 任务进度监控
- [x] 递归语义切分
  - 基于文档结构的智能分割
  - 语义边界检测
  - 多层级递归处理

## 待启用功能

- [ ] **Rerank 重排序**（代码已就绪，需服务器内存 ≥4GB）
  - 支持 BGE 本地模型 / Cohere API
  - 预期提升检索准确率 5-10%
  - 启用方式：安装 `sentence-transformers` 并设置 `RERANK_ENABLED=True`

---

## 相关文档

需要详细信息时参考：
- `docs/AI_HANDOVER_V2.md` - 完整交接文档
- `frontend-new/HANDOVER.md` - 前端详细文档
- `docs/ISSUE_LOG.md` - 问题解决记录
- `README.md` - 项目概述
