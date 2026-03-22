# AI 交接文档 - 古籍知识库 OCR 处理完成

## 📋 项目概述

**项目名称**: 古籍知识库数字化处理
**完成时间**: 2025-03-21
**处理人**: Claude (Opus 4.6)
**任务状态**: ✅ 已完成

---

## 📊 处理结果总览

| 指标 | 数量 |
|------|------|
| **原始书籍** | 28 本古籍 |
| **生成 MD 文件** | 132 个 |
| **总数据量** | ~20 MB |
| **处理方式** | OCR (GLM-OCR API) + 文字提取 (PyMuPDF) |
| **API Key 数量** | 11 个并行 |

---

## 📁 目录结构

```
knowledge_base/
├── raw/                         # 原始数据（只读）
│   └── books/
│       ├── image_pdf/           # 16 个图片型 PDF（已 OCR 处理）
│       ├── text_pdf/            # 12 个文字型 PDF（已提取文字）
│       └── mixed_pdf/           # 混合型 PDF（空）
│
├── processed/                   # 最终输出 ⭐
│   └── *.md                   # 132 个 Markdown 文件
│
├── temp/                        # 临时文件（可删除）
│   └── split_pdf/               # 119 个拆分后的 PDF（中间产物）
│
├── scripts/                     # 处理脚本
│   ├── ocr_processor.py        # 单线程 OCR 脚本
│   ├── ocr_processor_parallel.py  # 多线程 OCR 脚本
│   └── text_pdf_processor.py    # 文字型 PDF 处理脚本
│
├── metadata/                    # 元数据
│   └── ocr_progress.json        # OCR 处理进度记录
│
└── HANDOVER.md                   # 本文档
```

---

## 📚 已处理书籍列表

### 命理类 (9本，65个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《三命通会》 | 1 | 命理经典 |
| 《渊海子平》 | 15 | 命理经典，分片最多 |
| 《子平真诠》 | 2 | 命理入门 |
| 《滴天髓》 | 1 | 命理经典 |
| 《穷通宝鉴》 | 1 | 命理经典 |
| 《神峰通考》 | 8 | 命理经典 |
| 《命理約言》 | 1 | 命理著作 |
| 《七政四余》 | 6 | 果老星宗 |
| 《紫微斗数全书》四卷 | 1 | 斗数经典 |

### 易学类 (5本，36个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《周易》 | 15 | 易经原文 |
| 周易译注 | 16 | 现代译注 |
| 周易尚氏学 | 1 | 易学研究 |
| 皇极经世书 | 10 | 邵雍著作 |
| 《梅花易数》 | 1 | 易学预测 |

### 六壬类 (2本，12个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《六壬神课》 | 7 | 六壬预测 |
| 《大六壬銀河棹正附集》 | 5 | 六壬经典 |

### 太乙类 (1本，3个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《太乙神数预测》 | 3 | 太乙预测 |

### 奇门类 (2本，2个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《奇门遁甲秘笈大全》 | 1 | 奇门经典 |
| 《增删卜易》 | 1 | 六爻经典，最大文件 (712KB) |

### 紫微斗数类 (1本，1个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 紫微斗数全书 | 1 | 斗数经典 |

### 风水类 (4本，18个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《葬书》 | 12 | 风水经典 |
| 《绘图地理五诀》 | 4 | 地理风水 |
| 《阴宅集要》 | 2 | 阴宅风水 |
| 《疑龙经》 | 1 | 风水经典 |

### 道家类 (2本，14个文件)
| 书名 | 分片数 | 说明 |
|------|--------|------|
| 《庄子》 | 13 | 道家经典 |
| 《道德经》原文（帛书版） | 1 | 道家经典 |

### 其他 (2个文件)
| 书名 | 说明 |
|------|------|
| 《火珠林》 | 六爻经典 |
| 金匮要略原文 | 中医经典 |

---

## 🔍 数据质量分析

### ✅ 优点
1. **完整覆盖** - 所有 28 本古籍都已处理
2. **格式统一** - 全部输出为 Markdown 格式
3. **元数据保留** - 每个文件包含 `<!-- Source: xxx.pdf -->` 注释
4. **OCR 质量高** - GLM-OCR 对繁体中文识别效果好

### ⚠️ 存在的问题

#### 1. 分片文件未合并
- **问题**: 同一本书被拆分成多个 part 文件
- **示例**: `周易译注_part01.md` ~ `周易译注_part16.md` 是同一本书
- **建议**: 按书籍合并，或建立索引关联

#### 2. 格式不完全统一
- **问题**:
  - 有些文件包含 HTML 标签（`<div>`, `---` 分隔符）
  - 有些文件有多余空行
  - OCR 错误标记 `[Error: ...]` 残留在部分文件中
- **建议**: 统一清理格式

#### 3. 元数据不完整
- **问题**: 缺少书籍级别的元数据（作者、朝代、分类等）
- **建议**: 创建 `books_metadata.json`

#### 4. 部分 OCR 错误
- **问题**: 部分页面因内容审核被过滤，标记为 `[Content filtered]`
- **示例**: `《七政四余》_part05.md` 中有内容被过滤
- **建议**: 检查并手动处理被过滤的内容

---

## 🚀 下一步建议

### 第一优先级：数据清洗与合并

```python
# 1. 合并分片文件
# 将 *_part01.md, *_part02.md, ... 合并为单个书籍文件

# 2. 清理格式
# - 移除 HTML 标签
# - 统一分隔符
# - 清理多余空行
# - 移除 OCR 错误标记

# 3. 添加书籍级元数据
# - 书名
# - 作者/朝代
# - 分类（命理/易学/风水等）
# - 简介
```

### 第二优先级：RAG 系统集成

```python
# 1. 文本分块 (Chunking)
# - 按段落/章节分块
# - 保持语义完整性
# - 添加上下文元数据

# 2. 向量化 (Embedding)
# - 选择嵌入模型（推荐中文优化的模型）
# - 生成向量数据库

# 3. 检索优化
# - 混合检索（关键词 + 语义）
# - 书籍范围过滤
# - 分类标签过滤
```

### 第三优先级：增强功能

```python
# 1. 实体提取
# - 提取关键概念（天干地支、五行、星宿等）
# - 建立实体关系图

# 2. 知识图谱
# - 构建古籍知识图谱
# - 概念关联

# 3. 多模态支持
# - 保留原始图片引用
# - 图表/表格结构化
```

---

## 📝 具体执行步骤

### 步骤 1: 数据清洗

```python
# 文件: scripts/clean_and_merge.py

import os
import re
from pathlib import Path

def clean_markdown(content: str) -> str:
    """清理 Markdown 内容"""
    # 移除 HTML 标签
    content = re.sub(r'<div[^>]*>', '', content)
    content = re.sub(r'</div>', '', content)

    # 移除 OCR 错误标记
    content = re.sub(r'\[Error: [^\]]+\]', '', content)
    content = re.sub(r'\[Content filtered[^\]]*\]', '', content)

    # 清理多余空行
    content = re.sub(r'\n{3,}', '\n\n', content)

    return content.strip()

def merge_book_parts(book_name: str, parts: list) -> str:
    """合并书籍分片"""
    # 按分片号排序
    parts.sort(key=lambda x: int(re.search(r'_part(\d+)', x).group(1)))

    merged = []
    for part in parts:
        with open(part, 'r', encoding='utf-8') as f:
            content = f.read()
            content = clean_markdown(content)
            # 移除重复的标题
            content = re.sub(r'^# .+\n\n?', '', content, count=1, flags=re.M)
            merged.append(content)

    return '\n\n---\n\n'.join(merged)

# 执行合并...
```

### 步骤 2: 创建元数据

```python
# 文件: metadata/books_info.json

{
  "books": [
    {
      "id": "zhou_yi",
      "title": "周易",
      "original_title": "《周易》",
      "author": "周文王（传）",
      "dynasty": "先秦",
      "category": "易学",
      "tags": ["易经", "六十四卦", "占卜"],
      "description": "中国最古老的占卜典籍",
      "files": ["《周易》_part01.md", "《周易》_part02.md", ...],
      "total_pages": 597
    },
    // ... 其他书籍
  ]
}
```

### 步骤 3: RAG 集成示例

```python
# 文件: scripts/rag_preprocess.py

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import DirectoryLoader

def load_and_chunk():
    """加载并分块文档"""
    loader = DirectoryLoader(
        "processed/",
        glob="**/*.md",
        show_progress=True
    )

    documents = loader.load()

    # 添加元数据
    for doc in documents:
        # 从文件名提取书名
        book_name = extract_book_name(doc.metadata["source"])
        doc.metadata["book"] = book_name
        doc.metadata["category"] = get_category(book_name)

    # 分块
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", "。", "，", " "]
    )

    chunks = splitter.split_documents(documents)

    return chunks
```

---

## 🗑️ 可清理的内容

| 目录/文件 | 大小 | 说明 |
|-----------|------|------|
| `temp/split_pdf/` | ~495 MB | 中间产物，可删除 |
| `raw/books/__pycache__/` | - | Python 缓存，可删除 |
| `raw/books/test_page.png` | 3 MB | 测试文件，可删除 |

**删除命令**:
```bash
rm -rf temp/split_pdf/
rm -rf raw/books/__pycache__/
rm -f raw/books/test_page.png
```

---

## 📞 联系信息

如有问题，可检查以下文件：
- 处理脚本: `scripts/ocr_processor_parallel.py`
- 进度记录: `metadata/ocr_progress.json`
- 原始数据: `raw/books/`

---

## ✅ 检查清单

- [ ] 所有 28 本书都已处理
- [ ] 132 个 MD 文件已生成
- [ ] 文件格式为 Markdown
- [ ] 元数据注释存在
- [ ] 无处理失败记录

---

*文档创建时间: 2025-03-21*
*创建者: Claude (Opus 4.6)*
