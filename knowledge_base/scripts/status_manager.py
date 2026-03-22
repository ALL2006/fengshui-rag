# -*- coding: utf-8 -*-
"""
知识库处理状态管理器

功能：
- 追踪每本书的处理状态
- 基于文件哈希检测变更
- 支持增量/全量模式判断
"""
import json
import hashlib
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum


class BookStatus(str, Enum):
    """书籍处理状态"""
    PENDING = "pending"      # 待处理
    CLEANED = "cleaned"      # 已清洗
    INDEXED = "indexed"      # 已索引
    FAILED = "failed"        # 处理失败


@dataclass
class BookRecord:
    """单本书的处理记录"""
    source_files: List[str]       # 源文件列表
    source_hash: str              # 源文件合并哈希
    status: BookStatus = BookStatus.PENDING
    cleaned_at: Optional[str] = None
    indexed_at: Optional[str] = None
    chunk_count: int = 0
    char_count: int = 0
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "source_files": self.source_files,
            "source_hash": self.source_hash,
            "status": self.status.value,
            "cleaned_at": self.cleaned_at,
            "indexed_at": self.indexed_at,
            "chunk_count": self.chunk_count,
            "char_count": self.char_count,
            "error": self.error
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "BookRecord":
        return cls(
            source_files=data.get("source_files", []),
            source_hash=data.get("source_hash", ""),
            status=BookStatus(data.get("status", "pending")),
            cleaned_at=data.get("cleaned_at"),
            indexed_at=data.get("indexed_at"),
            chunk_count=data.get("chunk_count", 0),
            char_count=data.get("char_count", 0),
            error=data.get("error")
        )


class StatusManager:
    """处理状态管理器"""

    VERSION = "1.0"

    def __init__(self, status_file: Path):
        self.status_file = Path(status_file)
        self.data = self._load()

    def _load(self) -> Dict[str, Any]:
        """加载状态文件"""
        if self.status_file.exists():
            try:
                with open(self.status_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"[警告] 加载状态文件失败: {e}")

        return {
            "version": self.VERSION,
            "last_full_rebuild": None,
            "books": {}
        }

    def _save(self) -> None:
        """保存状态文件"""
        self.status_file.parent.mkdir(parents=True, exist_ok=True)
        with open(self.status_file, 'w', encoding='utf-8') as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def compute_hash(self, files: List[Path]) -> str:
        """计算多个文件的合并哈希"""
        hasher = hashlib.md5()
        for file_path in sorted(files):
            if file_path.exists():
                content = file_path.read_bytes()
                hasher.update(str(file_path.name).encode())
                hasher.update(str(file_path.stat().st_size).encode())
                hasher.update(str(file_path.stat().st_mtime).encode())
        return hasher.hexdigest()

    def get_book_record(self, book_name: str) -> Optional[BookRecord]:
        """获取书籍记录"""
        book_data = self.data["books"].get(book_name)
        if book_data:
            return BookRecord.from_dict(book_data)
        return None

    def set_book_record(self, book_name: str, record: BookRecord) -> None:
        """设置书籍记录"""
        self.data["books"][book_name] = record.to_dict()
        self._save()

    def mark_cleaned(self, book_name: str, source_files: List[str],
                     source_hash: str, char_count: int) -> None:
        """标记清洗完成（简化版，不更新状态文件)"""
        record = BookRecord(
            source_files=source_files,
            source_hash=source_hash,
            status=BookStatus.CLEANED,
            cleaned_at=datetime.now().isoformat(),
            char_count=char_count
        )
        self.data["books"][book_name] = record.to_dict()
        self._save()

    def mark_failed(self, book_name: str, error: str, source_files: List[str] = None) -> None:
        """标记处理失败"""
        existing = self.data["books"].get(book_name, {})
        record = BookRecord(
            source_files=existing.get("source_files", []),
            source_hash=existing.get("source_hash", ""),
            status=BookStatus.FAILED,
            error=error
        )
        self.set_book_record(book_name, record)

    def mark_indexed(self, book_name: str, chunk_count: int) -> None:
        """标记索引完成"""
        record = self.get_book_record(book_name)
        if record:
            record.status = BookStatus.INDEXED
            record.indexed_at = datetime.now().isoformat()
            record.chunk_count = chunk_count
            self.set_book_record(book_name, record)

    def mark_failed(self, book_name: str, error: str) -> None:
        """标记处理失败"""
        record = self.get_book_record(book_name)
        if record:
            record.status = BookStatus.FAILED
            record.error = error
            self.set_book_record(book_name, record)

    def needs_cleaning(self, book_name: str, current_hash: str) -> bool:
        """判断是否需要清洗"""
        record = self.get_book_record(book_name)
        if not record:
            return True
        if record.status == BookStatus.FAILED:
            return True
        if record.source_hash != current_hash:
            return True
        return False

    def needs_indexing(self, book_name: str) -> bool:
        """判断是否需要索引"""
        record = self.get_book_record(book_name)
        if not record:
            return True
        if record.status == BookStatus.FAILED:
            return True
        if record.status == BookStatus.CLEANED:
            return True
        return False

    def get_all_books(self) -> Dict[str, BookRecord]:
        """获取所有书籍记录"""
        return {
            name: BookRecord.from_dict(data)
            for name, data in self.data["books"].items()
        }

    def get_books_by_status(self, status: BookStatus) -> List[str]:
        """按状态获取书籍列表"""
        return [
            name for name, record in self.get_all_books().items()
            if record.status == status
        ]

    def mark_full_rebuild(self) -> None:
        """标记全量重建"""
        self.data["last_full_rebuild"] = datetime.now().isoformat()
        self._save()

    def clear_all(self) -> None:
        """清空所有状态"""
        self.data = {
            "version": self.VERSION,
            "last_full_rebuild": None,
            "books": {}
        }
        self._save()

    def get_stats(self) -> Dict[str, Any]:
        """获取统计信息"""
        books = self.get_all_books()
        status_counts = {}
        for status in BookStatus:
            status_counts[status.value] = len([
                b for b in books.values() if b.status == status
            ])

        return {
            "total_books": len(books),
            "status_counts": status_counts,
            "total_chunks": sum(b.chunk_count for b in books.values()),
            "total_chars": sum(b.char_count for b in books.values()),
            "last_full_rebuild": self.data.get("last_full_rebuild")
        }

    def print_status(self) -> None:
        """打印状态摘要"""
        stats = self.get_stats()
        print("\n" + "=" * 50)
        print("知识库处理状态")
        print("=" * 50)
        print(f"总书籍数: {stats['total_books']}")
        print(f"总分块数: {stats['total_chunks']}")
        print(f"总字符数: {stats['total_chars']:,}")
        print(f"上次全量重建: {stats['last_full_rebuild'] or '从未'}")
        print("\n状态分布:")
        for status, count in stats['status_counts'].items():
            print(f"  - {status}: {count}")
        print("=" * 50)
