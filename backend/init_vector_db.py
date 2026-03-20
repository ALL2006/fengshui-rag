"""
初始化向量数据库脚本
"""
import os
import sys
import asyncio
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# 添加项目路径到sys.path
project_root = Path(__file__).parent
sys.path.append(str(project_root))

from app.services.document_processor import DocumentProcessor
from app.services.embedding import EmbeddingService
from app.services.vector_store import VectorStore

async def init_vector_db():
    """初始化向量数据库"""
    print("开始初始化向量数据库...")

    # 获取配置
    knowledge_base_path = os.getenv("KNOWLEDGE_BASE_PATH")
    vector_db_path = os.getenv("VECTOR_DB_PATH")
    embedding_model_path = os.getenv("EMBEDDING_MODEL_PATH")

    print(f"知识库路径: {knowledge_base_path}")
    print(f"向量数据库路径: {vector_db_path}")
    print(f"模型路径: {embedding_model_path}")

    # 初始化服务
    print("\n1. 初始化嵌入服务...")
    embedding_service = EmbeddingService()
    embedding_service.load_model()

    print("\n2. 初始化文档处理器...")
    doc_processor = DocumentProcessor()

    print("\n3. 初始化向量存储服务...")
    vector_store = VectorStore()
    await vector_store.initialize()

    # 处理知识库
    print("\n4. 处理知识库文档...")
    if not os.path.exists(knowledge_base_path):
        print(f"错误：知识库路径不存在 {knowledge_base_path}")
        return False

    # 获取所有docx文件
    docx_files = []
    for root, dirs, files in os.walk(knowledge_base_path):
        for file in files:
            if file.endswith('.docx'):
                docx_files.append(os.path.join(root, file))

    if not docx_files:
        print("错误：未找到任何.docx文件")
        return False

    print(f"找到 {len(docx_files)} 个文档文件")

    # 处理并添加到向量数据库
    total_chunks = 0
    all_chunks = []
    doc_counter = 0

    for i, doc_path in enumerate(docx_files, 1):
        print(f"\n处理文档 {i}/{len(docx_files)}: {os.path.basename(doc_path)}")

        # 处理文档
        result = await doc_processor.process_document(doc_path)
        chunks = result['chunks']
        print(f"  - 分割成 {len(chunks)} 个文本块")

        # 重新生成唯一的chunk_index
        for j, chunk in enumerate(chunks):
            chunk['chunk_index'] = doc_counter + j

        all_chunks.extend(chunks)
        total_chunks += len(chunks)
        doc_counter += len(chunks)

    # 添加到向量数据库
    print(f"\n5. 添加到向量数据库...")
    if all_chunks:
        await vector_store.add_documents(all_chunks)

    print(f"\n6. 向量化完成！")
    print(f"   - 处理文档数: {len(docx_files)}")
    print(f"   - 总文本块数: {total_chunks}")
    print(f"   - 向量数据库已保存到: {vector_db_path}")

    # 获取统计信息
    stats = await vector_store.get_stats()
    print(f"\n数据库统计:")
    print(f"   - 文档数量: {stats['document_count']}")
    print(f"   - 文本块数量: {stats['chunk_count']}")
    print(f"   - 最后更新: {stats['last_updated']}")

    return True

if __name__ == "__main__":
    success = asyncio.run(init_vector_db())
    if success:
        print("\n✅ 向量数据库初始化成功！")
    else:
        print("\n❌ 向量数据库初始化失败！")
        sys.exit(1)