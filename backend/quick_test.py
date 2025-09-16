#!/usr/bin/env python3
"""
快速Milvus连接测试

使用方法:
1. 配置好 .env 文件
2. 运行: python quick_test.py
"""

import os
import sys

# 添加项目路径
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_milvus_quick():
    """快速测试Milvus连接"""
    try:
        from pymilvus import connections, utility
        from src.core.config import get_settings
        
        print("🔍 快速测试Milvus连接...")
        
        # 获取配置
        settings = get_settings()
        params = settings.get_milvus_connection_params()
        
        print(f"连接到: {params['host']}:{params['port']}")
        
        # 连接
        connections.connect("quick_test", **params)
        
        # 测试基本操作
        collections = utility.list_collections()
        
        print(f"✅ 连接成功！")
        print(f"服务器上有 {len(collections)} 个集合")
        
        # 断开连接
        connections.disconnect("quick_test")
        
        return True
        
    except ImportError as e:
        print(f"❌ 导入错误: {e}")
        print("请确保已安装依赖: pip install -r requirements.txt")
        return False
        
    except Exception as e:
        print(f"❌ 连接失败: {e}")
        print("\n请检查:")
        print("1. .env 文件是否配置正确")
        print("2. Milvus服务是否运行")
        print("3. 网络连接是否正常")
        return False

if __name__ == "__main__":
    success = test_milvus_quick()
    exit(0 if success else 1)
