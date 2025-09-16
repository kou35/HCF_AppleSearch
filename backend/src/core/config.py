"""
项目统一配置管理模块

通过环境变量进行配置管理
包括：embedding模型、Milvus连接、大模型服务等配置
"""

import logging
from typing import Optional, Dict, Any
from pydantic import Field, validator
from pydantic_settings import BaseSettings

logger = logging.getLogger(__name__)


class MilvusConfig(BaseSettings):
    """Milvus Lite 数据库配置"""
    collection_name: str = Field(default="video_segments", description="集合名称")
    dimension: int = Field(default=1536, description="向量维度")
    db_file: str = Field(default="./milvus_lite.db", description="本地数据库文件路径")
    
    model_config = {
        "env_prefix": "MILVUS_",
        "env_file": "/root/project/video-retrieval/backend/.env",
        "extra": "ignore"
    }


class EmbeddingConfig(BaseSettings):
    """Embedding 模型配置"""
    # 阿里云百炼配置
    bailian_api_key: Optional[str] = Field(default=None, description="阿里云百炼API密钥")
    bailian_model: str = Field(default="text-embedding-v4", description="百炼Embedding模型")
    
    # 其他可选的embedding服务
    openai_api_key: Optional[str] = Field(default=None, description="OpenAI API密钥")
    openai_model: str = Field(default="text-embedding-ada-002", description="OpenAI Embedding模型")
    
    # 默认使用的embedding服务
    default_service: str = Field(default="bailian", description="默认embedding服务")
    
    model_config = {
        "env_prefix": "EMBEDDING_",
        "env_file": "/root/project/video-retrieval/backend/.env",
        "extra": "ignore"
    }
    
    @validator('default_service')
    def validate_default_service(cls, v):
        allowed_services = ['bailian', 'openai']
        if v not in allowed_services:
            raise ValueError(f"default_service must be one of {allowed_services}")
        return v


class LLMConfig(BaseSettings):
    """大语言模型配置"""
    # 阿里云百炼LLM配置
    bailian_llm_api_key: Optional[str] = Field(default=None, description="阿里云百炼LLM API密钥")
    bailian_llm_endpoint: str = Field(
        default="https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
        description="百炼LLM服务端点"
    )
    bailian_llm_model: str = Field(default="qwen-max", description="百炼LLM模型")
    
    # OpenAI配置
    openai_llm_api_key: Optional[str] = Field(default=None, description="OpenAI LLM API密钥")
    openai_llm_model: str = Field(default="gpt-3.5-turbo", description="OpenAI LLM模型")
    
    # 默认使用的LLM服务
    default_llm_service: str = Field(default="bailian", description="默认LLM服务")
    
    # LLM参数配置
    max_tokens: int = Field(default=2000, description="最大生成token数")
    temperature: float = Field(default=0.7, description="生成温度")
    top_p: float = Field(default=0.9, description="Top-p采样参数")
    
    model_config = {
        "env_prefix": "LLM_",
        "env_file": "/root/project/video-retrieval/backend/.env",
        "extra": "ignore"
    }
    
    @validator('default_llm_service')
    def validate_default_llm_service(cls, v):
        allowed_services = ['bailian', 'openai']
        if v not in allowed_services:
            raise ValueError(f"default_llm_service must be one of {allowed_services}")
        return v


class BilibiliConfig(BaseSettings):
    """B站相关配置"""
    session_token: Optional[str] = Field(default=None, description="B站SESSDATA cookie")
    
    model_config = {
        "env_prefix": "BILIBILI_",
        "env_file": "/root/project/video-retrieval/backend/.env",
        "extra": "ignore"
    }


class AppConfig(BaseSettings):
    """应用主配置"""
    # 基本配置
    app_name: str = Field(default="Video Retrieval System", description="应用名称")
    debug: bool = Field(default=False, description="调试模式")
    log_level: str = Field(default="INFO", description="日志级别")
    
    # 服务配置
    host: str = Field(default="0.0.0.0", description="服务监听地址")
    port: int = Field(default=8000, description="服务端口")
    
    # RAG配置
    default_top_k: int = Field(default=5, description="默认检索结果数量")
    chunk_interval_seconds: int = Field(default=60, description="字幕分块时间间隔(秒)")
    
    model_config = {
        "env_prefix": "APP_",
        "env_file": "/root/project/video-retrieval/backend/.env",
        "extra": "ignore"
    }


class Settings:
    """统一配置管理器"""
    
    def __init__(self):
        """
        初始化配置管理器
        从环境变量加载所有配置
        """
        self._load_config()
    
    def _load_config(self):
        """从环境变量加载配置"""
        self.app = AppConfig()
        self.milvus = MilvusConfig()
        self.embedding = EmbeddingConfig()
        self.llm = LLMConfig()
        self.bilibili = BilibiliConfig()
        
        logger.info("配置加载完成")
    
    def get_milvus_config(self) -> Dict[str, Any]:
        """获取Milvus配置"""
        return {
            "collection_name": self.milvus.collection_name,
            "db_file": self.milvus.db_file
        }
    
    def get_embedding_config(self) -> Dict[str, Any]:
        """获取当前embedding服务配置"""
        if self.embedding.default_service == "bailian":
            return {
                "service": "bailian",
                "api_key": self.embedding.bailian_api_key,
                "model": self.embedding.bailian_model
            }
        elif self.embedding.default_service == "openai":
            return {
                "service": "openai",
                "api_key": self.embedding.openai_api_key,
                "model": self.embedding.openai_model
            }
    
    def get_llm_config(self) -> Dict[str, Any]:
        """获取当前LLM服务配置"""
        if self.llm.default_llm_service == "bailian":
            return {
                "service": "bailian",
                "api_key": self.llm.bailian_llm_api_key,
                "endpoint": self.llm.bailian_llm_endpoint,
                "model": self.llm.bailian_llm_model,
                "max_tokens": self.llm.max_tokens,
                "temperature": self.llm.temperature,
                "top_p": self.llm.top_p
            }
        elif self.llm.default_llm_service == "openai":
            return {
                "service": "openai",
                "api_key": self.llm.openai_llm_api_key,
                "model": self.llm.openai_llm_model,
                "max_tokens": self.llm.max_tokens,
                "temperature": self.llm.temperature,
                "top_p": self.llm.top_p
            }
    
    def validate_config(self) -> Dict[str, bool]:
        """验证配置完整性"""
        validation_result = {}
        
        # 验证Milvus配置
        validation_result["milvus_basic"] = bool(self.milvus.collection_name)
        
        # 验证Embedding配置
        embedding_config = self.get_embedding_config()
        validation_result["embedding"] = bool(embedding_config and embedding_config.get("api_key"))
        
        # 验证LLM配置
        llm_config = self.get_llm_config()
        validation_result["llm"] = bool(llm_config and llm_config.get("api_key"))
        
        return validation_result


# 全局配置实例
settings: Optional[Settings] = None


def get_settings() -> Settings:
    """获取全局配置实例"""
    global settings
    if settings is None:
        settings = Settings()
    
    return settings


def reload_settings():
    """重新加载配置"""
    global settings
    settings = None
    return get_settings()


# 便捷函数
def get_milvus_config() -> MilvusConfig:
    """获取Milvus配置"""
    return get_settings().milvus


def get_embedding_config() -> Dict[str, Any]:
    """获取embedding配置"""
    return get_settings().get_embedding_config()


def get_llm_config() -> Dict[str, Any]:
    """获取LLM配置"""
    return get_settings().get_llm_config()


def get_bilibili_config() -> BilibiliConfig:
    """获取B站配置"""
    return get_settings().bilibili