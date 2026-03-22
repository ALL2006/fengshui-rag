# -*- coding: utf-8 -*-
"""
清洗阶段 - 合并分片、清理格式、生成标准化输出

功能：
- 合并同一本书的分片文件
- 清理 HTML 标签、OCR 错误标记、多余空行
- 添加统一的元信息头
- 支持增量处理（只处理有变化的书籍）
"""
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from status_manager import StatusManager, BookStatus


class CleanerStage:
    """清洗阶段处理器"""

    def __init__(self, processed_dir: Path, cleaned_dir: Path, status_manager: StatusManager):
        self.processed_dir = Path(processed_dir)
        self.cleaned_dir = Path(cleaned_dir)
        self.status_manager = status_manager

        # 分类规则
        self.categories = {
            '命理': ['三命通会', '渊海子平', '子平真诠', '滴天髓', '穷通宝鉴',
                     '神峰通考', '命理約言', '七政四余', '紫微斗数'],
            '易学': ['周易', '易经', '梅花易数', '皇极经世', '尚氏学'],
            '六壬': ['六壬神课', '大六壬'],
            '太乙': ['太乙神数'],
            '奇门': ['奇门遁甲', '增删卜易', '火珠林'],
            '风水': ['葬书', '地理五诀', '阴宅集要', '疑龙经'],
            '道家': ['庄子', '道德经'],
            '中医': ['金匮要略']
        }

    def scan_source_files(self) -> Dict[str, List[Path]]:
        """扫描源文件，按书籍分组"""
        books = {}

        for f in self.processed_dir.glob("*.md"):
            book_name = self._extract_book_name(f.name)
            if book_name not in books:
                books[book_name] = []
            books[book_name].append(f)

        # 按分片号排序
        for book_name in books:
            books[book_name].sort(key=lambda x: self._get_part_number(x.name))

        return books

    def _extract_book_name(self, filename: str) -> str:
        """从文件名提取书名"""
        name = filename.replace('_converted', '')
        name = re.sub(r'_part\d+', '', name)
        name = name.replace('.md', '')
        return name

    def _get_part_number(self, filename: str) -> int:
        """获取分片号"""
        match = re.search(r'_part(\d+)', filename)
        return int(match.group(1)) if match else 0

    def _get_category(self, book_name: str) -> str:
        """判断书籍分类"""
        for cat, keywords in self.categories.items():
            for kw in keywords:
                if kw in book_name:
                    return cat
        return '其他'

    def _clean_content(self, content: str) -> str:
        """清理内容"""
        # 移除 HTML 标签
        content = re.sub(r'<div[^>]*>', '', content)
        content = re.sub(r'</div>', '', content)
        content = re.sub(r'<br\s*/?>', '\n', content)

        # 移除 OCR 错误标记
        content = re.sub(r'\[Error: [^\]]+\]', '', content)
        content = re.sub(r'\[Content filtered[^\]]*\]', '', content)

        # 移除旧的 YAML 元信息头
        content = re.sub(r'^---\n.*?---\n', '', content, flags=re.DOTALL)

        # 清理多余空行
        content = re.sub(r'\n{4,}', '\n\n\n', content)

        # 清理行尾空格
        content = re.sub(r' +\n', '\n', content)

        return content.strip()

    def _create_header(self, book_name: str, content: str, source_count: int) -> str:
        """创建元信息头"""
        char_count = len(content)
        category = self._get_category(book_name)

        return f"""---
title: {book_name}
category: {category}
char_count: {char_count}
source_files: {source_count}
cleaned_at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
---

"""

    def process_book(self, book_name: str, source_files: List[Path], force: bool = False) -> Tuple[bool, str, int]:
        """
        处理单本书籍

        Returns:
            (success, message, char_count)
        """
        # 计算源文件哈希
        source_hash = self.status_manager.compute_hash(source_files)

        # 检查是否需要处理
        if not force and not self.status_manager.needs_cleaning(book_name, source_hash):
            return True, "跳过（无变化）", 0

        # 合并内容
        parts = []
        for source_file in source_files:
            try:
                content = source_file.read_text(encoding='utf-8')
                cleaned = self._clean_content(content)
                if cleaned:
                    parts.append(cleaned)
            except Exception as e:
                return False, f"读取失败: {e}", 0

        if not parts:
            return False, "内容为空", 0

        merged_content = '\n\n---\n\n'.join(parts)

        # 添加元信息头
        header = self._create_header(book_name, merged_content, len(source_files))
        final_content = header + merged_content

        # 写入文件
        output_file = self.cleaned_dir / f"{book_name}.md"
        self.cleaned_dir.mkdir(parents=True, exist_ok=True)

        try:
            output_file.write_text(final_content, encoding='utf-8')
        except Exception as e:
            return False, f"写入失败: {e}", 0

        # 更新状态
        self.status_manager.mark_cleaned(
            book_name,
            [f.name for f in source_files],
            source_hash,
            len(merged_content)
        )

        return True, f"已清洗 ({len(merged_content):,} 字符)", len(merged_content)

    def run(self, force: bool = False) -> Dict[str, any]:
        """
        运行清洗阶段

        Args:
            force: 强制重新处理所有书籍

        Returns:
            处理统计
        """
        print("\n" + "=" * 50)
        print("Phase 1: 清洗阶段")
        print("=" * 50)

        # 扫描源文件
        books = self.scan_source_files()
        print(f"发现 {len(books)} 本书籍")

        stats = {
            'total': len(books),
            'processed': 0,
            'skipped': 0,
            'failed': 0,
            'total_chars': 0
        }

        for i, (book_name, source_files) in enumerate(books.items(), 1):
            print(f"[{i}/{len(books)}] {book_name}...", end=" ")

            success, message, char_count = self.process_book(book_name, source_files, force)

            if success:
                if "跳过" in message:
                    stats['skipped'] += 1
                    print(f"[SKIP] {message}")
                else:
                    stats['processed'] += 1
                    stats['total_chars'] += char_count
                    print(f"[OK] {message}")
            else:
                stats['failed'] += 1
                print(f"[FAIL] {message}")
                self.status_manager.mark_failed(book_name, message)

        print("\n清洗完成:")
        print(f"  - 处理: {stats['processed']}")
        print(f"  - 跳过: {stats['skipped']}")
        print(f"  - 失败: {stats['failed']}")
        print(f"  - 总字符: {stats['total_chars']:,}")

        return stats
