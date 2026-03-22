"""
GLM-OCR PDF 处理脚本
将 PDF 转换为图片，调用智谱 GLM-OCR API，生成 Markdown 文件
"""

import os
import sys
import base64
import time
import json
import fitz  # PyMuPDF
from pathlib import Path
from zai import ZhipuAiClient

# 配置
API_KEY = "df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL"
INPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/split_pdf")
OUTPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/processed")
PROGRESS_FILE = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/ocr_progress.json")

# 图片限制
MAX_IMAGE_SIZE_MB = 5
MAX_IMAGE_DIMENSION = 6000

# 初始化客户端
client = ZhipuAiClient(api_key=API_KEY)


def pdf_to_images(pdf_path: Path, output_dir: Path, dpi: int = 150) -> list[Path]:
    """将 PDF 转换为图片，返回图片路径列表"""
    import tempfile
    import shutil

    doc = fitz.open(pdf_path)
    image_paths = []

    # 使用系统临时目录（避免中文路径问题）
    temp_base = Path(tempfile.gettempdir()) / "glm_ocr_temp"
    temp_dir = temp_base / f"pdf_{hash(str(pdf_path))}"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    for page_num in range(len(doc)):
        page = doc[page_num]

        # 计算缩放比例以适应限制
        zoom = dpi / 72
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        # 检查尺寸
        if pix.width > MAX_IMAGE_DIMENSION or pix.height > MAX_IMAGE_DIMENSION:
            scale = MAX_IMAGE_DIMENSION / max(pix.width, pix.height)
            mat = fitz.Matrix(zoom * scale, zoom * scale)
            pix = page.get_pixmap(matrix=mat)

        # 保存图片（使用纯ASCII路径）
        img_path = temp_dir / f"page_{page_num + 1:04d}.png"
        pix.save(str(img_path))

        # 检查文件大小，如果太大则压缩
        if img_path.stat().st_size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
            # 降低 DPI 重新生成
            new_dpi = int(dpi * 0.7)
            mat = fitz.Matrix(new_dpi / 72, new_dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            pix.save(str(img_path))

        image_paths.append(img_path)

    doc.close()
    return image_paths


def ocr_image(image_path: Path, retry: int = 3) -> tuple[str, bool]:
    """调用 GLM-OCR API 处理单张图片，返回 (Markdown 内容, 是否成功)"""
    with open(image_path, "rb") as f:
        img_base64 = base64.b64encode(f.read()).decode()

    for attempt in range(retry):
        try:
            response = client.layout_parsing.create(
                model="glm-ocr",
                file=f"data:image/png;base64,{img_base64}"
            )
            return response.md_results, True
        except Exception as e:
            error_msg = str(e)
            # 内容审核错误，跳过不重试
            if "1301" in error_msg or "content" in error_msg.lower():
                print(f"  [SKIP] Content filter triggered")
                return f"\n\n[Content filtered - page skipped]\n\n", False
            if attempt < retry - 1:
                print(f"  Retry {attempt + 1}/{retry}: {e}")
                time.sleep(2)
            else:
                return f"\n\n[Error: {e}]\n\n", False

    return "", False


def process_pdf(pdf_path: Path, output_dir: Path) -> Path:
    """处理单个 PDF 文件，生成 Markdown"""
    print(f"\nProcessing: {pdf_path.name}")

    # 转换为图片
    print("  Converting to images...")
    images = pdf_to_images(pdf_path, output_dir)
    print(f"  Generated {len(images)} images")

    # OCR 处理
    markdown_parts = []
    success_count = 0
    for i, img_path in enumerate(images):
        print(f"  OCR: page {i + 1}/{len(images)}", end="\r")
        try:
            md_content, success = ocr_image(img_path)
            markdown_parts.append(md_content)
            if success:
                success_count += 1
        except Exception as e:
            print(f"\n  Error on page {i + 1}: {e}")
            markdown_parts.append(f"\n\n[Error: Failed to OCR page {i + 1}]\n\n")
        time.sleep(1.5)  # 避免 API 限流 (429错误)

    print(f"  OCR completed: {success_count}/{len(images)} pages successful")

    # 生成输出文件名
    base_name = pdf_path.stem
    output_path = output_dir / f"{base_name}.md"

    # 写入 Markdown
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# {base_name}\n\n")
        f.write(f"<!-- Source: {pdf_path.name} -->\n\n")
        f.write("\n\n---\n\n".join(markdown_parts))

    # 清理临时图片
    import tempfile
    import shutil
    temp_base = Path(tempfile.gettempdir()) / "glm_ocr_temp"
    temp_dir = temp_base / f"pdf_{hash(str(pdf_path))}"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)

    print(f"  Saved: {output_path.name}")
    return output_path


def load_progress() -> dict:
    """加载处理进度"""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"completed": [], "failed": []}


def save_progress(progress: dict):
    """保存处理进度"""
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def main():
    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files to process")

    # 加载进度
    progress = load_progress()
    completed = set(progress["completed"])

    # 按书籍分组
    books = {}
    for pdf in pdf_files:
        # 提取书名 (去掉 _partXX 后缀)
        base = pdf.stem
        if "_part" in base:
            book_name = base.rsplit("_part", 1)[0]
        else:
            book_name = base
        if book_name not in books:
            books[book_name] = []
        books[book_name].append(pdf)

    print(f"Grouped into {len(books)} books")

    # 处理每个 PDF
    for i, pdf in enumerate(pdf_files):
        if pdf.name in completed:
            print(f"[{i + 1}/{len(pdf_files)}] Skipping (completed): {pdf.name}")
            continue

        print(f"\n[{i + 1}/{len(pdf_files)}] Processing: {pdf.name}")
        try:
            process_pdf(pdf, OUTPUT_DIR)
            progress["completed"].append(pdf.name)
        except Exception as e:
            print(f"  FAILED: {e}")
            progress["failed"].append({"file": pdf.name, "error": str(e)})

        save_progress(progress)

    print("\n" + "=" * 50)
    print(f"Completed: {len(progress['completed'])}")
    print(f"Failed: {len(progress['failed'])}")

    if progress["failed"]:
        print("\nFailed files:")
        for item in progress["failed"]:
            print(f"  - {item['file']}: {item['error']}")


if __name__ == "__main__":
    main()
