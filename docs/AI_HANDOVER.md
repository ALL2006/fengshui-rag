# AI 对接文档 - RAG 系统项目

> 本文档供下一个 AI 开发者接手项目使用

---

## 一、项目概述

### 1.1 项目目标

构建一个**生产级 RAG（检索增强生成）系统**，用于风水知识问答，最终部署到服务器通过网站提供访问。

### 1.2 技术栈

| 层级 | 技术选型 |
|------|----------|
| 后端框架 | FastAPI (Python 3.12) |
| 嵌入模型 | 智谱 AI Embedding-3 (2048维) |
| LLM | DeepSeek Chat |
| 向量数据库 | ChromaDB |
| 认证 | JWT |
| 前端 | Vue 3 + Vite |
| 部署 | Nginx + Systemd |

### 1.3 服务器信息

| 项目 | 值 |
|------|-----|
| 操作系统 | Linux Ubuntu |
| 内存 | 2GB |
| CPU | 2核 |
| 域名 | https://www.masyun.site |
| 目标端口 | 8001（RAG 系统） |

---

## 二、项目结构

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
│   │   │   ├── embedding.py    # 智谱 AI 嵌入 ✅
│   │   │   ├── vector_store.py # ChromaDB ✅
│   │   │   ├── rag_pipeline.py # RAG 管道 (增强版)
│   │   │   ├── document_processor.py  # 文档处理
│   │   │   ├── bm25_retriever.py     # BM25 稀疏检索 ✅ NEW
│   │   │   ├── hybrid_retriever.py   # 混合检索 ✅ NEW
│   │   │   ├── query_rewriter.py     # 查询改写 ✅ NEW
│   │   │   ├── hyde.py              # HyDE 假设文档嵌入 ✅ NEW
│   │   │   ├── ragas_evaluator.py   # RAGAS 评估 ✅ NEW
│   │   │   └── cache.py        # Redis 缓存
│   │   └── main.py             # 入口文件
│   ├── venv/                   # Python 虚拟环境
│   ├── .env                    # 环境变量 ⚠️ 包含 API Key
│   ├── requirements.txt        # 依赖
│   └── rebuild_knowledge.py    # 知识库重建脚本
│
├── frontend/                   # 前端代码（Vue 3）
├── deploy/                     # 部署配置
│   ├── nginx.conf              # Nginx 配置
│   ├── rag-api.service         # Systemd 服务
│   └── deploy.sh               # 部署脚本
│
├── docs/                       # 文档
│   ├── RAG_OPTIMIZATION_PLAN.md  # 优化方案 ⭐
│   └── AI_HANDOVER.md          # 本文档
│
├── chroma_db/                  # 向量数据库（已重建）
└── REFACTOR_SUMMARY.md         # 重构总结
```

---

## 三、当前状态

### 3.1 已完成 ✅

| 功能 | 状态 | 说明 |
|------|------|------|
| JWT 认证 | ✅ | 登录/注册/刷新 Token |
| 智谱嵌入 | ✅ | Embedding-3, 2048维 |
| ChromaDB | ✅ | 45文档, 560块 |
| 知识库重建 | ✅ | 使用智谱 API |
| API 端点 | ✅ | /api/auth, /api/chat, /api/knowledge |
| 健康检查 | ✅ | /health |
| **BM25 检索** | ✅ | 基于 jieba 分词的稀疏检索 |
| **混合检索** | ✅ | BM25 + 向量加权融合 / RRF |
| **查询改写** | ✅ | 扩展/分解/澄清/多查询生成 |
| **HyDE** | ✅ | 假设文档嵌入增强检索 |
| **RAGAS 评估** | ✅ | 忠实度/相关性/精确度/召回 |

### 3.2 待优化 ⏳

详见 `docs/RAG_OPTIMIZATION_PLAN.md`

| 优先级 | 任务 | 预期提升 |
|--------|------|----------|
| **P0** | 递归语义切分 | +15% |
| **P0** | Rerank 重排序 | +20% |

### 3.3 已知问题 ⚠️

1. **ChromaDB 实例冲突**：重启服务器时可能报错，需要完全停止旧进程
2. **bcrypt 版本警告**：passlib 和新版 bcrypt 不兼容，但不影响功能
3. **端口冲突**：8001 端口被占用时需要换端口

---

## 四、关键配置

### 4.1 环境变量 (.env)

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

# 路径配置
KNOWLEDGE_BASE_PATH=E:\工作区\rag_system\知识库
VECTOR_DB_PATH=E:\工作区\rag_system\rag_system_pro\chroma_db

# JWT
JWT_SECRET_KEY=rag-system-secret-key-change-in-production-2024
```

### 4.2 知识库路径

- 原始文档：`E:\工作区\rag_system\知识库\`
- 秘课内容：4 个 docx 文件
- 系统课程：41 个 docx 文件

### 4.3 默认用户

| 用户名 | 密码 | 角色 |
|--------|------|------|
| admin | admin123 | 管理员 |
| user | user123 | 普通用户 |

---

## 五、快速启动

### 5.1 本地测试

```bash
# 进入项目目录
cd "E:/工作区/rag_system/rag_system_pro/backend"

# 激活虚拟环境
# Windows: venv\Scripts\activate
# Linux: source venv/bin/activate

# 启动服务器
python -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# 测试健康检查
curl http://127.0.0.1:8001/health

# 测试登录
curl -X POST http://127.0.0.1:8001/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"admin","password":"admin123"}'
```

### 5.2 重建知识库

```bash
cd "E:/工作区/rag_system/rag_system_pro/backend"
python rebuild_knowledge.py
```

---

## 六、API 文档

### 6.1 认证 API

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
  "user": {"username": "admin", "role": "admin", ...},
  "token": {
    "access_token": "eyJ...",
    "refresh_token": "eyJ...",
    "token_type": "bearer",
    "expires_in": 86400
  }
}
```

### 6.2 聊天 API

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
  "context_used": true
}
```

### 6.3 知识库 API

| 端点 | 方法 | 说明 | 认证 |
|------|------|------|------|
| `/api/knowledge/status` | GET | 状态 | ✅ |
| `/api/knowledge/upload` | POST | 上传文档 | ✅ 管理员 |
| `/api/knowledge/rebuild` | POST | 重建索引 | ✅ 管理员 |

---

## 七、下一步任务

### 7.1 立即任务（P0）

**任务 1：实现递归语义切分**

文件：`backend/app/services/document_processor.py`

```python
# 需要安装
pip install llama-index-core llama-index-embeddings-openai

# 参考代码
from llama_index.core.node_parser import SemanticSplitterNodeParser
```

**任务 2：添加 Rerank 重排序**

新建文件：`backend/app/services/reranker.py`

```python
# 需要安装
pip install FlagEmbedding

# 使用 bge-reranker-base
from FlagEmbedding import FlagReranker
```

### 7.2 后续任务（P1）

1. 实现混合检索（BM25 + 向量）
2. 添加查询改写功能
3. 集成 RAGAS 评估

### 7.3 部署任务

1. 本地测试通过
2. 上传到服务器 `/var/www/rag/`
3. 配置 Nginx 子路径 `/rag/`
4. 启动 Systemd 服务

---

## 八、注意事项

### 8.1 服务器资源

- 内存只有 2GB，不要安装大型本地模型
- 嵌入使用智谱 API（在线），不要用本地 BGE-M3
- 如果要添加 Reranker，使用轻量的 `bge-reranker-base`（400MB）

### 8.2 端口冲突

- 服务器 8000 端口已被「文旅财报智能体」占用
- RAG 系统使用 8001 端口

### 8.3 API Key 安全

- 生产环境请更换所有 API Key
- 更换 JWT_SECRET_KEY

---

## 九、参考文档

| 文档 | 路径 |
|------|------|
| 优化方案 | `docs/RAG_OPTIMIZATION_PLAN.md` |
| 重构总结 | `REFACTOR_SUMMARY.md` |
| 部署指南 | `部署指南.md` |

---

## 十、服务器连接信息

### 10.1 服务器基本信息

| 项目 | 值 |
|------|-----|
| 域名 | https://www.masyun.site |
| 公网 IP | 42.193.116.137 |
| 操作系统 | Linux Ubuntu |
| 内存 | 2GB |
| CPU | 2核 |

### 10.2 SSH 连接

| 项目 | 值 |
|------|-----|
| 主机 | 42.193.116.137 |
| 用户名 | ubuntu |
| 密码 | 22524368041HHbbjj!! |
| 连接命令 | `ssh ubuntu@42.193.116.137` |

### 10.3 通过 Python 连接（推荐）

项目中已有封装好的 SSH 脚本：

**路径**：`E:\工作区\masyun-homepage\scripts\ssh_exec.py`

```python
#!/usr/bin/env python3
"""服务器命令执行脚本"""
import paramiko
import sys

sys.stdout.reconfigure(encoding='utf-8')

HOST = '42.193.116.137'
USER = 'ubuntu'
PASSWORD = '22524368041HHbbjj!!'

def run_ssh_command(cmd):
    """执行SSH命令并返回输出"""
    ssh = paramiko.SSHClient()
    ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

    try:
        ssh.connect(HOST, username=USER, password=PASSWORD, timeout=30)
        stdin, stdout, stderr = ssh.exec_command(cmd)
        output = stdout.read().decode('utf-8')
        error = stderr.read().decode('utf-8')
        ssh.close()
        return output, error
    except Exception as e:
        return "", str(e)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        cmd = " ".join(sys.argv[1:])
    else:
        cmd = input("输入命令: ")

    output, error = run_ssh_command(cmd)
    if output:
        print(output)
    if error:
        print(f"[错误] {error}")
```

**使用方式**：
```bash
cd "E:/工作区/masyun-homepage/scripts"
python ssh_exec.py "ls -la /var/www/"
```

### 10.4 服务器上已有服务

| 服务 | 端口 | 说明 |
|------|------|------|
| Nginx | 80/443 | 反向代理 |
| 文旅财报智能体 | 8000 | 已运行 |
| PM2 | - | Node.js 进程管理 |

### 10.5 RAG 系统部署位置（规划）

| 项目 | 路径 |
|------|------|
| 代码目录 | `/var/www/rag/` |
| Nginx 子路径 | `/rag/` |
| API 地址 | `https://www.masyun.site/rag/api/` |

---

## 十一、代码仓库

| 项目 | 地址 |
|------|------|
| 主站代码 | https://gitee.com/haobinjun/masyun-homepage |
| 本地路径 | E:\工作区\masyun-homepage |

---

## 十二、其他资源

- 智谱 AI 文档：https://docs.bigmodel.cn/
- DeepSeek 文档：https://platform.deepseek.com/docs
- ChromaDB 文档：https://docs.trychroma.com/

---

**祝开发顺利！** 🚀
