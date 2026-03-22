# 玄学智能平台 - API 设计文档

> 文档版本：V1.0
> 创建日期：2026-03-21
> 文档性质：API 接口设计文档

---

## 一、API 概述

### 1.1 基础信息

| 项目 | 值 |
|------|-----|
| 基础路径 | `/api` |
| 协议 | HTTPS |
| 数据格式 | JSON |
| 字符编码 | UTF-8 |
| 认证方式 | Bearer Token (JWT) |

### 1.2 通用响应格式

#### 成功响应

```json
{
  "code": 200,
  "message": "success",
  "data": { ... }
}
```

#### 错误响应

```json
{
  "code": 400,
  "message": "错误描述",
  "error": "ERROR_CODE",
  "details": { ... }
}
```

### 1.3 状态码规范

| 状态码 | 含义 | 使用场景 |
|--------|------|----------|
| 200 | 成功 | 请求成功 |
| 201 | 已创建 | 资源创建成功 |
| 400 | 请求错误 | 参数错误 |
| 401 | 未认证 | Token 无效或过期 |
| 403 | 禁止访问 | 权限不足 |
| 404 | 未找到 | 资源不存在 |
| 429 | 请求过多 | 触发限流 |
| 500 | 服务器错误 | 内部错误 |

---

## 二、认证接口 (/api/auth)

### 2.1 用户登录

**POST** `/api/auth/login`

**请求体**：
```json
{
  "username": "string",  // 用户名
  "password": "string"   // 密码
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "user": {
      "id": "uuid",
      "username": "string",
      "email": "string",
      "role": "USER",
      "membership_type": "FREE"
    },
    "access_token": "string",
    "refresh_token": "string",
    "expires_in": 7200
  }
}
```

### 2.2 用户注册

**POST** `/api/auth/register`

**请求体**：
```json
{
  "username": "string",  // 3-20字符
  "password": "string",  // 6-20字符
  "email": "string"      // 可选
}
```

**响应**：
```json
{
  "code": 201,
  "data": {
    "message": "注册成功",
    "user_id": "uuid"
  }
}
```

### 2.3 刷新 Token

**POST** `/api/auth/refresh`

**请求头**：
```
Authorization: Bearer {refresh_token}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "access_token": "string",
    "expires_in": 7200
  }
}
```

---

## 三、问答接口 (/api/chat)

### 3.1 发起问答

**POST** `/api/chat/ask`

**请求头**：
```
Authorization: Bearer {access_token}
Content-Type: application/json
```

**请求体**：
```json
{
  "question": "string",           // 问题内容
  "conversation_id": "uuid",      // 可选，对话ID
  "context": {                    // 可选，额外上下文
    "category": "八字",           // 问题分类
    "related_chart_id": "uuid"    // 关联的排盘ID
  }
}
```

**响应（SSE 流式）**：
```
event: start
data: {"conversation_id": "uuid"}

event: token
data: {"token": "在"}

event: token
data: {"token": "八字"}

event: source
data: {"source": {"book": "滴天髓", "chapter": 12}}

event: done
data: {"message": "complete"}
```

### 3.2 获取对话历史

**GET** `/api/chat/history`

**查询参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| conversation_id | uuid | 否 | 对话ID，不传则返回所有 |
| page | int | 否 | 页码，默认1 |
| page_size | int | 否 | 每页数量，默认20 |

**响应**：
```json
{
  "code": 200,
  "data": {
    "total": 100,
    "page": 1,
    "page_size": 20,
    "items": [
      {
        "id": "uuid",
        "conversation_id": "uuid",
        "question": "什么是用神？",
        "answer": "用神是八字命局中...",
        "sources": [
          {
            "book": "子平真诠",
            "chapter": "论用神",
            "quote": "用神者..."
          }
        ],
        "created_at": "2026-03-21T10:00:00Z"
      }
    ]
  }
}
```

---

## 四、工具接口 (/api/tools)

### 4.1 八字排盘

#### 4.1.1 创建八字盘

**POST** `/api/tools/bazi/chart`

**请求体**：
```json
{
  "name": "张三",                // 可选，姓名
  "gender": "male",              // male/female
  "birth_type": "solar",         // solar/lunar
  "birth_year": 1990,
  "birth_month": 5,
  "birth_day": 15,
  "birth_hour": 8,               // 0-23
  "birth_minute": 30             // 可选
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "chart_id": "uuid",
    "basic_info": {
      "name": "张三",
      "gender": "male",
      "birth_time": "1990年5月15日 8:30",
      "lunar_time": "庚午年 四月 廿一日 辰时"
    },
    "four_pillars": {
      "year": {
        "stem": "庚",
        "branch": "午",
        "nayin": "路旁土",
        "ten_god": "偏印"
      },
      "month": {
        "stem": "辛",
        "branch": "巳",
        "nayin": "白蜡金",
        "ten_god": "正印"
      },
      "day": {
        "stem": "甲",
        "branch": "寅",
        "nayin": "大溪水",
        "ten_god": "日主"
      },
      "hour": {
        "stem": "戊",
        "branch": "辰",
        "nayin": "大林木",
        "ten_god": "偏财"
      }
    },
    "five_elements": {
      "金": 2,
      "木": 2,
      "水": 1,
      "火": 2,
      "土": 3
    },
    "shensha": [
      {"name": "天乙贵人", "position": "年支"},
      {"name": "文昌", "position": "日支"}
    ],
    "dayun": [
      {"age": "1-10", "stem": "壬", "branch": "午"},
      {"age": "11-20", "stem": "癸", "branch": "未"}
    ],
    "liunian": {
      "2024": {"stem": "甲", "branch": "辰"},
      "2025": {"stem": "乙", "branch": "巳"}
    }
  }
}
```

#### 4.1.2 八字分析

**POST** `/api/tools/bazi/analyze`

**请求体**：
```json
{
  "chart_id": "uuid",            // 已有盘面ID
  // 或者直接传入出生信息
  "birth_data": { ... },
  "analysis_type": "full"        // full/basic/career/marriage
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "chart_id": "uuid",
    "analysis": {
      "day_master": {
        "element": "甲木",
        "strength": "身强",
        "score": 6,
        "explanation": "甲木生于巳月..."
      },
      "geju": {
        "type": "正官格",
        "explanation": "月令巳中藏丙火..."
      },
      "yongshen": {
        "yong": "金",
        "xi": "土",
        "ji": "木、水",
        "explanation": "身强之命，喜克泄耗..."
      },
      "personality": "性格刚直，有领导才能...",
      "career": "适合从事...",
      "marriage": "感情方面...",
      "health": "注意..."
    },
    "sources": [
      {"book": "滴天髓", "reference": "论格局"}
    ]
  }
}
```

### 4.2 六爻排盘

#### 4.2.1 创建六爻卦

**POST** `/api/tools/liuyao/chart`

**请求体**：
```json
{
  "question": "问事业发展",        // 可选，问事
  "method": "manual",             // manual/time/coins
  "divination_time": "2026-03-21T10:00:00Z",  // 可选，默认当前时间

  // method=manual 时必填
  "lines": [
    {"value": 1},  // 1=阳，0=阴
    {"value": 0},
    {"value": 1},
    {"value": 1},
    {"value": 0},
    {"value": 1, "moving": true}  // moving=true 表示动爻
  ]
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "chart_id": "uuid",
    "ben_gua": {
      "name": "天风姤",
      "upper": {"name": "乾", "element": "金"},
      "lower": {"name": "巽", "element": "木"},
      "lines": [
        {"position": 6, "stem": "壬", "branch": "戌", "liuqin": "父母", "shiying": "世"},
        {"position": 5, "stem": "壬", "branch": "申", "liuqin": "兄弟"},
        {"position": 4, "stem": "壬", "branch": "午", "liuqin": "官鬼"},
        {"position": 3, "stem": "辛", "branch": "酉", "liuqin": "兄弟"},
        {"position": 2, "stem": "辛", "branch": "亥", "liuqin": "子孙"},
        {"position": 1, "stem": "辛", "branch": "丑", "liuqin": "妻财", "shiying": "应", "moving": true}
      ]
    },
    "bian_gua": {
      "name": "天水讼",
      "upper": {"name": "乾", "element": "金"},
      "lower": {"name": "坎", "element": "水"}
    },
    "hu_gua": {
      "name": "乾为天",
      "upper": {"name": "乾", "element": "金"},
      "lower": {"name": "乾", "element": "金"}
    },
    "liushen": ["青龙", "朱雀", "勾陈", "螣蛇", "白虎", "玄武"],
    "time_info": {
      "solar": "2026-03-21",
      "lunar": "二月初三",
      "ganzhi": "丙午年 辛卯月 戊寅日"
    }
  }
}
```

#### 4.2.2 六爻解卦

**POST** `/api/tools/liuyao/analyze`

**请求体**：
```json
{
  "chart_id": "uuid",
  "question": "问事业发展"
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "chart_id": "uuid",
    "analysis": {
      "yongshen": {
        "element": "官鬼",
        "position": "四爻",
        "status": "旺相",
        "explanation": "官鬼持世..."
      },
      "shi_ying": {
        "shi": "上爻",
        "ying": "初爻",
        "relation": "世应相生"
      },
      "moving_analysis": "初爻动，妻财发动...",
      "conclusion": "根据卦象分析...",
      "advice": "建议..."
    },
    "sources": [
      {"book": "增删卜易", "chapter": "论用神"}
    ]
  }
}
```

### 4.3 梅花易数

#### 4.3.1 起卦

**POST** `/api/tools/meihua/chart`

**请求体**：
```json
{
  "question": "问感情",          // 可选
  "method": "time",              // time/number
  "divination_time": "2026-03-21T10:00:00Z",  // method=time 时使用

  // method=number 时使用
  "upper_number": 3,             // 上卦数字
  "lower_number": 7              // 下卦数字
}
```

**响应**：
```json
{
  "code": 200,
  "data": {
    "chart_id": "uuid",
    "upper_gua": {
      "name": "离",
      "element": "火",
      "number": 3,
      "symbol": "☲"
    },
    "lower_gua": {
      "name": "艮",
      "element": "土",
      "number": 7,
      "symbol": "☶"
    },
    "ben_gua": {
      "name": "火山旅",
      "symbol": "☲☶"
    },
    "moving_line": 4,
    "bian_gua": {
      "name": "艮为山",
      "symbol": "☶☶"
    },
    "hu_gua": {
      "name": "泽风大过",
      "upper": "兑",
      "lower": "巽"
    },
    "ti_yong": {
      "ti": {"gua": "离", "element": "火"},
      "yong": {"gua": "艮", "element": "土"},
      "relation": "体生用"
    }
  }
}
```

---

## 五、知识库接口 (/api/knowledge)

### 5.1 书籍列表

**GET** `/api/knowledge/books`

**查询参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| category | string | 否 | 分类：易学/命理/占卜/风水 |
| difficulty | string | 否 | 难度：入门/进阶/高阶 |

**响应**：
```json
{
  "code": 200,
  "data": {
    "books": [
      {
        "id": "dtz-001",
        "title": "滴天髓",
        "author": "任铁樵（注）",
        "category": "命理",
        "difficulty": "进阶",
        "chapters": 30,
        "description": "命理学经典..."
      }
    ]
  }
}
```

### 5.2 书籍详情

**GET** `/api/knowledge/books/{book_id}`

**响应**：
```json
{
  "code": 200,
  "data": {
    "id": "dtz-001",
    "title": "滴天髓",
    "author": "任铁樵（注）",
    "dynasty": "清",
    "category": "命理",
    "difficulty": "进阶",
    "description": "命理学经典...",
    "chapters": [
      {"num": 1, "title": "天道", "sections": 3},
      {"num": 2, "title": "地道", "sections": 2}
    ]
  }
}
```

### 5.3 章节内容

**GET** `/api/knowledge/books/{book_id}/chapters/{chapter_num}`

**响应**：
```json
{
  "code": 200,
  "data": {
    "book_id": "dtz-001",
    "chapter": 12,
    "title": "论格局",
    "sections": [
      {
        "num": 1,
        "original": "格局有正有变...",
        "annotation": "任铁樵注：...",
        "translation": "格局分为正格和变格..."
      }
    ]
  }
}
```

### 5.4 知识搜索

**GET** `/api/knowledge/search`

**查询参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| q | string | 是 | 搜索关键词 |
| category | string | 否 | 分类筛选 |
| type | string | 否 | 内容类型：原文/注释/解读 |

**响应**：
```json
{
  "code": 200,
  "data": {
    "total": 50,
    "items": [
      {
        "id": "uuid",
        "title": "论用神",
        "book": "子平真诠",
        "content": "用神者，月令所藏之神...",
        "highlight": "...<em>用神</em>是八字命局中...",
        "type": "原文",
        "relevance": 0.95
      }
    ]
  }
}
```

### 5.5 概念查询

**GET** `/api/knowledge/concepts/{concept_name}`

**响应**：
```json
{
  "code": 200,
  "data": {
    "name": "用神",
    "definition": "八字命局中对日主最有益的五行...",
    "aliases": ["喜用神"],
    "category": "八字",
    "difficulty": "进阶",
    "related_concepts": ["格局", "日主", "喜神"],
    "sources": [
      {"book": "子平真诠", "chapter": "论用神"},
      {"book": "滴天髓", "chapter": "病药说"}
    ]
  }
}
```

---

## 六、学习接口 (/api/learn)

### 6.1 学习路径

**GET** `/api/learn/paths`

**响应**：
```json
{
  "code": 200,
  "data": {
    "paths": [
      {
        "id": "bazi-path",
        "name": "八字命理学习路径",
        "description": "从入门到精通的八字学习",
        "total_lessons": 50,
        "difficulty": "入门→进阶→高阶",
        "modules": [
          {
            "id": "basics",
            "name": "基础篇",
            "lessons": [
              {"id": "l1", "title": "阴阳五行", "duration": 30},
              {"id": "l2", "title": "天干地支", "duration": 45}
            ]
          }
        ]
      }
    ]
  }
}
```

### 6.2 学习进度

**GET** `/api/learn/progress`

**响应**：
```json
{
  "code": 200,
  "data": {
    "total_lessons": 50,
    "completed": 12,
    "in_progress": 3,
    "progress_percent": 24,
    "current_lesson": {
      "id": "l13",
      "title": "十神系统",
      "module": "基础篇"
    },
    "recent_activity": [...]
  }
}
```

### 6.3 更新学习记录

**POST** `/api/learn/records`

**请求体**：
```json
{
  "lesson_id": "l13",
  "status": "COMPLETED",      // NOT_STARTED/IN_PROGRESS/COMPLETED
  "progress": 100,            // 0-100
  "score": 85,                // 测验得分（可选）
  "notes": "个人笔记"          // 可选
}
```

---

## 七、案例接口 (/api/cases)

### 7.1 案例列表

**GET** `/api/cases`

**查询参数**：
| 参数 | 类型 | 必填 | 说明 |
|------|------|------|------|
| type | string | 否 | 类型：八字/六爻/梅花 |
| source | string | 否 | 来源书籍 |
| tag | string | 否 | 标签筛选 |
| page | int | 否 | 页码 |
| page_size | int | 否 | 每页数量 |

**响应**：
```json
{
  "code": 200,
  "data": {
    "total": 500,
    "items": [
      {
        "id": "uuid",
        "title": "某贵命八字",
        "type": "八字",
        "source": "滴天髓",
        "tags": ["贵命", "正官格"],
        "difficulty": "进阶",
        "summary": "此造日主身强..."
      }
    ]
  }
}
```

### 7.2 案例详情

**GET** `/api/cases/{case_id}`

**响应**：
```json
{
  "code": 200,
  "data": {
    "id": "uuid",
    "type": "八字",
    "source": "滴天髓·第十二章",
    "chart_data": {
      "four_pillars": { ... }
    },
    "original_text": "原文内容...",
    "analysis": "现代解读...",
    "key_points": ["身强", "正官格", "用神为金"],
    "tags": ["贵命", "正官格"]
  }
}
```

---

## 八、用户接口 (/api/user)

### 8.1 获取用户信息

**GET** `/api/user/profile`

**响应**：
```json
{
  "code": 200,
  "data": {
    "id": "uuid",
    "username": "user123",
    "email": "user@example.com",
    "role": "USER",
    "membership": {
      "type": "PREMIUM",
      "expires_at": "2027-03-21"
    },
    "stats": {
      "questions_asked": 150,
      "charts_created": 30,
      "learning_progress": 24
    },
    "created_at": "2026-01-01"
  }
}
```

### 8.2 更新用户信息

**PUT** `/api/user/profile`

**请求体**：
```json
{
  "email": "new@example.com"
}
```

### 8.3 收藏列表

**GET** `/api/user/favorites`

**响应**：
```json
{
  "code": 200,
  "data": {
    "items": [
      {
        "id": "uuid",
        "type": "knowledge",
        "title": "论用神",
        "book": "子平真诠",
        "created_at": "2026-03-21"
      }
    ]
  }
}
```

### 8.4 添加收藏

**POST** `/api/user/favorites`

**请求体**：
```json
{
  "type": "knowledge",       // knowledge/case/chart
  "target_id": "uuid"
}
```

---

## 九、限流与配额

### 9.1 限流规则

| 用户类型 | 问答次数 | 排盘次数 | 分析次数 |
|----------|----------|----------|----------|
| FREE | 10次/日 | 5次/日 | 不支持 |
| PREMIUM | 无限 | 无限 | 无限 |
| PRO | 无限 | 无限 | 无限 + API |

### 9.2 限流响应

```json
{
  "code": 429,
  "message": "请求次数已达上限",
  "error": "RATE_LIMIT_EXCEEDED",
  "details": {
    "limit": 10,
    "used": 10,
    "reset_at": "2026-03-22T00:00:00Z"
  }
}
```

---

## 十、WebSocket 接口（未来）

### 10.1 实时问答

**连接**：`wss://api.masyun.site/ws/chat`

**消息格式**：
```json
{
  "type": "ask",
  "data": {
    "question": "什么是用神？",
    "conversation_id": "uuid"
  }
}
```

**响应**：
```json
{
  "type": "token",
  "data": {
    "token": "用"
  }
}
```

---

## 十一、错误码对照表

| 错误码 | 说明 |
|--------|------|
| AUTH_001 | Token 无效 |
| AUTH_002 | Token 过期 |
| AUTH_003 | 用户名或密码错误 |
| AUTH_004 | 账号已存在 |
| USER_001 | 用户不存在 |
| USER_002 | 权限不足 |
| RATE_001 | 请求频率超限 |
| RATE_002 | 配额用尽 |
| CHAT_001 | 问题内容为空 |
| CHAT_002 | 问题过长 |
| TOOL_001 | 排盘参数错误 |
| TOOL_002 | 日期格式错误 |
| KNOW_001 | 书籍不存在 |
| KNOW_002 | 章节不存在 |
| SYS_001 | 服务器内部错误 |
| SYS_002 | 服务暂不可用 |

---

## 十二、相关文档

| 文档 | 路径 |
|------|------|
| 技术架构 | `docs/product/04_TECHNICAL_ARCHITECTURE.md` |
| 功能规格 | `docs/product/02_FEATURE_SPEC.md` |
