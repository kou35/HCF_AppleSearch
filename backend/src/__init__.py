# Video Retrieval Backend Package
"""
视频检索系统后端包

主要模块：
- pipeline: 视频处理流水线
- storage: 数据存储管理
- core: 核心配置和工具
- api: API接口
- retrieval: 检索功能
"""

__version__ = "1.0.0"
__author__ = "Your Name"

# 导出主要类和函数
from .pipeline.vectorizer import VideoVectorizer
from .pipeline.bilibiliInfoExtractor import BilibiliInfoExtractor
from .core.config import get_settings

__all__ = [
    "VideoVectorizer",
    "BilibiliInfoExtractor", 
    "get_settings"
]
