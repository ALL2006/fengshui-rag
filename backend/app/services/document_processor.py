"""
文档处理服务 - 安全版本
"""
import os
import re
import uuid
import asyncio
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from fastapi import UploadFile
import aiofiles

from app.core.config import settings
from app.core.exceptions import (
    FileUploadError,
    FileTypeNotAllowedError,
    FileTooLargeError
)
from app.services.embedding import get_embedding_service
from app.services.semantic_chunker import SemanticChunker, ChunkerConfig, ChunkLevel


class DocumentProcessor:
    """文档处理服务（安全版本）"""

    _instance: Optional["DocumentProcessor"] = None

    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return

        self.embedding_service = get_embedding_service()
        self.chunk_size = settings.RAG_CHUNK_SIZE
        self.chunk_overlap = settings.RAG_CHUNK_OVERLAP

        # 语义切分配置
        self.use_semantic_chunking = settings.SEMANTIC_CHUNKING_ENABLED
        if self.use_semantic_chunking:
            self.semantic_chunker = SemanticChunker(ChunkerConfig(
                target_chunk_size=settings.SEMANTIC_CHUNK_SIZE,
                max_chunk_size=settings.SEMANTIC_CHUNK_SIZE * 2,
                min_chunk_size=settings.SEMANTIC_MIN_CHUNK_SIZE,
                semantic_threshold=settings.SEMANTIC_THRESHOLD,
                use_semantic_boundaries=True,
                enable_recursive=True
            ))
        else:
            self.semantic_chunker = None

        self._initialized = True

    # ==================== 文件上传安全处理 ====================

    async def process_upload_from_bytes(
        self,
        content: bytes,
        filename: str,
        content_type: str = None
    ) -> Dict[str, Any]:
        """
        从字节流处理上传的文件（用于异步任务）

        包含完整的安全检查：
        - 文件类型验证
        - 文件大小限制
        - 安全文件名
        """
        # 1. 验证文件扩展名
        await self._validate_file_extension(filename)

        # 2. 验证文件大小
        size = len(content)
        max_size = settings.max_upload_size_bytes
        if size > max_size:
            raise FileTooLargeError(settings.MAX_UPLOAD_SIZE_MB)

        # 3. 生成安全文件名
        safe_filename = self._generate_safe_filename(filename)

        # 4. 安全保存文件
        file_path = await self._save_bytes_safely(content, safe_filename)

        # 5. 处理文档
        try:
            result = await self.process_document(file_path)
            result["filename"] = safe_filename
            result["original_filename"] = filename
            return result
        except Exception as e:
            # 处理失败时删除文件
            if os.path.exists(file_path):
                os.remove(file_path)
            raise

    async def _save_bytes_safely(self, content: bytes, safe_filename: str) -> str:
        """安全保存字节流到文件"""
        # 确保上传目录存在
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        # 构建安全的文件路径
        file_path = os.path.normpath(
            os.path.join(settings.UPLOAD_DIR, safe_filename)
        )

        # 验证路径是否在允许的目录内（防止路径遍历）
        if not file_path.startswith(os.path.abspath(settings.UPLOAD_DIR)):
            raise FileUploadError("非法的文件路径")

        # 异步保存文件
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)

        return file_path

    async def process_upload(self, file: UploadFile) -> Dict[str, Any]:
        """
        安全处理上传的文件

        包含完整的安全检查：
        - 文件类型验证
        - 文件大小限制
        - 安全文件名
        - 路径遍历防护
        """
        # 1. 验证文件扩展名
        await self._validate_file_extension(file.filename)

        # 2. 验证文件大小
        await self._validate_file_size(file)

        # 3. 生成安全文件名
        safe_filename = self._generate_safe_filename(file.filename)

        # 4. 安全保存文件
        file_path = await self._save_file_safely(file, safe_filename)

        # 5. 处理文档
        try:
            result = await self.process_document(file_path)
            result["filename"] = safe_filename
            result["original_filename"] = file.filename
            return result
        except Exception as e:
            # 处理失败时删除文件
            if os.path.exists(file_path):
                os.remove(file_path)
            raise

    async def _validate_file_extension(self, filename: str) -> None:
        """验证文件扩展名"""
        if not filename:
            raise FileUploadError("文件名不能为空")

        ext = Path(filename).suffix.lower()

        if ext not in settings.ALLOWED_EXTENSIONS:
            raise FileTypeNotAllowedError(settings.ALLOWED_EXTENSIONS)

    async def _validate_file_size(self, file: UploadFile) -> None:
        """验证文件大小"""
        # 读取文件内容以获取大小
        content = await file.read()
        await file.seek(0)  # 重置指针

        size = len(content)
        max_size = settings.max_upload_size_bytes

        if size > max_size:
            raise FileTooLargeError(settings.MAX_UPLOAD_SIZE_MB)

    def _generate_safe_filename(self, original_filename: str) -> str:
        """
        生成安全的文件名

        - 使用 UUID 避免冲突
        - 保留原始扩展名
        - 移除路径遍历字符
        """
        # 获取扩展名
        ext = Path(original_filename).suffix.lower()

        # 使用 UUID 生成唯一文件名
        unique_id = str(uuid.uuid4())[:8]

        # 清理原始文件名（移除危险字符）
        safe_name = re.sub(r'[^\w\-_.]', '_', Path(original_filename).stem)
        safe_name = safe_name[:50]  # 限制长度

        return f"{safe_name}_{unique_id}{ext}"

    async def _save_file_safely(self, file: UploadFile, safe_filename: str) -> str:
        """安全保存文件"""
        # 确保上传目录存在
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

        # 构建安全的文件路径
        file_path = os.path.normpath(
            os.path.join(settings.UPLOAD_DIR, safe_filename)
        )

        # 验证路径是否在允许的目录内（防止路径遍历）
        if not file_path.startswith(os.path.abspath(settings.UPLOAD_DIR)):
            raise FileUploadError("非法的文件路径")

        # 异步保存文件
        async with aiofiles.open(file_path, 'wb') as f:
            content = await file.read()
            await f.write(content)

        return file_path

    # ==================== 文档处理 ====================

    async def process_document(self, file_path: str) -> Dict[str, Any]:
        """
        处理单个文档：提取文本、分块、向量化
        """
        # 获取文件扩展名
        ext = Path(file_path).suffix.lower()

        # 根据扩展名选择解析器
        text = await self._extract_text(file_path, ext)

        # 分块（支持语义切分）
        if self.use_semantic_chunking and self.semantic_chunker:
            chunks = await self.semantic_chunker.chunk(text, file_path)
            # 转换为兼容格式
            chunks = [
                {
                    "text": chunk.text,
                    "source_file": chunk.source_file,
                    "embedding": chunk.embedding,
                    "metadata": {
                        **chunk.metadata,
                        "level": chunk.level.value,
                        "start_offset": chunk.start_offset,
                        "end_offset": chunk.end_offset,
                        "chunking_method": "semantic"
                    }
                }
                for chunk in chunks
            ]
        else:
            chunks = self._split_text_into_chunks(text, file_path)
            # 异步生成嵌入
            chunk_texts = [chunk["text"] for chunk in chunks]
            embeddings = await self.embedding_service.embed_texts_async(chunk_texts)
            # 添加嵌入向量
            for chunk, embedding in zip(chunks, embeddings):
                chunk["embedding"] = embedding

        return {
            "chunks": chunks,
            "chunks_count": len(chunks),
            "text_length": len(text),
            "chunking_method": "semantic" if self.use_semantic_chunking else "fixed"
        }

    async def _extract_text(self, file_path: str, ext: str) -> str:
        """根据文件类型提取文本"""
        try:
            if ext == '.docx':
                from unstructured.partition.docx import partition_docx
                elements = partition_docx(filename=file_path)
                return "\n".join([str(el.text) for el in elements if el.text])

            elif ext == '.pdf':
                import fitz  # pymupdf
                doc = fitz.open(file_path)
                text_parts = []
                for page in doc:
                    text_parts.append(page.get_text())
                doc.close()
                return "\n".join(text_parts)

            elif ext in ['.txt', '.md']:
                async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
                    return await f.read()

            else:
                raise FileUploadError(f"不支持的文件类型: {ext}")

        except Exception as e:
            if isinstance(e, FileUploadError):
                raise
            raise FileUploadError(f"文档解析失败: {str(e)}")

    async def process_all_documents(self) -> Dict[str, Any]:
        """
        处理知识库目录中的所有文档
        """
        all_chunks = []
        total_documents = 0
        errors = []

        # 遍历知识库目录
        for root, dirs, files in os.walk(settings.KNOWLEDGE_BASE_PATH):
            for file in files:
                ext = Path(file).suffix.lower()

                if ext in settings.ALLOWED_EXTENSIONS:
                    file_path = os.path.join(root, file)

                    try:
                        result = await self.process_document(file_path)
                        all_chunks.extend(result["chunks"])
                        total_documents += 1
                        print(f"✓ 已处理: {file}")
                    except Exception as e:
                        errors.append({"file": file, "error": str(e)})
                        print(f"✗ 处理失败: {file} - {e}")

        return {
            "documents_count": total_documents,
            "chunks": all_chunks,
            "chunks_count": len(all_chunks),
            "errors": errors
        }

    def _split_text_into_chunks(self, text: str, source_file: str) -> List[Dict[str, Any]]:
        """
        智能分块（针对风水内容优化）
        """
        # 规范化文本
        text = re.sub(r'\s+', ' ', text).strip()

        # 风水内容的章节模式
        section_patterns = [
            r'第[一二三四五六七八九十百千万\d]+课[：:]',
            r'第[一二三四五六七八九十百千万\d]+节[：:]',
            r'第[一二三四五六七八九十百千万\d]+章[：:]',
            r'[一二三四五六七八九十百千万]+、',
            r'\d+[\.、]\s',
        ]

        chunks = []

        # 尝试按章节分割
        for pattern in section_patterns:
            matches = list(re.finditer(pattern, text))
            if matches and len(matches) > 1:
                for i, match in enumerate(matches):
                    start = match.start()
                    end = matches[i + 1].start() if i + 1 < len(matches) else len(text)

                    section_text = text[start:end].strip()

                    if len(section_text) > self.chunk_size:
                        # 大章节继续分割
                        sub_chunks = self._split_large_text(section_text, source_file)
                        chunks.extend(sub_chunks)
                    else:
                        chunks.append({
                            "text": section_text,
                            "source_file": source_file,
                            "metadata": {
                                "type": "section",
                                "section_title": match.group().strip()
                            }
                        })
                break
        else:
            # 无明显章节，按固定大小分割
            chunks = self._split_large_text(text, source_file)

        return chunks

    def _split_large_text(self, text: str, source_file: str) -> List[Dict[str, Any]]:
        """将大文本分割为重叠块"""
        chunks = []
        text_length = len(text)

        for i in range(0, text_length, self.chunk_size - self.chunk_overlap):
            chunk_text = text[i:i + self.chunk_size]

            if chunk_text.strip():
                chunks.append({
                    "text": chunk_text.strip(),
                    "source_file": source_file,
                    "metadata": {
                        "type": "chunk",
                        "start_char": i,
                        "end_char": min(i + self.chunk_size, text_length)
                    }
                })

        return chunks


# 单例实例
_document_processor: Optional[DocumentProcessor] = None


def get_document_processor() -> DocumentProcessor:
    """
    获取文档处理器单例（用于依赖注入）
    """
    global _document_processor
    if _document_processor is None:
        _document_processor = DocumentProcessor()
    return _document_processor
