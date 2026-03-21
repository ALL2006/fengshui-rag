# AI 对接文档 V2 - RAG 系统（风水知识问答）

> 文档版本：V2.1
> 更新时间：2026-03-21
> 状态：**已部署上线**

---

## 一、项目概述

### 1.1 项目目标

构建一个**生产级 RAG（检索增强生成）系统**，用于风水知识问答，部署到服务器通过网站提供访问。

### 1.2 技术栈

| 层级 | 技术选型 |
|------|----------|
| 后端框架 | FastAPI (Python 3.12) |
| 嵌入模型 | 智谱 AI Embedding-3 (2048维) |
| LLM | DeepSeek Chat |
| 向量数据库 | ChromaDB |
| 稀疏检索 | BM25 + jieba 分词 |
| 认证 | JWT |
| **前端** | **Next.js 15 + React 19 + TypeScript** |
| 部署 | Nginx + PM2 |

### 1.3 核心功能

| 功能 | 说明 |
|------|------|
| 混合检索 | BM25 + 向量检索加权融合 |
| 查询改写 | 扩展/分解/澄清/多查询生成 |
| HyDE | 假设文档嵌入增强检索 |
| RAGAS 评估 | 忠实度/相关性/精确度/召回评估 |
| JWT 认证 | 登录/注册/Token 刷新 |
| **异步任务** | **后台处理文档上传/知识库重建** |
| HyDE | 假设文档嵌入增强检索 |
| RAGAS 评估 | 忠实度/相关性/精确度/召回评估 |
| JWT 认证 | 登录/注册/Token 刷新 |

---

## 二、服务器信息

### 2.1 服务器基本信息

| 项目 | 值 |
|------|-----|
| 域名 | https://www.masyun.site |
| 公网 IP | 42.193.116.137 |
| 操作系统 | Linux Ubuntu |
| 内存 | 2GB |
| CPU | 2核 |

### 2.2 SSH 连接

| 项目 | 值 |
|------|-----|
| 主机 | 42.193.116.137 |
| 用户名 | ubuntu |
| 密码 | 22524368041HHbbjj!! |
| 连接命令 | `ssh ubuntu@42.193.116.137` |

### 2.3 服务器端口规划

| 服务 | 端口 | 说明 |
|------|------|------|
| Nginx | 80/443 | 反向代理 |
| 文旅财报智能体 | 8000 | 已运行 |
| **RAG 系统** | **8001** | 本项目 |

### 2.4 API Key 配置

| 服务 | Key | 用途 |
|------|-----|------|
| DeepSeek | `sk-37ae29e426bb4b50af0e55b83d0f2034` | LLM 生成 |
| 智谱 AI | `df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL` | 文本嵌入 |

> ⚠️ **生产环境请更换所有 API Key！**

---

## 三、项目结构

```
E:\工作区\rag_system\rag_system_pro\
│
├── backend/                    # 后端代码
│   ├── app/
│   │   ├── api/endpoints/      # API 路由
│   │   │   ├── auth.py         # 认证 API
│   │   │   ├── chat.py         # 聊天 API
│   │   │   └── knowledge.py    # 知识库 API
│   │   ├── core/
│   │   │   ├── config.py       # 配置管理
│   │   │   ├── security.py     # JWT + 密码
│   │   │   ├── exceptions.py   # 异常类
│   │   │   └── logger.py       # 日志系统
│   │   ├── middleware/
│   │   │   ├── auth_middleware.py  # JWT 验证
│   │   │   └── rate_limit.py       # 限流
│   │   ├── models/
│   │   │   ├── schemas.py      # Pydantic 模型
│   │   │   └── user.py         # 用户模型
│   │   ├── services/
│   │   │   ├── embedding.py         # 智谱 AI 嵌入
│   │   │   ├── vector_store.py      # ChromaDB
│   │   │   ├── rag_pipeline.py      # RAG 管道（增强版）
│   │   │   ├── document_processor.py # 文档处理
│   │   │   ├── bm25_retriever.py    # BM25 稀疏检索 ✨ NEW
│   │   │   ├── hybrid_retriever.py  # 混合检索 ✨ NEW
│   │   │   ├── query_rewriter.py    # 查询改写 ✨ NEW
│   │   │   ├── hyde.py              # HyDE ✨ NEW
│   │   │   ├── ragas_evaluator.py   # RAGAS 评估 ✨ NEW
│   │   │   └── cache.py             # Redis 缓存
│   │   └── main.py             # 入口文件
│   ├── venv/                   # Python 虚拟环境
│   ├── .env                    # 环境变量 ⚠️ 包含 API Key
│   ├── requirements.txt        # 依赖
│   ├── rebuild_knowledge.py    # 知识库重建脚本
│   └── test_p1_p2_features.py  # 功能测试脚本
│
├── frontend/                   # 前端代码（Vue 3）
├── deploy/                     # 部署配置
│   ├── nginx.conf              # Nginx 配置
│   ├── rag-api.service         # Systemd 服务
│   └── deploy.sh               # 部署脚本
│
├── chroma_db/                  # 向量数据库
│   ├── chroma.sqlite3          # ChromaDB 数据
│   └── bm25_index.pkl          # BM25 索引
│
├── docs/                       # 文档
│   ├── AI_HANDOVER.md          # 原始交接文档
│   ├── AI_HANDOVER_V2.md       # 本文档
│   ├── P1_P2_OPTIMIZATION_REPORT.md  # 优化报告
│   └── RAG_OPTIMIZATION_PLAN.md      # 优化方案
│
└── REFACTOR_SUMMARY.md         # 重构总结
```

---

## 四、当前状态

### 4.1 已完成 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| JWT 认证 | ✅ | 登录/注册/刷新 Token |
| 智谱嵌入 | ✅ | Embedding-3, 2048维 |
| ChromaDB | ✅ | 45文档, 560块 |
| BM25 索引 | ✅ | 280块, 9028词 |
| 知识库重建 | ✅ | 同时构建向量库和 BM25 |
| API 端点 | ✅ | /api/auth, /api/chat, /api/knowledge |
| 健康检查 | ✅ | /health |
| **混合检索** | ✅ | BM25 + 向量融合 |
| **查询改写** | ✅ | 扩展/分解/澄清/多查询 |
| **HyDE** | ✅ | 假设文档嵌入 |
| **RAGAS 评估** | ✅ | 质量评估 |
| **Next.js 15 前端** | ✅ | 登录/聊天/主题切换 |
| **服务器部署** | ✅ | https://www.masyun.site/rag/ |

### 4.2 待完成 ⏳

| 优先级 | 任务 | 说明 |
|--------|------|------|
| **P1** | 管理员页面 | 知识库管理界面 |
| **P0** | 递归语义切分 | +15% 效果提升 |
| **P0** | Rerank 重排序 | +20% 效果提升 |

### 4.3 已知问题 ⚠️

1. **ChromaDB 版本**：需要 >= 0.5.0
2. **bcrypt 警告**：passlib 和新版 bcrypt 不兼容，但不影响功能
3. **端口冲突**：8001 端口被占用时需要换端口

---

## 五、环境配置

### 5.1 环境变量 (.env)

```env
# 应用配置
API_HOST=0.0.0.0
API_PORT=8001

# DeepSeek LLM
DEEPSEEK_API_KEY=sk-37ae29e426bb4b50af0e55b83d0f2034
DEEPSEEK_API_BASE=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat

# 智谱 AI 嵌入
ZHIPU_API_KEY=df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL
ZHIPU_EMBEDDING_MODEL=embedding-3

# 路径配置（本地开发）
KNOWLEDGE_BASE_PATH=E:\工作区\rag_system\知识库
VECTOR_DB_PATH=E:\工作区\rag_system\rag_system_pro\chroma_db

# 路径配置（服务器部署）
# KNOWLEDGE_BASE_PATH=/var/www/rag/knowledge_base
# VECTOR_DB_PATH=/var/www/rag/chroma_db

# JWT
JWT_SECRET_KEY=rag-system-secret-key-change-in-production-2024

# Redis（可选）
REDIS_ENABLED=false
REDIS_HOST=localhost
REDIS_PORT=6379
```

### 5.2 知识库路径

- 原始文档：`E:\工作区\rag_system\知识库\`
- 秘课内容：4 个 docx 文件
- 系统课程：41 个 docx 文件

### 5.3 默认用户

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| user | user123 | 普通用户 |

---

## 六、快速启动

### 6.1 本地测试

```bash
# 进入项目目录
cd "E:/工作区/rag_system/rag_system_pro/backend"

# 激活虚拟环境
# Windows: venv\Scripts\activate
# Linux: source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务器
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# 测试健康检查
curl http://127.0.0.1:8001/health

# 测试登录
curl -X POST http://127.0.0.1:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 6.2 重建知识库

```bash
cd "E:/工作区/rag_system/rag_system_pro/backend"
python rebuild_knowledge.py
```

### 6.3 运行测试

```bash
cd "E:/工作区/rag_system/rag_system_pro/backend"
python test_p1_p2_features.py
```

---

## 七、API 文档

### 7.1 认证 API

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/auth/login` | POST | 登录 | ❌ |
| `/api/auth/register` | POST | 注册 | ❌ |
| `/api/auth/refresh` | POST | 刷新 Token | ❌ |

**登录示例**：
```json
// POST /api/auth/login
{
  "username": "admin",
  "password": "admin123"
}

// Response
{
  "user": {"username": "admin", "role": "admin"},
  "token": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 86400
  }
}
```

### 7.2 聊天 API

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/chat/ask` | POST | 提问 | ✅ |
| `/api/chat/ask/stream` | POST | 流式提问 | ✅ |

**提问示例**：
```json
// POST /api/chat/ask
// Header: Authorization: Bearer <token>
{
  "question": "什么是风水？"
}

// Response
{
  "success": true,
  "answer": "风水是...",
  "sources": [...],
  "context_used": true,
  "retrieval_mode": "hybrid"
}
```

### 7.3 知识库 API

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/knowledge/status` | GET | 状态 | ✅ |
| `/api/knowledge/upload` | POST | 上传文档 | ✅ 管理员 |
| `/api/knowledge/rebuild` | POST | 重建索引 | ✅ 管理员 |

---

## 八、服务器部署

### 8.1 部署路径规划

| 项目 | 路径 |
|------|------|
| 代码目录 | `/var/www/rag/` |
| 知识库 | `/var/www/rag/knowledge_base/` |
| 向量数据库 | `/var/www/rag/chroma_db/` |
| Nginx 子路径 | `/rag/` |
| API 地址 | `https://www.masyun.site/rag/api/` |

### 8.2 部署步骤

```bash
# 1. SSH 连接服务器
ssh ubuntu@42.193.116.137

# 2. 创建目录
sudo mkdir -p /var/www/rag
sudo chown ubuntu:ubuntu /var/www/rag

# 3. 克隆代码（从 Gitee）
cd /var/www/rag
git clone https://gitee.com/你的用户名/rag-system.git .

# 4. 创建虚拟环境
python3 -m venv venv
source venv/bin/activate

# 5. 安装依赖
pip install -r backend/requirements.txt

# 6. 复制知识库文档
# scp -r "E:/工作区/rag_system/知识库" ubuntu@42.193.116.137:/var/www/rag/knowledge_base

# 7. 配置环境变量
cd backend
cp .env.example .env
# 编辑 .env 修改路径和 API Key

# 8. 重建知识库
python rebuild_knowledge.py

# 9. 配置 Systemd 服务
sudo cp deploy/rag-api.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable rag-api
sudo systemctl start rag-api

# 10. 配置 Nginx
sudo cp deploy/nginx.conf /etc/nginx/sites-available/rag
sudo ln -s /etc/nginx/sites-available/rag /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### 8.3 Systemd 服务配置

`deploy/rag-api.service`:
```ini
[Unit]
Description=RAG API Service
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/var/www/rag/backend
ExecStart=/var/www/rag/venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8001
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

---

## 九、代码仓库

### 9.1 推荐方案：Gitee

| 项目 | 建议 |
|------|------|
| 平台 | Gitee（国内访问快） |
| 仓库名 | `rag-system` 或 `fengshui-rag` |
| 可见性 | 私有（包含 API Key） |

### 9.2 .gitignore 配置

```gitignore
# Python
__pycache__/
*.py[cod]
venv/
.env

# 数据文件（不要上传到 Git）
chroma_db/
*.pkl

# IDE
.idea/
.vscode/
*.swp

# 日志
logs/
*.log
```

### 9.3 初始化仓库

```bash
cd "E:/工作区/rag_system/rag_system_pro"

# 初始化 Git
git init

# 添加 .gitignore
# ... 创建 .gitignore 文件

# 首次提交
git add .
git commit -m "Initial commit: RAG system with P1/P2 optimizations"

# 关联 Gitee
git remote add origin https://gitee.com/你的用户名/rag-system.git
git push -u origin master
```

---

## 十、参考文档

| 文档 | 路径 |
|------|------|
| 本文档 | `docs/AI_HANDOVER_V2.md` |
| 原始交接 | `docs/AI_HANDOVER.md` |
| 优化报告 | `docs/P1_P2_OPTIMIZATION_REPORT.md` |
| 优化方案 | `docs/RAG_OPTIMIZATION_PLAN.md` |
| 重构总结 | `REFACTOR_SUMMARY.md` |

---

## 十一、其他资源

- 智谱 AI 文档：https://docs.bigmodel.cn/
- DeepSeek 文档：https://platform.deepseek.com/docs
- ChromaDB 文档：https://docs.trychroma.com/

---

**祝开发顺利！** 🚀
