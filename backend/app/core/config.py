"""
应用配置管理
"""
from typing import List, Optional
import ast
import secrets

from pydantic_settings import BaseSettings
from pydantic import field_validator


class Settings(BaseSettings):
    """应用配置"""

    # ==================== 应用基础配置 ====================
    APP_NAME: str = "Feng Shui AI RAG System"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000

    # ==================== DeepSeek API 配置 ====================
    DEEPSEEK_API_KEY: str
    DEEPSEEK_API_BASE: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"
    DEEPSEEK_TIMEOUT: int = 60  # 秒

    # ==================== 智谱 AI Embedding 配置 ====================
    ZHIPU_API_KEY: str = ""  # 智谱 AI API Key
    ZHIPU_EMBEDDING_MODEL: str = "embedding-3"  # embedding-3 或 embedding-2

    # ==================== 项目路径配置 ====================
    KNOWLEDGE_BASE_PATH: str
    VECTOR_DB_PATH: str
    UPLOAD_DIR: str
    LOG_DIR: str = "logs"

    # ==================== JWT 认证配置 ====================
    JWT_SECRET_KEY: str = secrets.token_urlsafe(32)  # 默认生成随机密钥
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 小时
    JWT_REFRESH_TOKEN_EXPIRE_DAYS: int = 7  # 7 天

    # ==================== Redis 配置 ====================
    REDIS_ENABLED: bool = True
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: Optional[str] = None
    REDIS_CACHE_TTL: int = 3600  # 1 小时

    # ==================== 文件上传配置 ====================
    MAX_UPLOAD_SIZE_MB: int = 10
    ALLOWED_EXTENSIONS: List[str] = [".docx", ".pdf", ".txt", ".md"]

    # ==================== Rate Limiting 配置 ====================
    RATE_LIMIT_ENABLED: bool = True
    RATE_LIMIT_PER_MINUTE: int = 30  # 每个 IP 每分钟请求数

    # ==================== CORS 配置 ====================
    CORS_ORIGINS: List[str] = ["http://localhost:3000"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: List[str] = ["*"]
    CORS_ALLOW_HEADERS: List[str] = ["*"]

    # ==================== RAG 配置 ====================
    RAG_TOP_K: int = 5  # 检索返回的文档数量
    RAG_SIMILARITY_THRESHOLD: float = 0.5  # 相似度阈值
    RAG_CHUNK_SIZE: int = 500  # 文档分块大小
    RAG_CHUNK_OVERLAP: int = 50  # 分块重叠大小

    # ==================== 混合检索配置 ====================
    HYBRID_VECTOR_WEIGHT: float = 0.6  # 向量检索权重
    HYBRID_BM25_WEIGHT: float = 0.4    # BM25检索权重
    RRF_K: int = 60  # RRF融合常数

    # ==================== 查询改写配置 ====================
    QUERY_REWRITE_ENABLED: bool = True  # 是否启用查询改写
    QUERY_REWRITE_STRATEGY: str = "expand"  # 改写策略: expand/decompose/clarify/multi_query

    # ==================== HyDE 配置 ====================
    HYDE_ENABLED: bool = False  # 是否启用HyDE
    HYDE_ALPHA: float = 0.5  # HyDE嵌入权重
    HYDE_STYLE: str = "detailed"  # HyDE文档风格: detailed/concise/academic

    # ==================== RAGAS 评估配置 ====================
    RAGAS_ENABLED: bool = False  # 是否启用RAGAS评估
    RAGAS_SAMPLE_RATE: float = 0.1  # 评估采样率

    # ==================== 语义切分配置 ====================
    SEMANTIC_CHUNKING_ENABLED: bool = True  # 是否启用语义切分
    SEMANTIC_CHUNK_SIZE: int = 512  # 语义切分目标大小
    SEMANTIC_THRESHOLD: float = 0.5  # 语义相似度阈值
    SEMANTIC_MIN_CHUNK_SIZE: int = 100  # 最小分块大小

    # ==================== Rerank 配置 ====================
    RERANK_ENABLED: bool = False  # 是否启用Rerank
    RERANK_PROVIDER: str = "bge"  # rerank提供者: bge / cohere
    RERANK_TOP_N: int = 5  # rerank后返回的文档数
    COHERE_API_KEY: str = ""  # Cohere API密钥

    # ==================== 数据库配置 ====================
    DATABASE_URL: Optional[str] = None  # None 表示使用默认 SQLite
    DATABASE_ECHO: bool = False  # 是否打印 SQL 语句

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True

    @field_validator("CORS_ORIGINS", "ALLOWED_EXTENSIONS", "CORS_ALLOW_METHODS", "CORS_ALLOW_HEADERS", mode="before")
    @classmethod
    def parse_list_from_string(cls, v):
        """解析字符串形式的列表"""
        if isinstance(v, str):
            try:
                return ast.literal_eval(v)
            except Exception:
                return [v]
        return v

    @property
    def redis_url(self) -> str:
        """获取 Redis 连接 URL"""
        if self.REDIS_PASSWORD:
            return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
        return f"redis://{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def max_upload_size_bytes(self) -> int:
        """获取最大上传文件大小（字节）"""
        return self.MAX_UPLOAD_SIZE_MB * 1024 * 1024


# 全局配置实例
settings = Settings()
