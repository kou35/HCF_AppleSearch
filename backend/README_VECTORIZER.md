# 视频向量化模块使用指南

本模块实现了视频内容的向量化处理和存储，支持Zilliz Cloud作为向量数据库。

## 🚀 快速开始

### 1. 环境配置

运行配置脚本：
```bash
python setup_env.py
```

或手动创建 `.env` 文件：
```bash
cp .env.example .env
# 编辑 .env 文件，填入你的API密钥
```

### 2. 必要的环境变量

```bash
# Zilliz Cloud配置
ZILLIZ_ENDPOINT=https://in03-f41eca5743c7ba2.serverless.ali-cn-hangzhou.cloud.zilliz.com.cn
ZILLIZ_TOKEN=your_zilliz_token
ZILLIZ_COLLECTION_NAME=collection1
ZILLIZ_DIMENSION=1024

# 阿里云百炼配置
EMBEDDING_BAILIAN_API_KEY=your_bailian_api_key
EMBEDDING_BAILIAN_MODEL=text-embedding-v4

# B站配置（可选）
BILIBILI_SESSION_TOKEN=your_sessdata_cookie
```

### 3. 运行测试

```bash
# 完整测试（处理视频+搜索）
python test_vectorizer.py --mode full

# 仅测试搜索功能
python test_vectorizer.py --mode search
```

## 📊 数据库字段结构

Zilliz Cloud集合包含以下字段：

| 字段名 | 类型 | 说明 |
|--------|------|------|
| `primary_key` | INT64 (PK) | 主键，唯一标识 |
| `vector` | FLOAT_VECTOR (1024) | 文本向量 |
| `video_id` | INT64 | 视频ID |
| `start_time_seconds` | INT64 | 开始时间（秒） |
| `end_time_seconds` | INT64 | 结束时间（秒） |
| `content_text` | VARCHAR (8000) | 文本内容 |

## 🔧 主要功能

### 1. 视频处理

```python
from backend.src.pipeline.vectorizer import VideoVectorizer

vectorizer = VideoVectorizer()
vectorizer.process_video_url("https://www.bilibili.com/video/BV1234567890/")
```

### 2. 内容搜索

```python
results = vectorizer.search_similar_content("如何选择显卡", top_k=5)
for result in results:
    print(f"相关度: {result['relevance_score']:.3f}")
    print(f"内容: {result['content_snippet']}")
```

### 3. 批量处理

```python
video_urls = [
    "https://www.bilibili.com/video/BV1234567890/",
    "https://www.bilibili.com/video/BV0987654321/",
]

for url in video_urls:
    try:
        vectorizer.process_video_url(url)
        print(f"✅ 处理完成: {url}")
    except Exception as e:
        print(f"❌ 处理失败: {url}, 错误: {e}")
```

## 🔄 处理流程

1. **视频信息提取**: 使用`BilibiliInfoExtractor`获取视频字幕
2. **文本分块**: 按时间间隔（默认60秒）分割字幕
3. **向量化**: 使用阿里云百炼将文本转换为1024维向量
4. **数据存储**: 通过HTTP API存储到Zilliz Cloud
5. **相似性搜索**: 支持语义搜索和结果排序

## ⚙️ 配置说明

### Embedding服务配置

支持以下embedding服务：
- **阿里云百炼** (推荐): `text-embedding-v4` 模型
- **OpenAI**: `text-embedding-ada-002` 模型

### 分块策略

- 默认按60秒间隔分块
- 可通过 `APP_CHUNK_INTERVAL_SECONDS` 环境变量调整
- 支持自定义分块逻辑

### 向量维度

- 默认1024维（阿里云百炼v4模型）
- 需与Zilliz Cloud集合配置一致

## 🐛 故障排除

### 常见问题

1. **连接失败**
   ```
   检查ZILLIZ_ENDPOINT和ZILLIZ_TOKEN是否正确
   ```

2. **向量维度不匹配**
   ```
   确保ZILLIZ_DIMENSION与embedding模型维度一致
   ```

3. **B站字幕获取失败**
   ```
   检查BILIBILI_SESSION_TOKEN是否有效
   部分视频可能没有字幕或需要登录
   ```

### 调试模式

设置环境变量启用详细日志：
```bash
export APP_DEBUG=true
export APP_LOG_LEVEL=DEBUG
```

## 📝 API响应格式

搜索结果格式：
```json
{
  "relevance_score": 0.95,
  "video_id": 12345,
  "start_time_seconds": 125,
  "end_time_seconds": 185,
  "content_snippet": "对于入门级玩家，我更推荐考虑4060..."
}
```

## 🔗 相关文件

- `vectorizer.py`: 主要处理逻辑
- `config.py`: 配置管理
- `bilibili_downloader.py`: B站数据提取
- `test_vectorizer.py`: 测试脚本
- `setup_env.py`: 环境配置脚本

## 📈 性能优化

1. **批量处理**: 支持批量插入，默认100条/批次
2. **异步处理**: 可扩展为异步处理多个视频
3. **缓存机制**: 避免重复处理相同视频
4. **错误重试**: 自动重试失败的请求

## 🚧 未来改进

- [ ] 支持更多视频平台（YouTube等）
- [ ] 实现增量更新机制
- [ ] 添加视频内容去重
- [ ] 支持多语言字幕
- [ ] 优化搜索算法
