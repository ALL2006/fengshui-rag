"""
递归语义切分器 - 基于语义边界的智能文档分割
"""
import re
import asyncio
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
from enum import Enum

from app.services.embedding import get_embedding_service
from app.core.config import settings


class ChunkLevel(str, Enum):
    """分块层级"""
    SECTION = "section"      # 章节
    PARAGRAPH = "paragraph"  # 段落
    SENTENCE = "sentence"    # 句子


@dataclass
class ChunkerConfig:
    """切分器配置"""
    # 目标chunk大小
    target_chunk_size: int = 512
    # 最大chunk大小
    max_chunk_size: int = 1024
    # 最小chunk大小
    min_chunk_size: int = 100
    # chunk之间的重叠
    chunk_overlap: int = 50
    # 语义相似度阈值（低于此值视为语义边界）
    semantic_threshold: float = 0.5
    # 是否启用递归分割
    enable_recursive: bool = True
    # 分割层级
    levels: List[ChunkLevel] = field(default_factory=lambda: [
        ChunkLevel.SECTION,
        ChunkLevel.PARAGRAPH,
        ChunkLevel.SENTENCE
    ])
    # 是否使用语义边界检测
    use_semantic_boundaries: bool = True
    # 批量计算嵌入的大小
    embedding_batch_size: int = 32


@dataclass
class DocumentChunk:
    """文档分块"""
    text: str
    level: ChunkLevel
    source_file: str
    start_offset: int = 0
    end_offset: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)
    embedding: Optional[List[float]] = None


class SemanticChunker:
    """
    递归语义切分器

    特点：
    1. 基于文档结构（标题、章节）进行初始分割
    2. 使用嵌入相似度检测语义边界
    3. 支持多层级递归分割（章节→段落→句子）
    4. 保持语义完整性
    """

    def __init__(self, config: Optional[ChunkerConfig] = None):
        self.config = config or ChunkerConfig()
        self.embedding_service = get_embedding_service()

        # 章节模式（针对中文文档优化）
        self.section_patterns = [
            # Markdown标题
            (r'^#{1,6}\s+.+$', 'markdown_heading'),
            # 中文章节
            (r'第[一二三四五六七八九十百千万\d]+[章节课][：:\s]', 'chinese_section'),
            # 数字编号
            (r'^\d+[\.\、]\s*.+', 'numbered_section'),
            # 中文章节编号
            (r'[一二三四五六七八九十]+[、\.]\s*.+', 'chinese_numbered'),
        ]

        # 段落分隔符
        self.paragraph_separator = r'\n\s*\n'

        # 句子分隔符（中英文）
        self.sentence_separator = r'(?<=[。！？.!?])\s*'

    async def chunk(self, text: str, source_file: str = "") -> List[DocumentChunk]:
        """
        主入口：对文本进行语义切分

        Args:
            text: 待切分的文本
            source_file: 源文件路径

        Returns:
            分块列表
        """
        # 1. 预处理文本
        text = self._preprocess_text(text)

        # 2. 检测文档结构
        structure = self._detect_structure(text)

        # 3. 基于结构的初始分割
        if structure['sections']:
            chunks = await self._split_by_structure(text, structure, source_file)
        else:
            # 无明显结构，按段落分割
            chunks = await self._split_by_paragraphs(text, source_file)

        # 4. 递归细分（如果启用）
        if self.config.enable_recursive:
            chunks = await self._recursive_split(chunks)

        # 5. 合并过小的块
        chunks = self._merge_small_chunks(chunks)

        # 6. 生成嵌入
        chunks = await self._generate_embeddings(chunks)

        return chunks

    def _preprocess_text(self, text: str) -> str:
        """预处理文本"""
        # 移除多余空白，但保留段落结构
        text = re.sub(r'[ \t]+', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text)
        return text.strip()

    def _detect_structure(self, text: str) -> Dict[str, Any]:
        """检测文档结构（标题、章节等）"""
        lines = text.split('\n')
        sections = []

        for i, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue

            for pattern, pattern_type in self.section_patterns:
                if re.match(pattern, line, re.MULTILINE):
                    # 计算字符偏移
                    char_offset = sum(len(lines[j]) + 1 for j in range(i))
                    sections.append({
                        'type': pattern_type,
                        'title': line,
                        'line_index': i,
                        'char_offset': char_offset
                    })
                    break

        return {
            'sections': sections,
            'total_lines': len(lines)
        }

    async def _split_by_structure(
        self,
        text: str,
        structure: Dict[str, Any],
        source_file: str
    ) -> List[DocumentChunk]:
        """基于检测到的结构进行分割"""
        chunks = []
        sections = structure['sections']

        for i, section in enumerate(sections):
            start = section['char_offset']
            end = sections[i + 1]['char_offset'] if i + 1 < len(sections) else len(text)

            section_text = text[start:end].strip()

            if len(section_text) < self.config.min_chunk_size:
                continue

            if len(section_text) > self.config.max_chunk_size:
                # 大章节继续按段落分割
                sub_chunks = await self._split_by_paragraphs(
                    section_text,
                    source_file,
                    parent_metadata={
                        'section_title': section['title'],
                        'section_type': section['type']
                    }
                )
                # 更新偏移量
                for chunk in sub_chunks:
                    chunk.start_offset += start
                    chunk.end_offset += start
                chunks.extend(sub_chunks)
            else:
                chunks.append(DocumentChunk(
                    text=section_text,
                    level=ChunkLevel.SECTION,
                    source_file=source_file,
                    start_offset=start,
                    end_offset=end,
                    metadata={
                        'section_title': section['title'],
                        'section_type': section['type']
                    }
                ))

        return chunks

    async def _split_by_paragraphs(
        self,
        text: str,
        source_file: str,
        parent_metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """按段落分割"""
        paragraphs = re.split(self.paragraph_separator, text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        if not paragraphs:
            return []

        chunks = []
        current_offset = 0

        for para in paragraphs:
            # 找到段落在原文中的位置
            start = text.find(para, current_offset)
            if start == -1:
                start = current_offset
            end = start + len(para)
            current_offset = end

            if len(para) < self.config.min_chunk_size:
                continue

            if len(para) > self.config.max_chunk_size:
                # 大段落继续按句子分割
                sub_chunks = await self._split_by_sentences(
                    para,
                    source_file,
                    start,
                    parent_metadata
                )
                chunks.extend(sub_chunks)
            else:
                metadata = parent_metadata.copy() if parent_metadata else {}
                metadata['type'] = 'paragraph'
                chunks.append(DocumentChunk(
                    text=para,
                    level=ChunkLevel.PARAGRAPH,
                    source_file=source_file,
                    start_offset=start,
                    end_offset=end,
                    metadata=metadata
                ))

        return chunks

    async def _split_by_sentences(
        self,
        text: str,
        source_file: str,
        base_offset: int = 0,
        parent_metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """按句子分割"""
        sentences = re.split(self.sentence_separator, text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return []

        # 如果启用语义边界检测
        if self.config.use_semantic_boundaries and len(sentences) > 1:
            return await self._semantic_sentence_split(
                sentences, text, source_file, base_offset, parent_metadata
            )

        # 否则按固定大小组合句子
        return self._combine_sentences(sentences, source_file, base_offset, parent_metadata)

    async def _semantic_sentence_split(
        self,
        sentences: List[str],
        original_text: str,
        source_file: str,
        base_offset: int,
        parent_metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """基于语义相似度分割句子"""
        # 计算句子嵌入
        embeddings = await self.embedding_service.embed_texts_async(sentences)

        # 检测语义边界
        boundaries = [0]  # 起始边界
        for i in range(1, len(sentences)):
            # 计算相邻句子的相似度
            similarity = self._cosine_similarity(embeddings[i-1], embeddings[i])

            # 相似度低于阈值，标记为边界
            if similarity < self.config.semantic_threshold:
                boundaries.append(i)

        # 根据边界创建chunks
        chunks = []
        for i in range(len(boundaries)):
            start_idx = boundaries[i]
            end_idx = boundaries[i + 1] if i + 1 < len(boundaries) else len(sentences)

            group_text = ''.join(sentences[start_idx:end_idx])

            if len(group_text) < self.config.min_chunk_size:
                continue

            # 计算偏移量
            start_offset = base_offset + original_text.find(sentences[start_idx])
            end_offset = start_offset + len(group_text)

            metadata = parent_metadata.copy() if parent_metadata else {}
            metadata['type'] = 'sentence_group'
            metadata['sentence_count'] = end_idx - start_idx

            chunks.append(DocumentChunk(
                text=group_text,
                level=ChunkLevel.SENTENCE,
                source_file=source_file,
                start_offset=start_offset,
                end_offset=end_offset,
                metadata=metadata
            ))

        return chunks

    def _combine_sentences(
        self,
        sentences: List[str],
        source_file: str,
        base_offset: int,
        parent_metadata: Optional[Dict[str, Any]] = None
    ) -> List[DocumentChunk]:
        """按固定大小组合句子"""
        chunks = []
        current_text = ""
        current_start = base_offset

        for sentence in sentences:
            if len(current_text) + len(sentence) > self.config.max_chunk_size:
                if current_text:
                    metadata = parent_metadata.copy() if parent_metadata else {}
                    metadata['type'] = 'sentence_group'
                    chunks.append(DocumentChunk(
                        text=current_text.strip(),
                        level=ChunkLevel.SENTENCE,
                        source_file=source_file,
                        start_offset=current_start,
                        end_offset=current_start + len(current_text),
                        metadata=metadata
                    ))
                current_text = sentence
                current_start = base_offset + sum(len(s) for s in sentences[:sentences.index(sentence)])
            else:
                current_text += sentence

        # 添加最后一块
        if current_text and len(current_text) >= self.config.min_chunk_size:
            metadata = parent_metadata.copy() if parent_metadata else {}
            metadata['type'] = 'sentence_group'
            chunks.append(DocumentChunk(
                text=current_text.strip(),
                level=ChunkLevel.SENTENCE,
                source_file=source_file,
                start_offset=current_start,
                end_offset=current_start + len(current_text),
                metadata=metadata
            ))

        return chunks

    async def _recursive_split(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """递归细分过大的块"""
        result = []

        for chunk in chunks:
            if len(chunk.text) <= self.config.max_chunk_size:
                result.append(chunk)
                continue

            # 根据当前层级决定下一级分割方式
            if chunk.level == ChunkLevel.SECTION:
                sub_chunks = await self._split_by_paragraphs(
                    chunk.text,
                    chunk.source_file,
                    chunk.metadata
                )
            elif chunk.level == ChunkLevel.PARAGRAPH:
                sub_chunks = await self._split_by_sentences(
                    chunk.text,
                    chunk.source_file,
                    chunk.start_offset,
                    chunk.metadata
                )
            else:
                # 句子级别，按固定大小分割
                sub_chunks = self._fixed_split(chunk)

            # 递归处理
            if self.config.enable_recursive:
                sub_chunks = await self._recursive_split(sub_chunks)

            result.extend(sub_chunks)

        return result

    def _fixed_split(self, chunk: DocumentChunk) -> List[DocumentChunk]:
        """固定大小分割（最后的备选方案）"""
        text = chunk.text
        chunks = []
        step = self.config.max_chunk_size - self.config.chunk_overlap

        for i in range(0, len(text), step):
            chunk_text = text[i:i + self.config.max_chunk_size]
            if len(chunk_text) >= self.config.min_chunk_size:
                chunks.append(DocumentChunk(
                    text=chunk_text,
                    level=chunk.level,
                    source_file=chunk.source_file,
                    start_offset=chunk.start_offset + i,
                    end_offset=chunk.start_offset + i + len(chunk_text),
                    metadata={**chunk.metadata, 'type': 'fixed_split'}
                ))

        return chunks

    def _merge_small_chunks(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """合并过小的块"""
        if not chunks:
            return chunks

        result = []
        current_chunk = chunks[0]

        for next_chunk in chunks[1:]:
            # 如果当前块太小，与下一块合并
            if len(current_chunk.text) < self.config.min_chunk_size:
                current_chunk = DocumentChunk(
                    text=current_chunk.text + '\n' + next_chunk.text,
                    level=current_chunk.level,
                    source_file=current_chunk.source_file,
                    start_offset=current_chunk.start_offset,
                    end_offset=next_chunk.end_offset,
                    metadata={**current_chunk.metadata, 'merged': True}
                )
            else:
                result.append(current_chunk)
                current_chunk = next_chunk

        # 添加最后一块
        if current_chunk:
            result.append(current_chunk)

        return result

    async def _generate_embeddings(self, chunks: List[DocumentChunk]) -> List[DocumentChunk]:
        """为所有块生成嵌入"""
        if not chunks:
            return chunks

        texts = [chunk.text for chunk in chunks]
        embeddings = await self.embedding_service.embed_texts_async(texts)

        for chunk, embedding in zip(chunks, embeddings):
            chunk.embedding = embedding

        return chunks

    @staticmethod
    def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
        """计算余弦相似度"""
        import numpy as np
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)

        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)

        if norm1 == 0 or norm2 == 0:
            return 0.0

        return float(dot_product / (norm1 * norm2))


# 便捷函数
def get_semantic_chunker(
    target_chunk_size: int = None,
    semantic_threshold: float = None,
    use_semantic_boundaries: bool = True
) -> SemanticChunker:
    """
    获取语义切分器实例

    Args:
        target_chunk_size: 目标分块大小
        semantic_threshold: 语义相似度阈值
        use_semantic_boundaries: 是否使用语义边界检测
    """
    config = ChunkerConfig(
        target_chunk_size=target_chunk_size or settings.RAG_CHUNK_SIZE,
        max_chunk_size=(target_chunk_size or settings.RAG_CHUNK_SIZE) * 2,
        min_chunk_size=(target_chunk_size or settings.RAG_CHUNK_SIZE) // 5,
        semantic_threshold=semantic_threshold or 0.5,
        use_semantic_boundaries=use_semantic_boundaries
    )
    return SemanticChunker(config)
