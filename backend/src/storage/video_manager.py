"""
视频管理模块

提供高级的视频管理功能，包括去重、批量处理、状态管理等
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path

from .video_metadata import VideoMetadataStorage, get_video_storage

logger = logging.getLogger(__name__)


class VideoManager:
    """视频管理器 - 提供高级视频管理功能"""
    
    def __init__(self, db_path: str = "data/video_metadata.db"):
        """
        初始化视频管理器
        
        Args:
            db_path: 数据库文件路径
        """
        self.storage = get_video_storage(db_path)
    
    def add_video_if_not_exists(self, video_info: Dict[str, Any]) -> Tuple[int, bool]:
        """
        添加视频（如果不存在的话）
        
        Args:
            video_info: 视频信息字典
            
        Returns:
            (video_id, is_new) - 视频ID和是否为新添加
        """
        url = video_info.get('webpage_url') or video_info.get('url', '')
        
        # 检查是否已存在
        existing_video = self.storage.get_video_by_url(url)
        if existing_video:
            logger.info(f"视频已存在: {existing_video['title']} (ID: {existing_video['id']})")
            return existing_video['id'], False
        
        # 添加新视频
        video_id = self.storage.add_video(video_info)
        logger.info(f"添加新视频: {video_info.get('title', 'Unknown')} (ID: {video_id})")
        return video_id, True
    
    def start_processing(self, video_id: int) -> bool:
        """
        开始处理视频（设置状态为processing）
        
        Args:
            video_id: 视频ID
            
        Returns:
            是否成功设置状态
        """
        try:
            self.storage.update_processing_status(video_id, 'processing')
            return True
        except Exception as e:
            logger.error(f"设置处理状态失败: {e}")
            return False
    
    def complete_processing(self, video_id: int, vector_count: int) -> bool:
        """
        完成视频处理
        
        Args:
            video_id: 视频ID
            vector_count: 生成的向量数量
            
        Returns:
            是否成功更新状态
        """
        try:
            self.storage.update_processing_status(video_id, 'completed', vector_count)
            return True
        except Exception as e:
            logger.error(f"更新完成状态失败: {e}")
            return False
    
    def fail_processing(self, video_id: int, error_message: str = "") -> bool:
        """
        标记视频处理失败
        
        Args:
            video_id: 视频ID
            error_message: 错误信息
            
        Returns:
            是否成功更新状态
        """
        try:
            self.storage.update_processing_status(video_id, 'failed')
            # 可以在这里记录错误信息到日志或数据库
            logger.error(f"视频 {video_id} 处理失败: {error_message}")
            return True
        except Exception as e:
            logger.error(f"更新失败状态失败: {e}")
            return False
    
    def get_pending_videos(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取待处理的视频列表
        
        Args:
            limit: 返回数量限制
            
        Returns:
            待处理视频列表
        """
        return self.storage.get_videos_by_status('pending', limit)
    
    def get_failed_videos(self, limit: int = 10) -> List[Dict[str, Any]]:
        """
        获取处理失败的视频列表
        
        Args:
            limit: 返回数量限制
            
        Returns:
            失败视频列表
        """
        return self.storage.get_videos_by_status('failed', limit)
    
    def retry_failed_video(self, video_id: int) -> bool:
        """
        重试失败的视频
        
        Args:
            video_id: 视频ID
            
        Returns:
            是否成功重置状态
        """
        try:
            self.storage.update_processing_status(video_id, 'pending')
            logger.info(f"重置视频 {video_id} 状态为待处理")
            return True
        except Exception as e:
            logger.error(f"重试视频失败: {e}")
            return False
    
    def get_video_info(self, video_id: int) -> Optional[Dict[str, Any]]:
        """
        获取视频详细信息
        
        Args:
            video_id: 视频ID
            
        Returns:
            视频信息字典或None
        """
        # 这里可以通过ID查询，需要在storage中添加对应方法
        # 暂时通过遍历实现
        videos = self.storage.get_recent_videos(1000)  # 获取较多记录进行查找
        for video in videos:
            if video['id'] == video_id:
                return video
        return None
    
    def batch_add_videos(self, video_info_list: List[Dict[str, Any]]) -> List[Tuple[int, bool]]:
        """
        批量添加视频
        
        Args:
            video_info_list: 视频信息列表
            
        Returns:
            (video_id, is_new) 元组列表
        """
        results = []
        for video_info in video_info_list:
            try:
                result = self.add_video_if_not_exists(video_info)
                results.append(result)
            except Exception as e:
                logger.error(f"批量添加视频失败: {e}")
                # 可以选择继续处理其他视频或直接抛出异常
                continue
        
        logger.info(f"批量添加完成: {len(results)} 个视频")
        return results
    
    def get_processing_queue_status(self) -> Dict[str, Any]:
        """
        获取处理队列状态
        
        Returns:
            队列状态信息
        """
        stats = self.storage.get_statistics()
        
        # 获取各状态的视频数量
        pending_count = stats['status_distribution'].get('pending', 0)
        processing_count = stats['status_distribution'].get('processing', 0)
        completed_count = stats['status_distribution'].get('completed', 0)
        failed_count = stats['status_distribution'].get('failed', 0)
        
        return {
            'total_videos': stats['total_videos'],
            'total_vectors': stats['total_vectors'],
            'queue_status': {
                'pending': pending_count,
                'processing': processing_count,
                'completed': completed_count,
                'failed': failed_count
            },
            'platform_distribution': stats['platform_distribution']
        }
    
    def cleanup_old_failed_videos(self, days_old: int = 7) -> int:
        """
        清理旧的失败记录
        
        Args:
            days_old: 多少天前的失败记录
            
        Returns:
            清理的记录数量
        """
        # 这个功能需要在storage中添加按时间查询的方法
        # 暂时返回0，表示功能待实现
        logger.info(f"清理功能待实现: {days_old} 天前的失败记录")
        return 0
    
    def export_video_list(self, output_file: str, status: Optional[str] = None) -> bool:
        """
        导出视频列表到文件
        
        Args:
            output_file: 输出文件路径
            status: 过滤状态（可选）
            
        Returns:
            是否导出成功
        """
        try:
            import json
            
            if status:
                videos = self.storage.get_videos_by_status(status, 10000)
            else:
                videos = self.storage.get_recent_videos(10000)
            
            # 简化视频信息用于导出
            export_data = []
            for video in videos:
                export_data.append({
                    'id': video['id'],
                    'platform': video['platform'],
                    'platform_id': video['platform_id'],
                    'url': video['url'],
                    'title': video['title'],
                    'uploader': video['uploader'],
                    'duration': video['duration'],
                    'processing_status': video['processing_status'],
                    'vector_count': video['vector_count'],
                    'created_at': video['created_at']
                })
            
            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"导出 {len(export_data)} 个视频记录到 {output_file}")
            return True
            
        except Exception as e:
            logger.error(f"导出视频列表失败: {e}")
            return False


# 全局实例
_manager_instance: Optional[VideoManager] = None


def get_video_manager(db_path: str = "data/video_metadata.db") -> VideoManager:
    """获取全局视频管理器实例"""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = VideoManager(db_path)
    return _manager_instance


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 初始化管理器
    manager = VideoManager("test_video_manager.db")
    
    # 示例：添加视频
    test_video = {
        'webpage_url': 'https://www.bilibili.com/video/BV1234567890/',
        'title': '测试视频 - 如何选择显卡',
        'description': '这是一个关于显卡选择的教程视频',
        'duration': 1200,
        'uploader': 'TechReviewer',
        'uploader_id': 'tech_reviewer_123',
        'view_count': 50000,
        'like_count': 2000,
        'has_subtitles': True
    }
    
    # 添加视频（去重）
    video_id, is_new = manager.add_video_if_not_exists(test_video)
    print(f"视频ID: {video_id}, 是否新增: {is_new}")
    
    # 开始处理
    if manager.start_processing(video_id):
        print("开始处理视频...")
        
        # 模拟处理完成
        if manager.complete_processing(video_id, vector_count=15):
            print("处理完成")
    
    # 获取队列状态
    status = manager.get_processing_queue_status()
    print(f"队列状态: {status}")
    
    # 导出视频列表
    if manager.export_video_list("video_export.json"):
        print("视频列表导出成功")
