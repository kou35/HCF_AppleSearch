# Video Retrieval System

B站视频检索系统，支持视频信息提取、字幕处理和向量化搜索。

## 功能特性

- **视频信息提取**: 从B站视频URL获取基本信息和字幕
- **用户视频列表**: 从用户主页URL获取所有视频列表
- **字幕处理**: 智能分组和时间戳处理
- **向量化搜索**: 基于Milvus的语义搜索功能

## 核心组件

### BilibiliInfoExtractor
B站视频信息提取器，提供两个核心方法：
- `get_video_info()` - 获取视频信息和字幕
- `get_user_videos()` - 获取用户视频列表

### VideoVectorizer  
视频向量化处理器，负责：
- 字幕分块处理
- 向量化存储
- Milvus集成

## 快速开始

1. 安装依赖
```bash
pip install -r requirements.txt
```

2. 配置环境变量
```bash
cp .env.example .env
# 编辑 .env 文件，添加必要的配置
```

3. 运行示例
```bash
python -m backend.src.pipeline.bilibiliInfoExtractor
```

## 项目结构

```
├── backend/
│   ├── src/
│   │   ├── pipeline/
│   │   │   ├── bilibiliInfoExtractor.py  # B站信息提取
│   │   │   └── vectorizer.py             # 向量化处理
│   │   └── ...
├── data/                                 # 数据存储目录
├── .env                                  # 环境配置
└── README.md
```

## 注意事项

- 请确保网络连接正常，能够访问B站API
- 某些功能可能需要B站登录状态（SESSDATA cookie）
- 数据库文件和敏感配置已在 .gitignore 中排除
