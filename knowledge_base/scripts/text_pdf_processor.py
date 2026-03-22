"""
文字型 PDF 处理脚本
直接提取文字，生成 Markdown 文件（每本书一个 MD）
"""

import os
import fitz  # PyMuPDF
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading

# 配置
INPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/text_pdf")
OUTPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/processed")

# 线程数
NUM_WORKERS = 4

# 进度锁
progress_lock = threading.Lock()
completed_count = 0
total_count = 0


def extract_text_from_pdf(pdf_path: Path) -> str:
    """从 PDF 提取文字"""
    doc = fitz.open(pdf_path)
    text_parts = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()

        # 清理文字
        text = text.strip()
        if text:
            text_parts.append(text)

    doc.close()
    return "\n\n---\n\n".join(text_parts)


def process_pdf(pdf_path: Path) -> tuple[str, bool, int]:
    """处理单个 PDF"""
    try:
        # 提取文字
        text = extract_text_from_pdf(pdf_path)

        # 生成输出文件名
        base_name = pdf_path.stem
        output_path = OUTPUT_DIR / f"{base_name}.md"

        # 写入 Markdown
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(f"# {base_name}\n\n")
            f.write(f"<!-- Source: {pdf_path.name} -->\n\n")
            f.write(text)

        # 统计页数
        doc = fitz.open(pdf_path)
        pages = len(doc)
        doc.close()

        return pdf_path.name, True, pages

    except Exception as e:
        return pdf_path.name, False, str(e)


def main():
    global completed_count, total_count

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = list(INPUT_DIR.glob("*.pdf"))
    total_count = len(pdf_files)
    print(f"Found {total_count} text PDF files to process")
    print(f"Using {NUM_WORKERS} workers")
    print("=" * 50)

    # 多线程处理
    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {executor.submit(process_pdf, pdf): pdf for pdf in pdf_files}

        for future in as_completed(futures):
            pdf_path = futures[future]
            filename, success, info = future.result()

            with progress_lock:
                completed_count += 1

            if success:
                print(f"[{completed_count}/{total_count}] OK: {filename} ({info} pages)")
            else:
                print(f"[{completed_count}/{total_count}] FAIL: {filename} - {info}")

    print("=" * 50)
    print(f"Completed: {completed_count}/{total_count}")


if __name__ == "__main__":
    main()
