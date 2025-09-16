# Video Retrieval Backend

视频检索系统后端包，提供视频处理、向量化和检索功能。

## 功能特性

- 🎥 B站视频下载和字幕提取
- 🔄 视频内容分块和向量化
- 🔍 基于向量相似度的内容检索
- ☁️ 支持Zilliz Cloud向量数据库
- 🤖 支持多种Embedding服务（阿里云百炼、OpenAI等）

## 安装

### 方式1：从源码安装

```bash
# 克隆项目
git clone <your-repo-url>
cd video-retrieval/backend

# 安装依赖
pip install -r requirements.txt

# 安装包
pip install -e .
```

### 方式2：作为依赖安装

```bash
pip install git+https://github.com/yourusername/video-retrieval.git#subdirectory=backend
```

## 快速开始

### 1. 配置环境变量

创建 `.env` 文件：

```bash
# Zilliz Cloud配置
ZILLIZ_ENDPOINT=https://your-endpoint.zilliz.com
ZILLIZ_API_KEY=your_api_key
ZILLIZ_COLLECTION_NAME=your_collection
ZILLIZ_DIMENSION=1024

# Embedding服务配置
EMBEDDING_SERVICE=bailian  # 或 openai
EMBEDDING_API_KEY=your_embedding_api_key
EMBEDDING_MODEL=text-embedding-v1

# B站配置
BILIBILI_SESSION_TOKEN=your_session_token
```

### 2. 基本使用

```python
from src import VideoVectorizer

# 初始化向量化器
vectorizer = VideoVectorizer()

# 处理视频
video_id = vectorizer.process_video_url(
    "https://www.bilibili.com/video/BV1VYvKzmERx/"
)

# 搜索内容
results = vectorizer.search_similar_content("中药", top_k=5)
for result in results:
    print(f"时间: {result['start_time_seconds']}s")
    print(f"内容: {result['content_snippet']}")
    print(f"相关性: {result['relevance_score']}")
```

### 3. 命令行使用

```bash
# 处理视频
python -m src.main process-video "https://www.bilibili.com/video/BV1VYvKzmERx/"

# 搜索内容
python -m src.main search "中药"
```

## API文档

### VideoVectorizer

主要的视频处理类。

#### 方法

- `process_video_url(url, force_reprocess=False)`: 处理视频URL
- `search_similar_content(query, top_k=5)`: 搜索相似内容
- `segment_subtitles_by_time(subtitles, interval_seconds=60)`: 按时间分块

### BilibiliInfoExtractor

B站视频信息提取器。

#### 方法

- `get_video_info(url)`: 获取视频基本信息
- `get_raw_subtitles_with_info(url)`: 获取视频字幕和元数据

## 在其他项目中使用

### 1. 作为Python包导入

```python
# 在其他项目中
from video_retrieval_backend import VideoVectorizer, BilibiliInfoExtractor

# 使用
vectorizer = VideoVectorizer()
results = vectorizer.search_similar_content("你的查询")
```

### 2. 复制特定模块

如果你只需要特定的功能，可以直接复制相关文件：

```python
# 只复制 vectorizer.py 和相关依赖
# 确保修改导入路径
```

### 3. 作为子模块

```bash
# 在其他项目中作为git子模块
git submodule add <your-repo-url> video-retrieval
```

## 开发

### 运行测试

```bash
python -m pytest tests/
```

### 代码格式化

```bash
black src/
flake8 src/
```

## 许可证

MIT License

## 贡献

欢迎提交Issue和Pull Request！
