"""
视频元数据存储模块

使用SQLite存储视频的基本信息和处理状态
支持B站、YouTube等多平台视频
"""

import logging
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any
import json

logger = logging.getLogger(__name__)


class VideoMetadataStorage:
    """视频元数据存储管理器"""
    
    def __init__(self, db_path: str = "data/video_metadata.db"):
        """
        初始化数据库连接
        
        Args:
            db_path: 数据库文件路径
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()
    
    def _init_database(self):
        """初始化数据库表结构"""
        with self._get_connection() as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS videos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    
                    -- 基本标识信息
                    platform TEXT NOT NULL,  -- 'bilibili', 'youtube', etc.
                    platform_id TEXT NOT NULL,  -- BV号、YouTube ID等
                    url TEXT NOT NULL UNIQUE,  -- 原始URL
                    
                    -- 视频基本信息
                    title TEXT,
                    description TEXT,
                    duration INTEGER,  -- 秒
                    upload_date TEXT,  -- YYYY-MM-DD格式
                    
                    -- 创作者信息
                    uploader TEXT,
                    uploader_id TEXT,
                    channel_url TEXT,
                    
                    -- 统计信息
                    view_count INTEGER DEFAULT 0,
                    like_count INTEGER DEFAULT 0,
                    
                    -- 处理状态
                    processing_status TEXT DEFAULT 'pending',  -- pending, processing, completed, failed
                    has_subtitles BOOLEAN DEFAULT FALSE,
                    vector_count INTEGER DEFAULT 0,  -- 生成的向量数量
                    
                    -- 元数据JSON存储
                    metadata_json TEXT,  -- 存储额外的平台特定信息
                    
                    -- 时间戳
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    processed_at TIMESTAMP NULL
                )
            ''')
            
            # 创建索引以提高查询性能
            conn.execute('CREATE INDEX IF NOT EXISTS idx_platform_id ON videos(platform, platform_id)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_url ON videos(url)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_status ON videos(processing_status)')
            conn.execute('CREATE INDEX IF NOT EXISTS idx_created_at ON videos(created_at)')
            
            logger.info("数据库表初始化完成")
    
    @contextmanager
    def _get_connection(self):
        """获取数据库连接的上下文管理器"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row  # 支持字典式访问
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def add_video(self, video_info: Dict[str, Any]) -> int:
        """
        添加视频记录
        
        Args:
            video_info: 视频信息字典
            
        Returns:
            插入的记录ID
        """
        # 提取平台信息
        url = video_info.get('webpage_url') or video_info.get('url', '')
        platform = self._detect_platform(url)
        platform_id = self._extract_platform_id(url, platform)
        
        # 准备插入数据
        insert_data = {
            'platform': platform,
            'platform_id': platform_id,
            'url': url,
            'title': video_info.get('title', ''),
            'description': (video_info.get('description') or '')[:1000],  # 限制长度
            'duration': video_info.get('duration', 0),
            'upload_date': video_info.get('upload_date', ''),
            'uploader': video_info.get('uploader', ''),
            'uploader_id': video_info.get('uploader_id', ''),
            'channel_url': video_info.get('channel_url', ''),
            'view_count': video_info.get('view_count', 0) or 0,
            'like_count': video_info.get('like_count', 0) or 0,
            'has_subtitles': bool(video_info.get('has_subtitles', False)),
            'metadata_json': json.dumps(video_info, ensure_ascii=False, default=str)
        }
        
        with self._get_connection() as conn:
            cursor = conn.execute('''
                INSERT OR REPLACE INTO videos 
                (platform, platform_id, url, title, description, duration, 
                 upload_date, uploader, uploader_id, channel_url, 
                 view_count, like_count, has_subtitles, metadata_json, updated_at)
                VALUES 
                (:platform, :platform_id, :url, :title, :description, :duration,
                 :upload_date, :uploader, :uploader_id, :channel_url,
                 :view_count, :like_count, :has_subtitles, :metadata_json, CURRENT_TIMESTAMP)
            ''', insert_data)
            
            video_id = cursor.lastrowid
            logger.info(f"添加视频记录: {platform_id} ({platform}) - {insert_data.get('title', 'Unknown')}")
            return video_id
    
    def get_video_by_url(self, url: str) -> Optional[Dict[str, Any]]:
        """
        根据URL获取视频信息
        
        Args:
            url: 视频URL
            
        Returns:
            视频信息字典或None
        """
        with self._get_connection() as conn:
            cursor = conn.execute('SELECT * FROM videos WHERE url = ?', (url,))
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
    
    def get_video_by_platform_id(self, platform: str, platform_id: str) -> Optional[Dict[str, Any]]:
        """
        根据平台和平台ID获取视频信息
        
        Args:
            platform: 平台名称
            platform_id: 平台ID
            
        Returns:
            视频信息字典或None
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                'SELECT * FROM videos WHERE platform = ? AND platform_id = ?', 
                (platform, platform_id)
            )
            row = cursor.fetchone()
            
            if row:
                return dict(row)
            return None
    
    def update_processing_status(self, video_id: int, status: str, vector_count: int = 0):
        """
        更新视频处理状态
        
        Args:
            video_id: 视频ID
            status: 处理状态 (pending, processing, completed, failed)
            vector_count: 生成的向量数量
        """
        processed_at = datetime.now().isoformat() if status == 'completed' else None
        
        with self._get_connection() as conn:
            conn.execute('''
                UPDATE videos 
                SET processing_status = ?, vector_count = ?, processed_at = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            ''', (status, vector_count, processed_at, video_id))
            
            logger.info(f"更新视频 {video_id} 状态: {status}, 向量数: {vector_count}")
    
    def get_videos_by_status(self, status: str, limit: int = 100) -> List[Dict[str, Any]]:
        """
        根据处理状态获取视频列表
        
        Args:
            status: 处理状态
            limit: 返回数量限制
            
        Returns:
            视频信息列表
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                'SELECT * FROM videos WHERE processing_status = ? ORDER BY created_at DESC LIMIT ?',
                (status, limit)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def get_recent_videos(self, limit: int = 50) -> List[Dict[str, Any]]:
        """
        获取最近添加的视频
        
        Args:
            limit: 返回数量限制
            
        Returns:
            视频信息列表
        """
        with self._get_connection() as conn:
            cursor = conn.execute(
                'SELECT * FROM videos ORDER BY created_at DESC LIMIT ?',
                (limit,)
            )
            return [dict(row) for row in cursor.fetchall()]
    
    def search_videos(self, keyword: str, limit: int = 20) -> List[Dict[str, Any]]:
        """
        搜索视频（按标题和描述）
        
        Args:
            keyword: 搜索关键词
            limit: 返回数量限制
            
        Returns:
            匹配的视频信息列表
        """
        with self._get_connection() as conn:
            cursor = conn.execute('''
                SELECT * FROM videos 
                WHERE title LIKE ? OR description LIKE ? OR uploader LIKE ?
                ORDER BY created_at DESC 
                LIMIT ?
            ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%', limit))
            return [dict(row) for row in cursor.fetchall()]
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取数据库统计信息
        
        Returns:
            统计信息字典
        """
        with self._get_connection() as conn:
            # 总视频数
            total_videos = conn.execute('SELECT COUNT(*) FROM videos').fetchone()[0]
            
            # 按状态统计
            status_stats = {}
            cursor = conn.execute('''
                SELECT processing_status, COUNT(*) as count 
                FROM videos 
                GROUP BY processing_status
            ''')
            for row in cursor.fetchall():
                status_stats[row[0]] = row[1]
            
            # 按平台统计
            platform_stats = {}
            cursor = conn.execute('''
                SELECT platform, COUNT(*) as count 
                FROM videos 
                GROUP BY platform
            ''')
            for row in cursor.fetchall():
                platform_stats[row[0]] = row[1]
            
            # 总向量数
            total_vectors = conn.execute('SELECT SUM(vector_count) FROM videos').fetchone()[0] or 0
            
            return {
                'total_videos': total_videos,
                'total_vectors': total_vectors,
                'status_distribution': status_stats,
                'platform_distribution': platform_stats
            }
    
    def delete_video(self, video_id: int) -> bool:
        """
        删除视频记录
        
        Args:
            video_id: 视频ID
            
        Returns:
            是否删除成功
        """
        with self._get_connection() as conn:
            cursor = conn.execute('DELETE FROM videos WHERE id = ?', (video_id,))
            success = cursor.rowcount > 0
            
            if success:
                logger.info(f"删除视频记录: {video_id}")
            
            return success
    
    def _detect_platform(self, url: str) -> str:
        """检测视频平台"""
        url_lower = url.lower()
        
        if 'bilibili.com' in url_lower or 'b23.tv' in url_lower:
            return 'bilibili'
        elif 'youtube.com' in url_lower or 'youtu.be' in url_lower:
            return 'youtube'
        else:
            return 'unknown'
    
    def _extract_platform_id(self, url: str, platform: str) -> str:
        """提取平台特定的ID"""
        if platform == 'bilibili':
            import re
            # 提取BV号或av号
            match = re.search(r'/video/([^/\?]+)', url)
            if match:
                return match.group(1)
        elif platform == 'youtube':
            import re
            # 提取YouTube视频ID
            patterns = [
                r'(?:youtube\.com/watch\?v=|youtu\.be/)([^&\n?#]+)',
                r'youtube\.com/embed/([^&\n?#]+)',
            ]
            for pattern in patterns:
                match = re.search(pattern, url)
                if match:
                    return match.group(1)
        
        # 如果无法提取，使用URL的hash作为ID
        return str(hash(url) % (10**10))


# 全局实例
_storage_instance: Optional[VideoMetadataStorage] = None


def get_video_storage(db_path: str = "data/video_metadata.db") -> VideoMetadataStorage:
    """获取全局视频存储实例"""
    global _storage_instance
    if _storage_instance is None:
        _storage_instance = VideoMetadataStorage(db_path)
    return _storage_instance


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 初始化存储
    storage = VideoMetadataStorage("test_video_metadata.db")
    
    # 示例视频信息
    test_video_info = {
        'webpage_url': 'https://www.bilibili.com/video/BV1234567890/',
        'title': '测试视频标题',
        'description': '这是一个测试视频的描述',
        'duration': 600,
        'uploader': '测试UP主',
        'uploader_id': 'test_user_123',
        'view_count': 10000,
        'like_count': 500,
        'has_subtitles': True
    }
    
    # 添加视频
    video_id = storage.add_video(test_video_info)
    print(f"添加的视频ID: {video_id}")
    
    # 查询视频
    video = storage.get_video_by_url(test_video_info['webpage_url'])
    print(f"查询结果: {video['title'] if video else 'Not found'}")
    
    # 更新状态
    storage.update_processing_status(video_id, 'completed', vector_count=10)
    
    # 获取统计信息
    stats = storage.get_statistics()
    print(f"统计信息: {stats}")
