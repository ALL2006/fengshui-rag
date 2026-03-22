#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
知识库 PDF 批量处理脚本
- 使用 glmocr 处理 image_pdf（扫描版 PDF）
- 使用 PyMuPDF 提取 text_pdf（文字版 PDF）
- 输出到 processed/ 目录
"""
import os
import sys
import time
from pathlib import Path
from datetime import datetime

# 配置
ZHIPU_API_KEY = "df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL"

# 目录配置
BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "raw" / "books"
IMAGE_PDF_DIR = RAW_DIR / "image_pdf"
TEXT_PDF_DIR = RAW_DIR / "text_pdf"
PROCESSED_DIR = BASE_DIR / "processed"


def setup_dirs():
    """创建必要的目录"""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    print(f"输出目录: {PROCESSED_DIR}")


def process_image_pdf(file_path: Path, ocr) -> tuple[bool, str]:
    """
    使用 glmocr 处理扫描版 PDF
    返回: (成功与否, 内容或错误信息)
    """
    try:
        print(f"  正在 OCR 识别...")
        result = ocr.parse(str(file_path))
        content = result.markdown_result
        return True, content
    except Exception as e:
        return False, f"OCR 错误: {str(e)}"


def process_text_pdf(file_path: Path) -> tuple[bool, str]:
    """
    使用 PyMuPDF 提取文字版 PDF
    返回: (成功与否, 内容或错误信息)
    """
    try:
        import fitz  # PyMuPDF

        doc = fitz.open(str(file_path))
        text_parts = []

        for page_num, page in enumerate(doc, 1):
            text = page.get_text()
            if text.strip():
                text_parts.append(f"--- 第 {page_num} 页 ---\n{text}")

        doc.close()
        content = "\n\n".join(text_parts)
        return True, content
    except Exception as e:
        return False, f"提取错误: {str(e)}"


def save_processed(filename: str, content: str, source_type: str):
    """保存处理后的文本"""
    # 生成输出文件名
    base_name = Path(filename).stem
    output_file = PROCESSED_DIR / f"{base_name}.md"

    # 添加元信息头
    header = f"""---
文件名: {filename}
来源类型: {source_type}
处理时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
字符数: {len(content)}
---

"""
    full_content = header + content

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(full_content)

    return output_file


def process_image_pdfs():
    """批量处理 image_pdf 目录"""
    print("\n" + "=" * 60)
    print("处理 image_pdf（扫描版 PDF）")
    print("=" * 60)

    from glmocr import GlmOcr
    ocr = GlmOcr(api_key=ZHIPU_API_KEY)

    pdf_files = list(IMAGE_PDF_DIR.glob("*.pdf"))
    print(f"找到 {len(pdf_files)} 个文件")

    success_count = 0
    fail_count = 0

    for i, pdf_file in enumerate(pdf_files, 1):
        size_mb = pdf_file.stat().st_size / 1024 / 1024
        print(f"\n[{i}/{len(pdf_files)}] {pdf_file.name} ({size_mb:.2f} MB)")

        start_time = time.time()
        success, content = process_image_pdf(pdf_file, ocr)
        elapsed = time.time() - start_time

        if success:
            output_file = save_processed(pdf_file.name, content, "OCR识别")
            print(f"  ✓ 成功: {len(content)} 字符, 耗时 {elapsed:.1f}s")
            print(f"  保存到: {output_file.name}")
            success_count += 1
        else:
            print(f"  ✗ 失败: {content}")
            fail_count += 1

    print(f"\nimage_pdf 处理完成: 成功 {success_count}, 失败 {fail_count}")
    return success_count, fail_count


def process_text_pdfs():
    """批量处理 text_pdf 目录"""
    print("\n" + "=" * 60)
    print("处理 text_pdf（文字版 PDF）")
    print("=" * 60)

    pdf_files = list(TEXT_PDF_DIR.glob("*.pdf"))
    print(f"找到 {len(pdf_files)} 个文件")

    success_count = 0
    fail_count = 0

    for i, pdf_file in enumerate(pdf_files, 1):
        size_mb = pdf_file.stat().st_size / 1024 / 1024
        print(f"\n[{i}/{len(pdf_files)}] {pdf_file.name} ({size_mb:.2f} MB)")

        start_time = time.time()
        success, content = process_text_pdf(pdf_file)
        elapsed = time.time() - start_time

        if success:
            output_file = save_processed(pdf_file.name, content, "文本提取")
            print(f"  ✓ 成功: {len(content)} 字符, 耗时 {elapsed:.1f}s")
            print(f"  保存到: {output_file.name}")
            success_count += 1
        else:
            print(f"  ✗ 失败: {content}")
            fail_count += 1

    print(f"\ntext_pdf 处理完成: 成功 {success_count}, 失败 {fail_count}")
    return success_count, fail_count


def main():
    """主函数"""
    print("=" * 60)
    print("知识库 PDF 批量处理")
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 60)

    setup_dirs()

    total_start = time.time()

    # 处理 image_pdf
    img_success, img_fail = process_image_pdfs()

    # 处理 text_pdf
    txt_success, txt_fail = process_text_pdfs()

    # 汇总
    total_elapsed = time.time() - total_start
    total_success = img_success + txt_success
    total_fail = img_fail + txt_fail

    print("\n" + "=" * 60)
    print("处理完成!")
    print("=" * 60)
    print(f"总成功: {total_success}")
    print(f"总失败: {total_fail}")
    print(f"总耗时: {total_elapsed / 60:.1f} 分钟")
    print(f"输出目录: {PROCESSED_DIR}")

    # 列出处理后的文件
    processed_files = list(PROCESSED_DIR.glob("*.md"))
    print(f"\n已处理文件 ({len(processed_files)} 个):")
    for f in sorted(processed_files):
        size_kb = f.stat().st_size / 1024
        print(f"  - {f.name} ({size_kb:.1f} KB)")


if __name__ == "__main__":
    main()
