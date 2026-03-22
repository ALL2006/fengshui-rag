# -*- coding: utf-8 -*-
"""
知识库处理 Pipeline - 统一入口

用法：
    python scripts/pipeline.py                  # 增量更新
    python scripts/pipeline.py --full           # 全量重建
    python scripts/pipeline.py --clean-only     # 只清洗
    python scripts/pipeline.py --index-only     # 只索引
    python scripts/pipeline.py --status         # 查看状态
    python scripts/pipeline.py --validate       # 验证数据完整性
"""
import os
import sys
import asyncio
import argparse
from pathlib import Path
from datetime import datetime

# 确保能找到 backend 模块
BACKEND_DIR = Path(__file__).parent.parent.parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from status_manager import StatusManager
from stages.cleaner import CleanerStage
from stages.indexer import IndexerStage


# 默认路径
BASE_DIR = Path(__file__).parent.parent
PROCESSED_DIR = BASE_DIR / "processed"
CLEANED_DIR = BASE_DIR / "cleaned"
METADATA_DIR = BASE_DIR / "metadata"
STATUS_FILE = METADATA_DIR / "processing_status.json"


def print_banner():
    """打印 Banner"""
    print("\n" + "=" * 60)
    print("  古籍知识库处理 Pipeline")
    print("  " + datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
    print("=" * 60)


async def run_incremental(clean: bool = True, index: bool = True):
    """增量更新"""
    print_banner()
    print("模式: 增量更新\n")

    status_manager = StatusManager(STATUS_FILE)

    if clean:
        cleaner = CleanerStage(PROCESSED_DIR, CLEANED_DIR, status_manager)
        cleaner.run(force=False)

    if index:
        indexer = IndexerStage(CLEANED_DIR, status_manager)
        await indexer.run(force=False)

    status_manager.print_status()


async def run_full():
    """全量重建"""
    print_banner()
    print("模式: 全量重建\n")

    status_manager = StatusManager(STATUS_FILE)

    # 清空状态
    print("清空处理状态...")
    status_manager.clear_all()
    status_manager.mark_full_rebuild()

    # 清空向量库
    print("清空向量库...")
    indexer = IndexerStage(CLEANED_DIR, status_manager)
    await indexer._ensure_components()
    await indexer.clear_all()

    # 运行清洗
    cleaner = CleanerStage(PROCESSED_DIR, CLEANED_DIR, status_manager)
    cleaner.run(force=True)

    # 运行索引
    await indexer.run(force=True)

    status_manager.print_status()


async def run_clean_only():
    """只执行清洗"""
    print_banner()
    print("模式: 仅清洗\n")

    status_manager = StatusManager(STATUS_FILE)
    cleaner = CleanerStage(PROCESSED_DIR, CLEANED_DIR, status_manager)
    cleaner.run(force=False)

    status_manager.print_status()


async def run_index_only():
    """只执行索引"""
    print_banner()
    print("模式: 仅索引\n")

    status_manager = StatusManager(STATUS_FILE)
    indexer = IndexerStage(CLEANED_DIR, status_manager)
    await indexer.run(force=False)

    status_manager.print_status()


def show_status():
    """显示处理状态"""
    status_manager = StatusManager(STATUS_FILE)
    status_manager.print_status()


async def validate():
    """验证数据完整性"""
    print_banner()
    print("模式: 数据验证\n")

    status_manager = StatusManager(STATUS_FILE)

    # 检查 cleaned 目录
    cleaned_files = list(CLEANED_DIR.glob("*.md"))
    print(f"cleaned/ 目录文件数: {len(cleaned_files)}")

    # 检查状态记录
    books = status_manager.get_all_books()
    indexed_count = len([b for b in books.values() if b.status.value == "indexed"])
    print(f"状态记录 - 已索引: {indexed_count}")

    # 检查向量库
    indexer = IndexerStage(CLEANED_DIR, status_manager)
    await indexer._ensure_components()
    vector_count = indexer._vector_store.collection.count()
    print(f"向量库文档数: {vector_count}")

    # 验证一致性
    print("\n验证结果:")
    issues = []

    if len(cleaned_files) != len(books):
        issues.append(f"⚠️  cleaned 文件数 ({len(cleaned_files)}) 与状态记录 ({len(books)}) 不一致")

    if indexed_count > len(cleaned_files):
        issues.append(f"⚠️  已索引书籍数 ({indexed_count}) 超过 cleaned 文件数 ({len(cleaned_files)})")

    if vector_count == 0 and indexed_count > 0:
        issues.append("⚠️  向量库为空但有已索引记录")

    if issues:
        for issue in issues:
            print(issue)
        print("\n建议运行: python scripts/pipeline.py --full")
    else:
        print("✅ 数据完整性验证通过")


def main():
    parser = argparse.ArgumentParser(
        description="古籍知识库处理 Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  python scripts/pipeline.py              # 增量更新
  python scripts/pipeline.py --full       # 全量重建
  python scripts/pipeline.py --status     # 查看状态
  python scripts/pipeline.py --validate   # 验证数据
        """
    )

    parser.add_argument('--full', action='store_true', help='全量重建')
    parser.add_argument('--clean-only', action='store_true', help='只执行清洗')
    parser.add_argument('--index-only', action='store_true', help='只执行索引')
    parser.add_argument('--status', action='store_true', help='查看处理状态')
    parser.add_argument('--validate', action='store_true', help='验证数据完整性')

    args = parser.parse_args()

    # 确保目录存在
    METADATA_DIR.mkdir(parents=True, exist_ok=True)
    CLEANED_DIR.mkdir(parents=True, exist_ok=True)

    if args.status:
        show_status()
    elif args.validate:
        asyncio.run(validate())
    elif args.full:
        asyncio.run(run_full())
    elif args.clean_only:
        asyncio.run(run_clean_only())
    elif args.index_only:
        asyncio.run(run_index_only())
    else:
        # 默认：增量更新
        asyncio.run(run_incremental())


if __name__ == "__main__":
    main()
