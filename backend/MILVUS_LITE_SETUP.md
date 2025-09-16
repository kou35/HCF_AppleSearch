# Milvus Lite 设置指南

## 概述

项目已成功从 Zilliz Cloud 切换到 Milvus Lite。Milvus Lite 是一个轻量级的向量数据库，可以直接在 Python 代码中使用，无需启动任何服务。

## 安装 Milvus Lite

根据 [Milvus 官方文档](https://milvus.io/docs/zh/quickstart.md)，只需要安装 `pymilvus` 包：

```bash
pip install -U pymilvus
```

## 配置

1. 复制环境变量模板：
```bash
cp env.example .env
```

2. 编辑 `.env` 文件，Milvus Lite 配置如下：
```env
# Milvus Lite配置
MILVUS_COLLECTION_NAME=video_segments
MILVUS_DIMENSION=1536
MILVUS_DB_FILE=./milvus_lite.db
```

## 使用 Milvus Lite

### 创建客户端

```python
from pymilvus import MilvusClient

# 创建 Milvus Lite 客户端，数据存储在本地文件
client = MilvusClient("./milvus_lite.db")
```

### 创建集合

```python
# 创建集合
client.create_collection(
    collection_name="video_segments",
    dimension=1536  # 向量维度
)
```

### 插入数据

```python
# 插入数据
data = [
    {"id": 1, "vector": [0.1, 0.2, ...], "text": "视频内容", "video_id": "BV123"}
]
client.insert(collection_name="video_segments", data=data)
```

### 搜索数据

```python
# 搜索相似向量
results = client.search(
    collection_name="video_segments",
    data=[[0.1, 0.2, ...]],  # 查询向量
    limit=5,
    output_fields=["text", "video_id"]
)
```

## 测试连接

运行以下命令测试 Milvus Lite 连接：

```bash
cd /root/project/video-retrieval/backend
python -c "
from pymilvus import MilvusClient
from src.core.config import get_settings

settings = get_settings()
milvus_config = settings.get_milvus_config()

print('=== Milvus Lite 连接测试 ===')
try:
    client = MilvusClient(milvus_config['db_file'])
    print('✅ Milvus Lite 客户端创建成功!')
    collections = client.list_collections()
    print(f'现有集合: {collections}')
except Exception as e:
    print(f'❌ Milvus Lite 连接失败: {e}')
"
```

## 主要变更

1. **配置文件** (`src/core/config.py`)：
   - `ZillizConfig` → `MilvusConfig`
   - 移除了 `endpoint` 和 `token` 字段
   - 移除了 `host` 和 `port` 字段（不需要服务）
   - 添加了 `db_file` 字段指定本地数据库文件

2. **向量化器** (`src/pipeline/vectorizer.py`)：
   - `_init_zilliz_connection()` → `_init_milvus_connection()`
   - `_upsert_to_zilliz()` → `_upsert_to_milvus()`
   - 使用 `MilvusClient` 替代 `connections.connect()`
   - 简化了集合创建和数据操作

3. **环境变量** (`env.example`)：
   - `ZILLIZ_*` → `MILVUS_*`
   - 移除了云端相关配置
   - 添加了 `MILVUS_DB_FILE` 配置

## 优势

- **无需服务**：直接在 Python 代码中使用，无需启动任何服务
- **简单部署**：只需安装一个 Python 包
- **数据安全**：数据完全存储在本地文件
- **开发友好**：适合开发和测试环境
- **零配置**：无需配置网络、端口等

## 注意事项

1. Milvus Lite 适合开发和测试环境，生产环境建议使用 Milvus 集群
2. 数据存储在本地文件中，请定期备份
3. 确保有足够的磁盘空间存储向量数据
4. 数据库文件会在首次使用时自动创建

## 故障排除

如果遇到问题：

1. 确保已正确安装 `pymilvus` 包
2. 检查数据库文件路径是否有写入权限
3. 验证配置文件中的集合名称和维度设置
4. 查看 Python 错误日志获取详细错误信息
