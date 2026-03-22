# -*- coding: utf-8 -*-
"""
古籍知识库数据清洗与合并脚本
功能：
1. 合并分片文件（如《周易》_part01~15.md -> 《周易》.md）
2. 清理格式（HTML标签、OCR错误标记、多余空行）
3. 统一元数据头
4. 生成书籍级元数据 JSON
"""

import os
import re
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime


# 项目路径
BASE_DIR = Path(__file__).parent.parent
PROCESSED_DIR = BASE_DIR / "processed"
CLEANED_DIR = BASE_DIR / "cleaned"
METADATA_DIR = BASE_DIR / "metadata"


def clean_markdown(content: str) -> str:
    """清理 Markdown 内容"""
    # 移除 HTML 标签
    content = re.sub(r'<div[^>]*>', '', content)
    content = re.sub(r'</div>', '', content)
    content = re.sub(r'<br\s*/?>', '\n', content)

    # 移除 OCR 错误标记
    content = re.sub(r'\[Error: [^\]]+\]', '', content)
    content = re.sub(r'\[Content filtered[^\]]*\]', '', content)

    # 移除旧的元信息头（如果有）
    content = re.sub(r'^---\n.*?---\n', '', content, flags=re.DOTALL)

    # 清理多余空行（保留段落分隔）
    content = re.sub(r'\n{4,}', '\n\n\n', content)

    # 清理行尾空格
    content = re.sub(r' +\n', '\n', content)

    return content.strip()


def extract_book_name(filename: str) -> str:
    """从文件名提取书名（去除分片后缀和转换标记）"""
    name = filename.replace('_converted', '')
    name = re.sub(r'_part\d+', '', name)
    name = name.replace('.md', '')
    return name


def get_book_category(book_name: str) -> str:
    """根据书名判断分类"""
    categories = {
        '命理': ['三命通会', '渊海子平', '子平真诠', '滴天髓', '穷通宝鉴',
                 '神峰通考', '命理約言', '七政四余', '紫微斗数'],
        '易学': ['周易', '易经', '梅花易数', '皇极经世'],
        '六壬': ['六壬神课', '大六壬'],
        '太乙': ['太乙神数'],
        '奇门': ['奇门遁甲', '增删卜易', '火珠林'],
        '风水': ['葬书', '地理五诀', '阴宅集要', '疑龙经'],
        '道家': ['庄子', '道德经'],
        '中医': ['金匮要略']
    }

    for cat, keywords in categories.items():
        for kw in keywords:
            if kw in book_name:
                return cat
    return '其他'


def scan_processed_files() -> dict:
    """扫描 processed 目录，按书籍分组"""
    books = defaultdict(list)

    for f in PROCESSED_DIR.glob("*.md"):
        book_name = extract_book_name(f.name)
        books[book_name].append({
            'file': f,
            'filename': f.name,
            'size': f.stat().st_size,
            'is_part': '_part' in f.name,
            'part_num': int(re.search(r'_part(\d+)', f.name).group(1)) if '_part' in f.name else 0
        })

    return dict(books)


def merge_book_parts(book_name: str, files: list) -> str:
    """合并书籍的分片文件"""
    # 按分片号排序
    sorted_files = sorted(files, key=lambda x: x['part_num'])

    merged_parts = []
    for file_info in sorted_files:
        try:
            content = file_info['file'].read_text(encoding='utf-8')
            cleaned = clean_markdown(content)
            if cleaned:
                merged_parts.append(cleaned)
        except Exception as e:
            print(f"  [警告] 读取 {file_info['filename']} 失败: {e}")

    return '\n\n---\n\n'.join(merged_parts)


def create_metadata_header(book_name: str, content: str, source_files: list) -> str:
    """创建统一的元信息头"""
    char_count = len(content)
    category = get_book_category(book_name)

    header = f"""---
title: {book_name}
category: {category}
char_count: {char_count}
source_files: {len(source_files)}
processed_at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
---

"""
    return header


def process_all_books():
    """处理所有书籍"""
    print("=" * 60)
    print("古籍知识库数据清洗与合并")
    print("=" * 60)

    # 创建输出目录
    CLEANED_DIR.mkdir(exist_ok=True)
    METADATA_DIR.mkdir(exist_ok=True)

    # 扫描文件
    print("\n[1/4] 扫描文件...")
    books = scan_processed_files()
    print(f"  发现 {len(books)} 本书籍")

    # 统计信息
    stats = {
        'total_books': len(books),
        'total_files': sum(len(f) for f in books.values()),
        'merged_books': 0,
        'single_books': 0,
        'errors': []
    }

    # 处理每本书
    print("\n[2/4] 合并与清洗...")
    books_metadata = []

    for i, (book_name, files) in enumerate(books.items(), 1):
        try:
            # 合并内容
            merged_content = merge_book_parts(book_name, files)

            if not merged_content.strip():
                print(f"  [{i}/{len(books)}] {book_name} - 跳过（内容为空）")
                stats['errors'].append({'book': book_name, 'reason': '内容为空'})
                continue

            # 添加元信息头
            header = create_metadata_header(book_name, merged_content, files)
            final_content = header + merged_content

            # 写入文件
            output_file = CLEANED_DIR / f"{book_name}.md"
            output_file.write_text(final_content, encoding='utf-8')

            # 统计
            if len(files) > 1:
                stats['merged_books'] += 1
                print(f"  [{i}/{len(books)}] {book_name} - 合并 {len(files)} 个分片 ({len(final_content)} 字符)")
            else:
                stats['single_books'] += 1
                print(f"  [{i}/{len(books)}] {book_name} - 单文件 ({len(final_content)} 字符)")

            # 收集元数据
            books_metadata.append({
                'title': book_name,
                'category': get_book_category(book_name),
                'char_count': len(merged_content),
                'source_files': [f['filename'] for f in files],
                'output_file': f"{book_name}.md"
            })

        except Exception as e:
            print(f"  [{i}/{len(books)}] {book_name} - 错误: {e}")
            stats['errors'].append({'book': book_name, 'reason': str(e)})

    # 保存元数据
    print("\n[3/4] 保存元数据...")
    metadata_file = METADATA_DIR / "books_metadata.json"
    metadata = {
        'generated_at': datetime.now().isoformat(),
        'stats': stats,
        'books': books_metadata
    }
    metadata_file.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f"  已保存到 {metadata_file}")

    # 输出统计
    print("\n[4/4] 处理完成!")
    print(f"\n{'='*60}")
    print("处理结果统计:")
    print(f"  - 总书籍数: {stats['total_books']}")
    print(f"  - 原始文件数: {stats['total_files']}")
    print(f"  - 合并后文件数: {stats['merged_books'] + stats['single_books']}")
    print(f"  - 合并的书籍: {stats['merged_books']}")
    print(f"  - 单文件书籍: {stats['single_books']}")
    print(f"  - 错误/跳过: {len(stats['errors'])}")
    print(f"\n输出目录: {CLEANED_DIR}")
    print("=" * 60)

    return stats


if __name__ == "__main__":
    process_all_books()
