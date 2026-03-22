# -*- coding: utf-8 -*-
"""
重试失败的书籍索引
"""
import os
import sys
import asyncio
from pathlib import Path

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "backend"))

from dotenv import load_dotenv
env_file = Path(__file__).parent.parent.parent / "backend" / ".env"
if env_file.exists():
    load_dotenv(env_file)

from status_manager import StatusManager, BookStatus


async def retry_failed_books():
    """重试所有失败的书籍"""
    from stages.indexer import IndexerStage

    status_manager = StatusManager(Path(__file__).parent.parent / "metadata" / "processing_status.json")
    cleaned_dir = Path(__file__).parent.parent / "cleaned"

    # 获取失败的书籍
    failed_books = status_manager.get_books_by_status(BookStatus.FAILED)

    if not failed_books:
        print("没有失败的书籍需要重试")
        return

    print(f"发现 {len(failed_books)} 本失败的书籍:")
    for book in failed_books:
        record = status_manager.get_book_record(book)
        print(f"  - {book}: {record.error}")

    print("\n开始重试...")

    indexer = IndexerStage(cleaned_dir, status_manager)

    success_count = 0
    for i, book_name in enumerate(failed_books, 1):
        book_path = cleaned_dir / f"{book_name}.md"
        if not book_path.exists():
            print(f"[{i}/{len(failed_books)}] {book_name} - 文件不存在")
            continue

        print(f"[{i}/{len(failed_books)}] {book_name}...", end=" ", flush=True)

        # 重置状态为 cleaned，这样 needs_indexing 会返回 True
        record = status_manager.get_book_record(book_name)
        if record:
            record.status = BookStatus.CLEANED
            record.error = None
            status_manager.set_book_record(book_name, record)

        try:
            success, message, chunk_count = await indexer.process_book(book_path, force=True)

            if success:
                success_count += 1
                print(f"[OK] {message}")
            else:
                print(f"[FAIL] {message}")
                status_manager.mark_failed(book_name, message)
        except Exception as e:
            print(f"[FAIL] 异常: {e}")
            status_manager.mark_failed(book_name, str(e))

    print(f"\n重试完成: {success_count}/{len(failed_books)} 成功")

    # 显示最终状态
    status_manager.print_status()


if __name__ == "__main__":
    asyncio.run(retry_failed_books())
