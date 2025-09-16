#!/usr/bin/env python3
"""
Milvus连接测试脚本

测试服务器是否能够连接到在线Milvus服务
"""

import os
import sys
import logging
from typing import Dict, Any

# 添加项目路径到sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from pymilvus import connections, utility, Collection, CollectionSchema, DataType, FieldSchema
from src.core.config import get_settings

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_milvus_connection():
    """测试Milvus连接"""
    try:
        # 获取配置
        settings = get_settings()
        connection_params = settings.get_milvus_connection_params()
        
        logger.info("开始测试Milvus连接...")
        logger.info(f"连接参数: {connection_params}")
        
        # 1. 测试连接
        logger.info("正在连接到Milvus...")
        connections.connect("test", **connection_params)
        logger.info("✅ 成功连接到Milvus服务器")
        
        # 2. 测试服务器信息
        logger.info("获取服务器信息...")
        try:
            # 尝试获取版本信息（这个操作需要连接成功）
            logger.info("检查服务器状态...")
            # 列出所有集合来验证连接
            collections = utility.list_collections()
            logger.info(f"✅ 服务器响应正常，当前集合数量: {len(collections)}")
            if collections:
                logger.info(f"现有集合: {collections}")
            else:
                logger.info("暂无集合")
                
        except Exception as e:
            logger.warning(f"获取服务器详细信息失败: {e}")
            logger.info("但基本连接是成功的")
        
        # 3. 测试集合操作权限
        test_collection_name = "test_connection_temp"
        logger.info(f"测试集合操作权限（创建临时集合: {test_collection_name}）...")
        
        try:
            # 检查测试集合是否已存在
            if utility.has_collection(test_collection_name):
                logger.info("删除已存在的测试集合...")
                utility.drop_collection(test_collection_name)
            
            # 创建测试集合
            fields = [
                FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
                FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=100),
                FieldSchema(name="vector", dtype=DataType.FLOAT_VECTOR, dim=128)
            ]
            schema = CollectionSchema(fields, "测试连接用的临时集合")
            collection = Collection(test_collection_name, schema)
            logger.info("✅ 成功创建测试集合")
            
            # 删除测试集合
            utility.drop_collection(test_collection_name)
            logger.info("✅ 成功删除测试集合")
            logger.info("✅ 集合操作权限正常")
            
        except Exception as e:
            logger.error(f"❌ 集合操作失败: {e}")
            logger.info("可能是权限问题或服务器配置问题")
        
        # 4. 测试目标集合
        target_collection_name = settings.milvus.collection_name
        logger.info(f"检查目标集合: {target_collection_name}")
        
        if utility.has_collection(target_collection_name):
            collection = Collection(target_collection_name)
            collection.load()
            num_entities = collection.num_entities
            logger.info(f"✅ 目标集合存在，包含 {num_entities} 条记录")
        else:
            logger.info(f"目标集合 '{target_collection_name}' 不存在，将在首次使用时自动创建")
        
        # 5. 断开连接
        connections.disconnect("test")
        logger.info("✅ 连接测试完成，已断开连接")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ Milvus连接测试失败: {e}")
        logger.error("请检查以下配置项:")
        logger.error("1. MILVUS_HOST - Milvus服务器地址")
        logger.error("2. MILVUS_PORT - Milvus服务器端口")
        logger.error("3. MILVUS_USER - 用户名（如果需要）")
        logger.error("4. MILVUS_PASSWORD - 密码（如果需要）")
        logger.error("5. 网络连接是否正常")
        logger.error("6. 防火墙设置")
        return False


def test_network_connectivity():
    """测试网络连通性"""
    import socket
    
    settings = get_settings()
    host = settings.milvus.host
    port = settings.milvus.port
    
    logger.info(f"测试网络连通性: {host}:{port}")
    
    try:
        # 创建socket连接测试
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)  # 10秒超时
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            logger.info("✅ 网络连通性正常")
            return True
        else:
            logger.error(f"❌ 无法连接到 {host}:{port}")
            return False
            
    except Exception as e:
        logger.error(f"❌ 网络连通性测试失败: {e}")
        return False


def show_config_info():
    """显示当前配置信息"""
    try:
        settings = get_settings()
        
        logger.info("=== 当前Milvus配置 ===")
        logger.info(f"Host: {settings.milvus.host}")
        logger.info(f"Port: {settings.milvus.port}")
        logger.info(f"User: {settings.milvus.user or '未设置'}")
        logger.info(f"Password: {'已设置' if settings.milvus.password else '未设置'}")
        logger.info(f"Collection: {settings.milvus.collection_name}")
        logger.info(f"Dimension: {settings.milvus.dimension}")
        logger.info("=====================")
        
    except Exception as e:
        logger.error(f"获取配置信息失败: {e}")


def main():
    """主函数"""
    print("🔍 Milvus连接测试工具")
    print("=" * 50)
    
    # 1. 显示配置信息
    show_config_info()
    
    # 2. 测试网络连通性
    print("\n📡 测试网络连通性...")
    network_ok = test_network_connectivity()
    
    if not network_ok:
        print("\n❌ 网络连通性测试失败，请检查:")
        print("1. Milvus服务器是否运行")
        print("2. 服务器地址和端口是否正确")
        print("3. 防火墙设置")
        print("4. 网络连接")
        return
    
    # 3. 测试Milvus连接
    print("\n🔌 测试Milvus服务连接...")
    connection_ok = test_milvus_connection()
    
    # 4. 总结
    print("\n" + "=" * 50)
    if connection_ok:
        print("🎉 所有测试通过！Milvus服务连接正常")
        print("您可以开始使用VideoVectorizer进行视频处理了")
    else:
        print("❌ 连接测试失败，请根据上述提示检查配置")
    print("=" * 50)


if __name__ == "__main__":
    main()
