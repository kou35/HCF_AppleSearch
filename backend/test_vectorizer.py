#!/usr/bin/env python3
"""
向量化模块测试脚本
测试视频处理和向量存储的完整流程
"""

import logging
import os
import sys

# 添加项目根目录到Python路径
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backend.src.pipeline.vectorizer import VideoVectorizer
from backend.src.core.config import get_settings

def test_video_processing():
    """测试视频处理流程"""
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    logger = logging.getLogger(__name__)
    
    # 测试视频URL（请替换为实际的B站视频URL）
    test_url = "https://www.bilibili.com/video/BV1VYvKzmERx/"
    
    try:
        logger.info("=== 开始测试视频向量化流程 ===")
        
        # 1. 验证配置
        settings = get_settings()
        validation_result = settings.validate_config()
        logger.info(f"配置验证结果: {validation_result}")
        
        if not validation_result.get('zilliz'):
            logger.warning("Zilliz配置验证失败，但将继续测试")
        
        if not validation_result.get('embedding'):
            logger.warning("Embedding配置验证失败，将使用虚拟向量")
        
        # 2. 初始化向量化器
        logger.info("初始化向量化器...")
        vectorizer = VideoVectorizer()
        
        # 3. 处理视频
        logger.info(f"开始处理视频: {test_url}")
        vectorizer.process_video_url(test_url)
        
        # 4. 测试搜索功能
        logger.info("测试搜索功能...")
        search_results = vectorizer.search_similar_content("如何选择显卡", top_k=3)
        
        if search_results:
            logger.info("搜索结果:")
            for i, result in enumerate(search_results, 1):
                logger.info(f"  {i}. 相关度: {result['relevance_score']:.3f}")
                logger.info(f"     视频ID: {result['video_id']}")
                logger.info(f"     时间: {result['start_time_seconds']}s - {result['end_time_seconds']}s")
                logger.info(f"     内容: {result['content_snippet'][:100]}...")
        else:
            logger.warning("未找到搜索结果")
        
        logger.info("=== 测试完成 ===")
        
    except Exception as e:
        logger.error(f"测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

def test_search_only():
    """仅测试搜索功能（假设已有数据）"""
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    try:
        logger.info("=== 测试搜索功能 ===")
        
        vectorizer = VideoVectorizer()
        
        # 测试多个查询
        test_queries = [
            "显卡性能对比",
            "装机教程",
            "CPU选择建议",
            "内存配置"
        ]
        
        for query in test_queries:
            logger.info(f"\n搜索查询: '{query}'")
            results = vectorizer.search_similar_content(query, top_k=2)
            
            if results:
                for i, result in enumerate(results, 1):
                    logger.info(f"  结果{i}: 相关度={result['relevance_score']:.3f}, "
                              f"时间={result['start_time_seconds']}s, "
                              f"内容={result['content_snippet'][:50]}...")
            else:
                logger.info("  无搜索结果")
        
    except Exception as e:
        logger.error(f"搜索测试失败: {e}")

if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='向量化模块测试')
    parser.add_argument('--mode', choices=['full', 'search'], default='full',
                       help='测试模式: full=完整流程, search=仅搜索')
    
    args = parser.parse_args()
    
    if args.mode == 'full':
        test_video_processing()
    else:
        test_search_only()
