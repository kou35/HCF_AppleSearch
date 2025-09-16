#!/usr/bin/env python3
"""
环境配置设置脚本
帮助用户快速配置项目环境变量
"""

import os
import sys
from pathlib import Path

def setup_environment():
    """设置环境变量"""
    backend_dir = Path(__file__).parent
    env_file = backend_dir / ".env"
    env_example = backend_dir / ".env.example"
    
    print("=== 视频检索系统环境配置 ===")
    
    # 检查是否已有.env文件
    if env_file.exists():
        overwrite = input(f".env文件已存在，是否覆盖？(y/n): ").lower()
        if overwrite != 'y':
            print("配置取消")
            return
    
    # 从.env.example复制基础配置
    if env_example.exists():
        with open(env_example, 'r', encoding='utf-8') as f:
            env_content = f.read()
    else:
        print("未找到.env.example文件，将创建基础配置")
        env_content = """# 基础配置
ZILLIZ_ENDPOINT=https://in03-f41eca5743c7ba2.serverless.ali-cn-hangzhou.cloud.zilliz.com.cn
ZILLIZ_TOKEN=b216fb9d7748904d6d77de6d2a2edd372b4d48249d843314d27056168681e931ee5097c275f7d173cbf4022b8a1cea5508632531
ZILLIZ_COLLECTION_NAME=collection1
ZILLIZ_DIMENSION=1024
EMBEDDING_DEFAULT_SERVICE=bailian
LLM_DEFAULT_LLM_SERVICE=bailian
APP_CHUNK_INTERVAL_SECONDS=60
"""
    
    print("\n请输入以下配置信息（直接回车使用默认值）：")
    
    # 收集用户输入
    configs = {}
    
    # 阿里云百炼配置
    print("\n--- 阿里云百炼配置 ---")
    configs['EMBEDDING_BAILIAN_API_KEY'] = input("百炼 Embedding API Key: ").strip()
    configs['LLM_BAILIAN_LLM_API_KEY'] = input("百炼 LLM API Key (可与上面相同): ").strip()
    
    # B站配置
    print("\n--- B站配置 ---")
    configs['BILIBILI_SESSION_TOKEN'] = input("B站 SESSDATA Cookie (可选): ").strip()
    
    # 应用配置
    print("\n--- 应用配置 ---")
    debug = input("是否启用调试模式？(y/n): ").lower()
    configs['APP_DEBUG'] = 'true' if debug == 'y' else 'false'
    
    # 更新环境变量内容
    for key, value in configs.items():
        if value:  # 只更新非空值
            # 查找并替换现有配置
            import re
            pattern = f"^{key}=.*$"
            replacement = f"{key}={value}"
            if re.search(pattern, env_content, re.MULTILINE):
                env_content = re.sub(pattern, replacement, env_content, flags=re.MULTILINE)
            else:
                env_content += f"\n{replacement}"
    
    # 写入.env文件
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write(env_content)
    
    print(f"\n✅ 配置已保存到 {env_file}")
    
    # 验证配置
    print("\n--- 配置验证 ---")
    try:
        # 设置环境变量
        for line in env_content.split('\n'):
            if '=' in line and not line.startswith('#'):
                key, value = line.split('=', 1)
                os.environ[key.strip()] = value.strip()
        
        # 导入并验证配置
        sys.path.append(str(backend_dir))
        from src.core.config import get_settings
        
        settings = get_settings()
        validation_result = settings.validate_config()
        
        print("配置验证结果:")
        for key, status in validation_result.items():
            status_icon = "✅" if status else "❌"
            print(f"  {status_icon} {key}: {'有效' if status else '无效'}")
        
        if not validation_result.get('embedding'):
            print("\n⚠️  Embedding配置无效，系统将使用随机向量（仅用于测试）")
        
        if not validation_result.get('zilliz'):
            print("\n❌ Zilliz配置无效，请检查端点和令牌")
        
    except Exception as e:
        print(f"❌ 配置验证失败: {e}")
    
    print(f"\n🚀 环境配置完成！")
    print(f"   配置文件: {env_file}")
    print(f"   可以运行测试: python test_vectorizer.py")

if __name__ == "__main__":
    setup_environment()
