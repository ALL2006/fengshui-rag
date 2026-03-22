"""
GLM-OCR PDF 多线程处理脚本
使用多个 API Key 并行处理，大幅提升速度
"""

import os
import sys
import base64
import time
import json
import threading
import tempfile
import shutil
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue

import fitz  # PyMuPDF
from zai import ZhipuAiClient

# ============ 配置 ============
API_KEYS = [
    "df00af891f6a44e982a2d15e09a289c0.mRYzJooUP4fagCgL",  # 原来的
    "ddcd0de36bbd4711a35e6343ab64a2c6.zkTafyqMyPm4JYyp",
    "a3b7654b0736474c81a10f3ac3f3de00.08pYQtts737ptRL0",
    "269742809df74f459d1fff9b9a182fc8.cCWuKWbv3iTCcvym",
    "f99647c6aec849ef9b5de15a6b95b661.13dm9PJdexCNjttK",
    "d69c7311976641bea04a845d10d8dcaf.qw1zZErUAWz6jGAP",
    "78f90baa6d784754ae52023e8249cf2a.nroDkFyk5bEX4RFn",
    "d40097bf35de453abad597bbda1f0e75.Os6BVP736K2Z5Jsy",
    "a803ee5aefac495ebf1de988b51708e8.BUEyKYVS7gpvBwFN",
    "5fce3ee7a2ae40f0af7eea2de7e6d7d4.ORSuz21pn3jLanJN",
    "1cca502a1dad499ca7d285a84c8973d4.3h6lpg4sfzC6znv0",
]

INPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/split_pdf")
OUTPUT_DIR = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/processed")
PROGRESS_FILE = Path("E:/工作区/rag_system/rag_system_pro/knowledge_base/raw/books/ocr_progress.json")

# 图片限制
MAX_IMAGE_SIZE_MB = 5
MAX_IMAGE_DIMENSION = 6000

# 线程数 = API Key 数量
NUM_WORKERS = len(API_KEYS)

# 进度锁
progress_lock = threading.Lock()

# 初始化客户端池
client_pool = [ZhipuAiClient(api_key=key) for key in API_KEYS]
client_queue = Queue()
for i, client in enumerate(client_pool):
    client_queue.put((i, client))


def pdf_to_images(pdf_path: Path) -> list[Path]:
    """将 PDF 转换为图片，返回图片路径列表"""
    doc = fitz.open(pdf_path)
    image_paths = []

    # 使用系统临时目录
    temp_base = Path(tempfile.gettempdir()) / "glm_ocr_temp"
    temp_dir = temp_base / f"pdf_{hash(str(pdf_path))}_{threading.current_thread().name}"
    if temp_dir.exists():
        shutil.rmtree(temp_dir)
    temp_dir.mkdir(parents=True, exist_ok=True)

    dpi = 150
    for page_num in range(len(doc)):
        page = doc[page_num]
        zoom = dpi / 72
        mat = fitz.Matrix(zoom, zoom)
        pix = page.get_pixmap(matrix=mat)

        # 检查尺寸
        if pix.width > MAX_IMAGE_DIMENSION or pix.height > MAX_IMAGE_DIMENSION:
            scale = MAX_IMAGE_DIMENSION / max(pix.width, pix.height)
            mat = fitz.Matrix(zoom * scale, zoom * scale)
            pix = page.get_pixmap(matrix=mat)

        img_path = temp_dir / f"page_{page_num + 1:04d}.png"
        pix.save(str(img_path))

        # 检查文件大小
        if img_path.stat().st_size > MAX_IMAGE_SIZE_MB * 1024 * 1024:
            new_dpi = int(dpi * 0.7)
            mat = fitz.Matrix(new_dpi / 72, new_dpi / 72)
            pix = page.get_pixmap(matrix=mat)
            pix.save(str(img_path))

        image_paths.append(img_path)

    doc.close()
    return image_paths, temp_dir


def ocr_image(client, image_path: Path, client_idx: int) -> tuple[str, bool]:
    """调用 GLM-OCR API 处理单张图片"""
    with open(image_path, "rb") as f:
        img_base64 = base64.b64encode(f.read()).decode()

    for attempt in range(3):
        try:
            response = client.layout_parsing.create(
                model="glm-ocr",
                file=f"data:image/png;base64,{img_base64}"
            )
            return response.md_results, True
        except Exception as e:
            error_msg = str(e)
            if "1301" in error_msg:
                return f"\n\n[Content filtered]\n\n", False
            if "429" in error_msg or "1113" in error_msg:
                # 速率限制，等待后重试
                time.sleep(2 + attempt)
                continue
            if attempt < 2:
                time.sleep(1)
            else:
                return f"\n\n[Error: {e}]\n\n", False

    return "", False


def process_pdf(pdf_path: Path, client_idx: int, client: ZhipuAiClient) -> tuple[str, bool, int]:
    """处理单个 PDF 文件"""
    thread_name = threading.current_thread().name

    # 转换为图片
    images, temp_dir = pdf_to_images(pdf_path)

    # OCR 处理
    markdown_parts = []
    success_count = 0

    for i, img_path in enumerate(images):
        try:
            md_content, success = ocr_image(client, img_path, client_idx)
            markdown_parts.append(md_content)
            if success:
                success_count += 1
        except Exception as e:
            markdown_parts.append(f"\n\n[Error on page {i + 1}: {e}]\n\n")

        time.sleep(0.3)  # 轻微延迟

    # 生成输出文件
    base_name = pdf_path.stem
    output_path = OUTPUT_DIR / f"{base_name}.md"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# {base_name}\n\n")
        f.write(f"<!-- Source: {pdf_path.name} -->\n\n")
        f.write("\n\n---\n\n".join(markdown_parts))

    # 清理临时目录
    if temp_dir.exists():
        shutil.rmtree(temp_dir)

    return pdf_path.name, True, success_count


def load_progress() -> dict:
    """加载处理进度"""
    if PROGRESS_FILE.exists():
        with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {"completed": [], "failed": []}


def save_progress(progress: dict):
    """保存处理进度"""
    with progress_lock:
        with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)


def worker(pdf_path: Path, client_idx: int, client: ZhipuAiClient, progress: dict):
    """工作线程"""
    try:
        filename, success, pages = process_pdf(pdf_path, client_idx, client)
        with progress_lock:
            if success:
                progress["completed"].append(filename)
                print(f"[OK] {filename} ({pages} pages) - Key{client_idx + 1}")
            else:
                progress["failed"].append({"file": filename, "error": "Processing failed"})
                print(f"[FAIL] {filename} - Key{client_idx + 1}")
        save_progress(progress)
    except Exception as e:
        with progress_lock:
            progress["failed"].append({"file": pdf_path.name, "error": str(e)})
            print(f"[ERROR] {pdf_path.name}: {e}")
        save_progress(progress)
    finally:
        # 归还客户端
        client_queue.put((client_idx, client))


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # 获取所有 PDF 文件
    pdf_files = sorted(INPUT_DIR.glob("*.pdf"))
    print(f"Found {len(pdf_files)} PDF files")

    # 加载进度
    progress = load_progress()
    completed = set(progress["completed"])

    # 过滤已完成的文件
    pending = [f for f in pdf_files if f.name not in completed]
    print(f"Pending: {len(pending)} files, Completed: {len(completed)}")

    if not pending:
        print("All files already processed!")
        return

    # 使用线程池并行处理
    print(f"Starting {NUM_WORKERS} workers with {len(API_KEYS)} API keys...")

    with ThreadPoolExecutor(max_workers=NUM_WORKERS) as executor:
        futures = {}
        pdf_iter = iter(pending)

        # 初始分配任务
        for _ in range(min(NUM_WORKERS, len(pending))):
            try:
                pdf_path = next(pdf_iter)
                idx, client = client_queue.get()
                future = executor.submit(worker, pdf_path, idx, client, progress)
                futures[future] = (pdf_path, idx)
            except StopIteration:
                break

        # 处理完成的任务，分配新任务
        completed_count = 0
        for future in as_completed(futures):
            completed_count += 1
            pdf_path, returned_idx = futures[future]

            # 分配新任务
            try:
                next_pdf = next(pdf_iter)
                idx, client = client_queue.get()
                new_future = executor.submit(worker, next_pdf, idx, client, progress)
                futures[new_future] = (next_pdf, idx)
            except StopIteration:
                pass

            # 打印进度
            print(f"Progress: {completed_count + len(completed)}/{len(pdf_files)}")

    print("\n" + "=" * 50)
    print(f"Completed: {len(progress['completed'])}")
    print(f"Failed: {len(progress['failed'])}")

    if progress["failed"]:
        print("\nFailed files:")
        for item in progress["failed"]:
            print(f"  - {item['file']}: {item['error']}")


if __name__ == "__main__":
    main()
