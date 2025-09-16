# BilibiliInfoExtractor - B站视频信息提取器

## 概述

`BilibiliInfoExtractor` 是一个专门用于获取B站视频信息的轻量级工具类，不涉及任何下载功能。它提供两个核心方法：

1. **get_video_info()** - 从视频URL获取基本信息和字幕
2. **get_user_videos()** - 从用户主页URL获取视频列表（按时间排序）

## 核心功能详解

### 1. 视频信息获取（包含字幕）

```python
# 获取视频基本信息和字幕
extractor = BilibiliInfoExtractor()
info = extractor.get_video_info(video_url)

# 返回的信息包括：
{
    'title': '视频标题',
    'duration': 123,  # 秒
    'uploader': '上传者',
    'upload_date': '20231201',
    'view_count': 10000,
    'description': '视频描述',
    'thumbnail': '缩略图URL',
    'tags': ['标签1', '标签2'],
    'subtitles': {  # 手动字幕
        'zh-CN': [{'url': '字幕URL', 'ext': 'srt', 'name': '中文'}]
    },
    'automatic_subtitles': {  # 自动生成字幕
        'zh-CN': [{'url': '字幕URL', 'ext': 'vtt', 'name': '中文 (auto)'}]
    },
    'has_subtitles': True  # 是否有字幕
}
```

### 2. 用户视频列表获取

```python
# 获取用户主页视频列表（按时间排序）
user_data = extractor.get_user_videos(user_url, max_videos=20)

# 返回的信息包括：
{
    'user_info': {
        'uploader': '用户名',
        'uploader_id': '用户ID',
        'channel_url': '频道URL',
        'description': '用户描述',
        'subscriber_count': 1000  # 粉丝数
    },
    'videos': [  # 视频列表
        {
            'title': '视频标题',
            'duration': 123,
            'upload_date': '20231201',
            'view_count': 5000,
            'webpage_url': '视频URL',
            # ... 其他视频信息
        }
    ],
    'total_videos': 15,
    'requested_max': 20,
    'sorted_by_time': True
}
```

### 3. URL类型检测

```python
# 检测URL类型
is_bilibili_url(url)        # 是否为B站链接
is_bilibili_user_url(url)   # 是否为用户主页链接
is_bilibili_video_url(url)  # 是否为视频链接
```

## 使用示例

### 完整使用流程

```python
from pipeline.bilibili_downloader import BilibiliInfoExtractor, is_bilibili_user_url, is_bilibili_video_url

extractor = BilibiliInfoExtractor()

# 1. 处理单个视频URL
if is_bilibili_video_url(url):
    # 获取视频信息和字幕
    video_info = extractor.get_video_info(url)
    
    if video_info:
        print(f"标题: {video_info['title']}")
        print(f"有字幕: {video_info['has_subtitles']}")
        print(f"观看次数: {video_info['view_count']}")

# 2. 处理用户主页URL
elif is_bilibili_user_url(url):
    # 获取用户视频列表
    user_data = extractor.get_user_videos(url, max_videos=10)
    
    if user_data:
        print(f"用户: {user_data['user_info']['uploader']}")
        print(f"视频数量: {user_data['total_videos']}")
        
        # 处理每个视频
        for video in user_data['videos']:
            print(f"- {video['title']} ({video['upload_date']})")
```

## 支持的URL格式

### 视频URL
- `https://www.bilibili.com/video/BV1xx411c7xo`
- `https://b23.tv/abcd123`
- `https://m.bilibili.com/video/BV1xx411c7xo`

### 用户主页URL
- `https://space.bilibili.com/123456`
- `https://space.bilibili.com/123456/video`

## 注意事项

1. **网络依赖**：所有功能都需要网络连接，建议在稳定的网络环境下使用
2. **速率限制**：B站可能对API访问有速率限制，建议适当控制请求频率
3. **字幕可用性**：不是所有视频都有字幕，字幕获取结果取决于视频本身
4. **用户隐私**：某些用户可能设置了隐私权限，无法获取其视频列表
5. **URL有效性**：请确保使用有效的B站URL，无效URL会导致功能失败

## 错误处理

所有方法都包含了完善的错误处理机制：
- 返回 `None` 表示操作失败
- 使用日志记录详细的错误信息
- 建议在使用前检查返回值是否为 `None`

```python
result = downloader.get_video_info(url)
if result is None:
    print("获取视频信息失败，请检查URL或网络连接")
else:
    # 处理成功的结果
    pass
```