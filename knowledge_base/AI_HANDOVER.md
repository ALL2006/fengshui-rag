# AI 交接文档 | OCR 数据处理完成

> **创建时间**: 2026-03-21
> **状态**: OCR 处理已完成，等待 RAG 系统集成

---

## 📊 当前状态概览

### 数据统计

| 指标 | 数值 |
|------|------|
| **原始 PDF** | 28 本古籍 |
| **生成 MD** | 132 个文件 |
| **总大小** | 20 MB |
| **处理方式** | OCR (GLM-OCR API) + 文字提取 |

### 目录结构

```
knowledge_base/
├── raw/                         # 原始数据（只读）
│   └── books/
│       ├── image_pdf/           # 16 个图片型 PDF（已处理）
│       ├── text_pdf/            # 12 个文字型 PDF（已处理）
│       └── mixed_pdf/           # 混合型 PDF（空）
│
├── processed/                   # ⭐ 最终输出 - RAG 数据源
│   └── *.md                     # 132 个 Markdown 文件
│
├── temp/                        # 临时文件（可删除）
│   └── split_pdf/               # 119 个拆分后的 PDF（495MB）
│
├── scripts/                     # 处理脚本
│   ├── ocr_processor.py         # 单线程 OCR
│   ├── ocr_processor_parallel.py # 多线程 OCR
│   └── text_pdf_processor.py    # 文字提取
│
└── metadata/                    # 元数据
    └── ocr_progress.json        # 处理进度
```

---

## 📚 已处理书籍清单

### 周易类 (3本，31个文件)
- `周易译注` - 16 个分片
- `周易尚氏学` - 1 个文件
- `《周易》` - 15 个分片

### 命理类 (6本，25个文件)
- `《三命通会》` - 1 个文件 (667KB)
- `《渊海子平》` - 15 个分片
- `《子平真诠》` - 2 个分片
- `《滴天髓》` - 1 个文件
- `《穷通宝鉴》` - 1 个文件
- `《神峰通考》` - 8 个分片

### 六壬类 (2本，12个文件)
- `《六壬神课》` - 7 个分片
- `《大六壬銀河棹正附集》` - 5 个分片

### 太乙类 (1本，3个文件)
- `《太乙神数预测》` - 3 个分片

### 奇门类 (2本，2个文件)
- `《奇门遁甲秘笈大全》` - 1 个文件
- `《增删卜易》` - 1 个文件 (712KB，最大)

### 紫微斗数类 (2本，2个文件)
- `紫微斗数全书` - 1 个文件
- `《紫微斗数全书》四卷` - 1 个文件

### 七政四余类 (1本，6个文件)
- `《七政四余》` - 5 个分片 + 1 个主文件

### 风水类 (3本，16个文件)
- `《葬书》` - 12 个分片
- `《绘图地理五诀》` - 4 个分片
- `《阴宅集要》` - 2 个分片

### 道家类 (3个文件)
- `《庄子》` - 13 个分片
- `《道德经》原文（帛书版）` - 1 个文件
- `皇极经世书` - 10 个分片

### 其他 (5个文件)
- `《梅花易数》` - 1 个文件
- `《疑龙经》` - 1 个文件
- `《火珠林》` - 1 个文件
- `《命理約言》` - 1 个文件
- `金匮要略原文` - 1 个文件（中医）

---

## 🔍 数据质量分析

### ✅ 优点
1. **完整覆盖** - 所有 28 本古籍都已处理
2. **格式统一** - 全部输出为 Markdown 格式
3. **元数据保留** - 每个文件包含源文件名注释
4. **OCR 质量高** - GLM-OCR 对中文古籍识别效果好

### ⚠️ 需要注意的问题

1. **分片文件未合并**
   - 如 `周易译注_part01.md` ~ `周易译注_part16.md` 是同一本书的 16 个分片
   - 需要：按书籍合并或建立索引关联

2. **格式不统一**
   - 有些文件包含 HTML 标签（`<div>`, `---` 分隔符）
   - 有些文件有多余的空行和格式问题
   - 需要：统一清理格式

3. **缺少结构化元数据**
   - 当前只有源文件名注释
   - 需要：添加书籍分类、作者、朝代等元数据

4. **OCR 错误残留**
   - 少数页面有 `[Content filtered]` 或 `[Error:...]` 标记
   - 需要：检查并修复这些页面

---

## 🚀 下一步操作建议

### 阶段 1: 数据清理与标准化 (优先级: 高)

```python
# 建议的处理步骤

1. 格式统一化
   - 移除 HTML 标签
   - 统一标题层级
   - 清理多余空行
   - 标准化分隔符

2. 分片合并
   - 将同一本书的多个 part 文件合并
   - 或建立书籍级别的索引

3. 元数据增强
   - 添加书籍分类（易学/命理/风水/道家/中医）
   - 添加作者信息
   - 添加朝代信息
   - 添加书籍简介
```

### 阶段 2: RAG 向量化 (核心任务)

```
1. 文本分块 (Chunking)
   - 建议块大小: 500-1000 tokens
   - 考虑语义完整性（按段落/章节分割）
   - 保留上下文信息

2. 向量化嵌入
   - 选择嵌入模型（推荐中文优化模型）
   - 选项: text-embedding-ada-002, m3e-base, bge-large-zh

3. 向量存储
   - 建立向量数据库
   - 选项: Chroma, Pinecone, Milvus, FAISS
```

### 阶段 3: 元数据索引

```python
# 建议的元数据结构
{
    "book_id": "zhou_yi_zhu_zhu",
    "book_name": "周易译注",
    "author": "杨天才 张善文",
    "dynasty": "现代注译",
    "category": "易学",
    "tags": ["周易", "易经", "注译", "哲学"],
    "file_path": "processed/周易译注_part01.md",
    "part_number": 1,
    "total_parts": 16,
    "char_count": 50000,
    "language": "zh-CN"
}
```

### 阶段 4: RAG 系统集成

```
1. 选择向量数据库
   - Chroma (轻量级，适合开发)
   - Pinecone (云服务，适合生产)
   - Milvus (高性能，适合大规模)

2. 建立检索流程
   - 混合检索：向量检索 + 关键词检索
   - 重排序：使用 Cross-Encoder 精排
   - 上下文窗口：返回相关段落的前后文

3. 优化策略
   - 查询改写：扩展用户查询
   - 多路召回：结合不同检索方式
   - 引用标注：返回结果标注来源
```

---

## 📁 关键文件路径

| 用途 | 路径 |
|------|------|
| **数据源** | `E:/工作区/rag_system/rag_system_pro/knowledge_base/processed/*.md` |
| **处理脚本** | `E:/工作区/rag_system/rag_system_pro/knowledge_base/scripts/` |
| **原始 PDF** | `E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/` |
| **进度记录** | `E:/工作区/rag_system/rag_system_pro/knowledge_base/metadata/ocr_progress.json` |

---

## 🛠 可用脚本

### 查看处理进度
```bash
python -c "
import json
with open('metadata/ocr_progress.json') as f:
    data = json.load(f)
print(f'已完成: {len(data[\"completed\"])}')
print(f'失败: {len(data[\"failed\"])}')
"
```

### 统计文件数量
```bash
ls processed/*.md | wc -l
```

### 查看文件大小
```bash
du -sh processed/
```

---

## 📋 推荐的处理顺序

1. **[立即]** 清理 `temp/split_pdf/` 目录（节省 495MB 空间）
2. **[高优先]** 合并同一书籍的分片文件
3. **[高优先]** 统一 Markdown 格式
4. **[中优先]** 添加结构化元数据
5. **[核心任务]** 设计文本分块策略
6. **[核心任务]** 向量化并导入向量数据库
7. **[后续]** 测试 RAG 检索效果
8. **[后续]** 优化检索参数

---

## ⚡ 快速开始示例

```python
# 示例：简单的文本分块

import os
from pathlib import Path

def chunk_text(text, max_chars=1000):
    """按字符数分块，保持段落完整性"""
    chunks = []
    current_chunk = ""

    for paragraph in text.split('\n\n'):
        if len(current_chunk) + len(paragraph) > max_chars:
            if current_chunk:
                chunks.append(current_chunk.strip())
            current_chunk = paragraph
        else:
            current_chunk += "\n\n" + paragraph

    if current_chunk:
        chunks.append(current_chunk.strip())

    return chunks

# 处理所有 MD 文件
processed_dir = Path("processed")
for md_file in processed_dir.glob("*.md"):
    text = md_file.read_text(encoding="utf-8")
    chunks = chunk_text(text)
    print(f"{md_file.name}: {len(chunks)} chunks")
```

---

## 📞 联系信息

- **处理脚本**: `scripts/ocr_processor_parallel.py`
- **API Keys**: 11 个智谱 API Key（已用于 OCR）
- **处理日期**: 2026-03-21

---

## 🎯 成功标准

完成以下任务即视为 RAG 数据准备完成：

- [ ] 所有 MD 文件格式统一
- [ ] 分片文件已合并或建立索引
- [ ] 每个文本块有唯一 ID
- [ ] 元数据完整（书籍名、分类、来源）
- [ ] 向量数据库已建立
- [ ] 检索测试通过（准确率 > 80%）

---

*祝下一个 AI 工作顺利！* 🚀
