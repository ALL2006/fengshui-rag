# 玄学智能平台 - 技术架构设计

> 文档版本：V1.0
> 创建日期：2026-03-21
> 文档性质：技术架构设计文档

---

## 一、系统架构总览

### 1.1 整体架构

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              客户端层 (Client)                               │
│         Web (Next.js)    │    H5 (响应式)    │    小程序 (未来)              │
├─────────────────────────────────────────────────────────────────────────────┤
│                              网关层 (Gateway)                                │
│              Nginx (反向代理 + SSL + 负载均衡 + 静态资源)                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                              服务层 (Services)                               │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │
│  │   问答服务   │ │   工具服务   │ │   学习服务   │ │   用户服务   │       │
│  │   (QA)       │ │   (Tool)     │ │   (Learn)    │ │   (User)     │       │
│  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘       │
├─────────────────────────────────────────────────────────────────────────────┤
│                              AI 引擎层 (AI Engine)                           │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │
│  │   RAG 引擎   │ │   推理引擎   │ │   分析引擎   │ │   推荐引擎   │       │
│  │   (RAG)      │ │ (Reasoning)  │ │  (Analysis)  │ │(Recommendation)│     │
│  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘       │
├─────────────────────────────────────────────────────────────────────────────┤
│                              数据层 (Data)                                   │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────────┐       │
│  │   向量库     │ │   文档库     │ │   关系库     │ │   缓存层     │       │
│  │  (ChromaDB)  │ │ (PostgreSQL) │ │ (PostgreSQL) │ │   (Redis)    │       │
│  └──────────────┘ └──────────────┘ └──────────────┘ └──────────────┘       │
├─────────────────────────────────────────────────────────────────────────────┤
│                              外部服务 (External)                             │
│       DeepSeek API (LLM)    │    智谱 AI (Embedding)    │    OSS          │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 1.2 技术栈选型

| 层级 | 技术选型 | 说明 |
|------|----------|------|
| **前端** | Next.js 15 + React 19 + TypeScript | 当前已使用，保持一致 |
| **UI 组件** | Tailwind CSS + shadcn/ui | 现代、高效、可定制 |
| **状态管理** | Zustand | 轻量、简洁 |
| **后端** | FastAPI + Python 3.12 | 当前已使用，保持一致 |
| **ORM** | SQLAlchemy 2.0 | 异步支持，成熟稳定 |
| **数据库** | PostgreSQL + SQLite | PostgreSQL 生产环境，SQLite 开发测试 |
| **向量库** | ChromaDB | 当前已使用，保持一致 |
| **缓存** | Redis | 会话、热点数据缓存 |
| **LLM** | DeepSeek API | 成本低、效果好 |
| **Embedding** | 智谱 AI Embedding-3 | 当前已使用 |
| **部署** | Nginx + PM2 | 当前已使用 |

---

## 二、模块架构设计

### 2.1 后端模块结构

```
backend/
├── app/
│   ├── main.py                    # 应用入口
│   ├── core/
│   │   ├── config.py              # 配置管理
│   │   ├── database.py            # 数据库连接
│   │   ├── security.py            # 安全认证
│   │   └── dependencies.py        # 依赖注入
│   │
│   ├── api/
│   │   ├── endpoints/
│   │   │   ├── auth.py            # 认证接口
│   │   │   ├── chat.py            # 问答接口
│   │   │   ├── tools/
│   │   │   │   ├── bazi.py        # 八字接口
│   │   │   │   ├── liuyao.py      # 六爻接口
│   │   │   │   └── meihua.py      # 梅花接口
│   │   │   ├── knowledge.py       # 知识库接口
│   │   │   ├── learn.py           # 学习接口
│   │   │   └── user.py            # 用户接口
│   │   └── router.py
│   │
│   ├── services/
│   │   ├── rag/
│   │   │   ├── retriever.py       # 检索服务
│   │   │   ├── generator.py       # 生成服务
│   │   │   └── reranker.py        # 重排序服务
│   │   ├── reasoning/
│   │   │   ├── bazi_engine.py     # 八字推理
│   │   │   ├── liuyao_engine.py   # 六爻推理
│   │   │   └── rule_engine.py     # 规则引擎
│   │   ├── analysis/
│   │   │   └── analyzer.py        # 分析服务
│   │   └── recommendation/
│   │       └── recommender.py     # 推荐服务
│   │
│   ├── models/
│   │   ├── db_user.py             # 用户模型
│   │   ├── knowledge.py           # 知识模型
│   │   ├── case.py                # 案例模型
│   │   └── learning.py            # 学习模型
│   │
│   ├── repositories/
│   │   ├── user_repository.py
│   │   ├── knowledge_repository.py
│   │   └── case_repository.py
│   │
│   ├── schemas/
│   │   ├── request.py             # 请求模型
│   │   ├── response.py            # 响应模型
│   │   └── entities.py            # 实体模型
│   │
│   └── utils/
│       ├── calendar.py            # 历法转换
│       ├── bazi.py                # 八字计算
│       ├── liuyao.py              # 六爻计算
│       └── meihua.py              # 梅花计算
│
├── knowledge_base/                # 知识库文档
│   ├── raw/                       # 原始文档
│   ├── processed/                 # 处理后文档
│   └── metadata/                  # 元数据
│
├── chroma_db/                     # 向量数据库
│
└── requirements.txt
```

### 2.2 前端模块结构

```
frontend-new/
├── app/
│   ├── layout.tsx
│   ├── page.tsx                   # 首页
│   ├── chat/
│   │   └── page.tsx               # 问答页
│   ├── tools/
│   │   ├── bazi/
│   │   │   └── page.tsx           # 八字排盘
│   │   ├── liuyao/
│   │   │   └── page.tsx           # 六爻排盘
│   │   └── meihua/
│   │       └── page.tsx           # 梅花起卦
│   ├── learn/
│   │   ├── page.tsx               # 学习中心
│   │   ├── path/
│   │   │   └── page.tsx           # 学习路径
│   │   └── knowledge/
│   │       └── page.tsx           # 知识库浏览
│   ├── library/
│   │   ├── page.tsx               # 经典文献
│   │   └── [bookId]/
│   │       └── page.tsx           # 书籍详情
│   ├── cases/
│   │   └── page.tsx               # 案例库
│   └── user/
│       ├── page.tsx               # 个人中心
│       └── settings/
│           └── page.tsx           # 设置
│
├── components/
│   ├── ui/                        # 基础 UI 组件
│   ├── chat/                      # 问答组件
│   ├── tools/                     # 工具组件
│   │   ├── BaziChart.tsx          # 八字盘
│   │   ├── LiuyaoChart.tsx        # 六爻盘
│   │   └── MeihuaChart.tsx        # 梅花盘
│   ├── learn/                     # 学习组件
│   └── common/                    # 通用组件
│
├── lib/
│   ├── api/
│   │   ├── client.ts              # API 客户端
│   │   ├── chat.ts                # 问答 API
│   │   ├── tools.ts               # 工具 API
│   │   └── user.ts                # 用户 API
│   ├── utils/
│   │   ├── calendar.ts            # 历法工具
│   │   └── format.ts              # 格式化工具
│   └── hooks/
│       ├── useChat.ts             # 问答 Hook
│       └── useAuth.ts             # 认证 Hook
│
├── stores/
│   ├── chatStore.ts               # 问答状态
│   ├── userStore.ts               # 用户状态
│   └── learnStore.ts              # 学习状态
│
└── types/
    ├── chat.ts
    ├── tools.ts
    └── user.ts
```

---

## 三、核心引擎设计

### 3.1 RAG 引擎架构

```
┌─────────────────────────────────────────────────────────────────┐
│                         RAG Engine                               │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  用户查询                                                        │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────┐                                               │
│  │  Query       │  查询理解                                      │
│  │  Understanding│  • 意图识别                                   │
│  │              │  • 实体抽取                                    │
│  │              │  • 查询改写                                    │
│  └──────────────┘                                               │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐       │
│  │  语义检索    │    │  关键词检索  │    │  元数据过滤  │       │
│  │  (Vector)    │    │  (BM25)      │    │  (Filter)    │       │
│  └──────────────┘    └──────────────┘    └──────────────┘       │
│      │                     │                     │               │
│      └─────────────────────┼─────────────────────┘               │
│                            ▼                                     │
│                    ┌──────────────┐                              │
│                    │  融合排序    │                              │
│                    │  (RRF)       │                              │
│                    └──────────────┘                              │
│                            │                                     │
│                            ▼                                     │
│                    ┌──────────────┐                              │
│                    │  Reranker    │  重排序（可选）               │
│                    └──────────────┘                              │
│                            │                                     │
│                            ▼                                     │
│                    ┌──────────────┐                              │
│                    │  Context     │  上下文构建                  │
│                    │  Builder     │  • 来源组织                  │
│                    │              │  • 去重合并                   │
│                    └──────────────┘                              │
│                            │                                     │
│                            ▼                                     │
│                    ┌──────────────┐                              │
│                    │  LLM         │  生成回答                    │
│                    │  Generator   │  • 提示构建                  │
│                    │              │  • 流式输出                   │
│                    └──────────────┘                              │
│                            │                                     │
│                            ▼                                     │
│                        最终回答                                   │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.2 推理引擎架构

```
┌─────────────────────────────────────────────────────────────────┐
│                    Reasoning Engine                              │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  输入数据（如出生时间）                                           │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────┐                                               │
│  │  数据预处理  │                                               │
│  │  • 历法转换  │                                               │
│  │  • 格式校验  │                                               │
│  └──────────────┘                                               │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────────────────────────────────────────────┐       │
│  │              推理规则库                                │       │
│  │  ┌────────────┐ ┌────────────┐ ┌────────────┐        │       │
│  │  │ 五行规则   │ │ 十神规则   │ │ 格局规则   │        │       │
│  │  │ • 生克冲合 │ │ • 定义计算 │ │ • 判断逻辑 │        │       │
│  │  └────────────┘ └────────────┘ └────────────┘        │       │
│  │  ┌────────────┐ ┌────────────┐                       │       │
│  │  │ 神煞规则   │ │ 用神规则   │                       │       │
│  │  │ • 计算方法 │ │ • 选取逻辑 │                       │       │
│  │  └────────────┘ └────────────┘                       │       │
│  └──────────────────────────────────────────────────────┘       │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────┐                                               │
│  │  推理执行    │                                               │
│  │  • 规则匹配  │                                               │
│  │  • 顺序推理  │                                               │
│  │  • 结果验证  │                                               │
│  └──────────────┘                                               │
│      │                                                           │
│      ▼                                                           │
│  ┌──────────────┐                                               │
│  │  结果输出    │                                               │
│  │  • 结构化数据│                                               │
│  │  • 解释说明  │                                               │
│  │  • 来源引用  │                                               │
│  └──────────────┘                                               │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

### 3.3 推理规则示例

```python
# 八字推理规则示例

class BaziRules:
    """八字推理规则集合"""

    @staticmethod
    def determine_day_master_strength(chart):
        """
        判断日主强弱

        规则来源：《滴天髓》病药说
        """
        day_master = chart.day_master
        month_branch = chart.month_branch

        # 得令（月令）
        is_season = BaziRules.check_season(day_master, month_branch)

        # 得地（地支）
        ground_support = BaziRules.count_ground_support(chart, day_master)

        # 得势（天干）
        stem_support = BaziRules.count_stem_support(chart, day_master)

        # 综合判断
        score = is_season * 3 + ground_support * 2 + stem_support

        if score >= 5:
            return "身强", score
        else:
            return "身弱", score

    @staticmethod
    def determine_use_god(day_master, strength):
        """
        确定用神

        规则来源：《子平真诠》论用神
        """
        if strength == "身强":
            # 身强喜克泄耗
            return BaziRules.get_counter_elements(day_master)
        else:
            # 身弱喜生扶
            return BaziRules.get_support_elements(day_master)
```

---

## 四、数据流设计

### 4.1 问答流程数据流

```
用户输入问题
    │
    ▼
┌─────────────────┐
│ 前端            │
│ • 输入验证      │
│ • 发送请求      │
└─────────────────┘
    │
    ▼ HTTP POST /api/chat/ask
┌─────────────────┐
│ API 层          │
│ • 认证检查      │
│ • 参数校验      │
│ • 限流控制      │
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Chat Service    │
│ • 查询理解      │
│ • 调用 RAG      │
│ • 调用推理      │
└─────────────────┘
    │
    ├──────────────────┐
    ▼                  ▼
┌───────────┐    ┌───────────┐
│ Retriever │    │ Reasoning │
│ • 向量检索│    │ • 规则推理│
│ • 关键词  │    │ • 知识应用│
└───────────┘    └───────────┘
    │                  │
    └──────────────────┘
           │
           ▼
    ┌─────────────┐
    │ Generator   │
    │ • LLM 生成  │
    │ • 流式输出  │
    └─────────────┘
           │
           ▼ SSE Stream
    ┌─────────────┐
    │ 前端        │
    │ • 流式展示  │
    │ • 引用展示  │
    └─────────────┘
```

### 4.2 排盘流程数据流

```
用户输入出生信息
    │
    ▼
┌─────────────────┐
│ 前端            │
│ • 表单验证      │
│ • 历法选择      │
└─────────────────┘
    │
    ▼ HTTP POST /api/tools/bazi/chart
┌─────────────────┐
│ API 层          │
│ • 参数校验      │
│ • 日期格式化    │
└─────────────────┘
    │
    ▼
┌─────────────────┐
│ Bazi Service    │
│ • 历法转换      │
│ • 干支计算      │
│ • 调用推理引擎  │
└─────────────────┘
    │
    ├──────────────────┐
    ▼                  ▼
┌───────────┐    ┌───────────┐
│ Calendar  │    │ Reasoning │
│ • 公历转  │    │ Engine    │
│   农历    │    │ • 日主强弱│
│ • 节气    │    │ • 格局    │
│ • 干支    │    │ • 用神    │
└───────────┘    └───────────┘
    │                  │
    └──────────────────┘
           │
           ▼
    ┌─────────────┐
    │ 响应构建    │
    │ • 结构化盘面│
    │ • 分析结果  │
    │ • 保存历史  │
    └─────────────┘
           │
           ▼ JSON Response
    ┌─────────────┐
    │ 前端        │
    │ • 盘面渲染  │
    │ • 分析展示  │
    └─────────────┘
```

---

## 五、数据库设计

### 5.1 核心表结构

#### 用户表 (users)

```sql
CREATE TABLE users (
    id VARCHAR(36) PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL,
    email VARCHAR(100) UNIQUE,
    hashed_password VARCHAR(255) NOT NULL,
    role VARCHAR(20) DEFAULT 'USER',
    is_active BOOLEAN DEFAULT TRUE,
    membership_type VARCHAR(20) DEFAULT 'FREE',
    membership_expires_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_email ON users(email);
```

#### 知识库表 (knowledge_documents)

```sql
CREATE TABLE knowledge_documents (
    id VARCHAR(36) PRIMARY KEY,
    book_id VARCHAR(50) NOT NULL,
    book_title VARCHAR(100) NOT NULL,
    chapter INTEGER,
    section INTEGER,
    title VARCHAR(200),
    content_type VARCHAR(20) NOT NULL,  -- 原文/注释/解读/概念
    content TEXT NOT NULL,
    original_text TEXT,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_knowledge_book ON knowledge_documents(book_id);
CREATE INDEX idx_knowledge_type ON knowledge_documents(content_type);
```

#### 案例表 (cases)

```sql
CREATE TABLE cases (
    id VARCHAR(36) PRIMARY KEY,
    case_type VARCHAR(20) NOT NULL,  -- 八字/六爻/梅花
    source VARCHAR(100),  -- 来源书籍
    birth_data JSONB,  -- 出生信息（八字案例）
    divination_data JSONB,  -- 起卦信息（占卜案例）
    chart_data JSONB,  -- 排盘数据
    analysis TEXT NOT NULL,  -- 分析内容
    interpretation TEXT,  -- 解读
    tags TEXT[],  -- 标签
    difficulty VARCHAR(20),  -- 难度
    is_public BOOLEAN DEFAULT TRUE,
    created_by VARCHAR(36),  -- 创建用户
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cases_type ON cases(case_type);
CREATE INDEX idx_cases_source ON cases(source);
```

#### 学习记录表 (learning_records)

```sql
CREATE TABLE learning_records (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id),
    knowledge_id VARCHAR(36) REFERENCES knowledge_documents(id),
    progress INTEGER DEFAULT 0,  -- 0-100
    status VARCHAR(20) DEFAULT 'NOT_STARTED',  -- NOT_STARTED/IN_PROGRESS/COMPLETED
    score INTEGER,  -- 测验得分
    notes TEXT,  -- 用户笔记
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_learning_user ON learning_records(user_id);
CREATE INDEX idx_learning_knowledge ON learning_records(knowledge_id);
```

#### 排盘历史表 (chart_history)

```sql
CREATE TABLE chart_history (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) REFERENCES users(id),
    chart_type VARCHAR(20) NOT NULL,  -- 八字/六爻/梅花
    input_data JSONB NOT NULL,  -- 输入数据
    chart_data JSONB NOT NULL,  -- 排盘结果
    analysis_data JSONB,  -- 分析结果
    name VARCHAR(50),  -- 命名
    notes TEXT,  -- 备注
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_chart_user ON chart_history(user_id);
CREATE INDEX idx_chart_type ON chart_history(chart_type);
```

---

## 六、API 设计概要

### 6.1 API 路由规划

```
/api
├── /auth
│   ├── POST /login          # 登录
│   ├── POST /register       # 注册
│   ├── POST /refresh        # 刷新 Token
│   └── POST /logout         # 登出
│
├── /chat
│   ├── POST /ask            # 问答（流式）
│   ├── POST /ask/stream     # 问答（SSE）
│   └── GET /history         # 历史记录
│
├── /tools
│   ├── /bazi
│   │   ├── POST /chart      # 排盘
│   │   ├── POST /analyze    # 分析
│   │   └── GET /history     # 历史
│   ├── /liuyao
│   │   ├── POST /chart      # 排盘
│   │   ├── POST /analyze    # 解卦
│   │   └── GET /history     # 历史
│   └── /meihua
│       ├── POST /chart      # 起卦
│       ├── POST /analyze    # 解卦
│       └── GET /history     # 历史
│
├── /knowledge
│   ├── GET /books           # 书籍列表
│   ├── GET /books/{id}      # 书籍详情
│   ├── GET /search          # 知识搜索
│   └── GET /concepts        # 概念列表
│
├── /learn
│   ├── GET /paths           # 学习路径
│   ├── GET /progress        # 学习进度
│   └── POST /records        # 更新记录
│
├── /cases
│   ├── GET /list            # 案例列表
│   ├── GET /{id}            # 案例详情
│   └── POST /create         # 创建案例
│
└── /user
    ├── GET /profile         # 个人信息
    ├── PUT /profile         # 更新信息
    ├── GET /favorites       # 收藏列表
    └── GET /stats           # 使用统计
```

---

## 七、部署架构

### 7.1 当前部署架构

```
┌─────────────────────────────────────────────────────────────┐
│                      云服务器 (2核2G)                        │
│                                                             │
│  ┌─────────────────────────────────────────────────────┐   │
│  │                    Nginx (80/443)                    │   │
│  │   • SSL 终结                                         │   │
│  │   • 反向代理                                         │   │
│  │   • 静态资源                                         │   │
│  └─────────────────────────────────────────────────────┘   │
│                           │                                 │
│           ┌───────────────┴───────────────┐                │
│           ▼                               ▼                │
│  ┌─────────────────┐            ┌─────────────────┐        │
│  │  Frontend       │            │  Backend        │        │
│  │  (Static Files) │            │  (PM2 :8001)    │        │
│  │  /var/www/rag/  │            │  FastAPI        │        │
│  │  frontend-new/  │            │                 │        │
│  └─────────────────┘            └─────────────────┘        │
│                                          │                  │
│                                          ▼                  │
│                               ┌─────────────────┐          │
│                               │  Data           │          │
│                               │  • SQLite       │          │
│                               │  • ChromaDB     │          │
│                               │  • Knowledge    │          │
│                               └─────────────────┘          │
└─────────────────────────────────────────────────────────────┘
```

### 7.2 未来扩展架构

```
┌─────────────────────────────────────────────────────────────────────────┐
│                            CDN (静态资源)                                │
└─────────────────────────────────────────────────────────────────────────┘
                                    │
┌───────────────────────────────────┴─────────────────────────────────────┐
│                            负载均衡器                                    │
└─────────────────────────────────────────────────────────────────────────┘
                    │                                       │
        ┌───────────┴───────────┐               ┌───────────┴───────────┐
        ▼                       ▼               ▼                       ▼
┌───────────────┐       ┌───────────────┐  ┌───────────────┐  ┌───────────────┐
│   Web Server  │       │   Web Server  │  │  API Server   │  │  API Server   │
│   (Frontend)  │       │   (Frontend)  │  │   (Backend)   │  │   (Backend)   │
└───────────────┘       └───────────────┘  └───────────────┘  └───────────────┘
                                                   │
                    ┌──────────────────────────────┴──────────────┐
                    ▼                                              ▼
           ┌───────────────┐                              ┌───────────────┐
           │   PostgreSQL  │                              │     Redis     │
           │   (Primary)   │                              │    (Cache)    │
           └───────────────┘                              └───────────────┘
                    │
                    ▼
           ┌───────────────┐
           │  PostgreSQL   │
           │   (Replica)   │
           └───────────────┘

外部服务：
├── DeepSeek API (LLM)
├── 智谱 AI (Embedding)
└── OSS (文件存储)
```

---

## 八、安全设计

### 8.1 认证与授权

```
认证方式：JWT Token

Token 结构：
├── Access Token
│   ├── 有效期：2小时
│   ├── 存储：前端内存/localStorage
│   └── 用途：API 访问
│
└── Refresh Token
    ├── 有效期：7天
    ├── 存储：HttpOnly Cookie
    └── 用途：刷新 Access Token

权限控制：
├── FREE：基础问答(10次/日)、基础排盘
├── PREMIUM：无限问答、全部工具
└── PRO：高级功能、API 访问
```

### 8.2 数据安全

| 措施 | 描述 |
|------|------|
| HTTPS | 全站 HTTPS 加密 |
| 密码加密 | bcrypt 哈希 |
| SQL 注入防护 | SQLAlchemy 参数化查询 |
| XSS 防护 | 输入过滤、输出编码 |
| CSRF 防护 | Token 验证 |
| 敏感数据 | 不记录用户隐私数据 |

---

## 九、监控与运维

### 9.1 监控指标

| 类型 | 指标 |
|------|------|
| 系统指标 | CPU、内存、磁盘、网络 |
| 应用指标 | 请求量、响应时间、错误率 |
| 业务指标 | DAU、问答量、工具使用量 |
| AI 指标 | 检索召回率、生成质量 |

### 9.2 日志策略

```
日志级别：
├── ERROR：系统错误、异常
├── WARN：潜在问题、性能警告
├── INFO：关键业务操作
└── DEBUG：调试信息（生产关闭）

日志存储：
├── 应用日志：/var/www/rag/logs/
├── Nginx 日志：/var/log/nginx/
└── 日志轮转：logrotate
```

---

## 十、相关文档

| 文档 | 路径 |
|------|------|
| 功能规格 | `docs/product/02_FEATURE_SPEC.md` |
| 知识库架构 | `docs/product/03_KNOWLEDGE_ARCHITECTURE.md` |
| API 设计 | `docs/product/05_API_DESIGN.md` |
