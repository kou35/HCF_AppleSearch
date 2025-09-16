"""
B站视频信息提取器模块

该模块提供了简化的B站视频信息提取功能：
- 视频基本信息获取和字幕提取
- 用户视频列表获取
- URL解析和验证
"""

import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple

import requests
import yt_dlp

logger = logging.getLogger(__name__)


class BilibiliInfoExtractor:
    """B站视频信息提取器 - 简化版"""
    
    def __init__(self, session_token: Optional[str] = None):
        """
        初始化信息提取器
        
        Args:
            session_token: Bilibili会话令牌 (SESSDATA cookie)，用于获取字幕等需要登录的内容
        """
        # yt-dlp 基础配置选项（仅用于信息提取）
        self.base_opts = {
            'quiet': True,
            'no_warnings': True,
            'extractflat': False,
            'ignoreerrors': False,
        }
        
        # 会话令牌
        self.session_token = session_token
        
        # 请求头配置
        self.headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json',
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://www.bilibili.com',
        }
        
        # cookies配置
        self.cookies = {}
        if session_token:
            self.cookies['SESSDATA'] = session_token
    
    def get_video_info(self, url: str, include_detailed_subtitles: bool = False, 
                      should_show_timestamp: bool = True, save_to_json: bool = False) -> Optional[Dict[str, Any]]:
        """
        获取视频完整信息（核心方法）
        
        Args:
            url: B站视频URL
            include_detailed_subtitles: 是否包含详细字幕内容（分组处理后的字幕）
            should_show_timestamp: 当include_detailed_subtitles=True时，是否在字幕中显示时间戳
            save_to_json: 是否将视频信息和字幕保存为JSON文件
            
        Returns:
            视频信息字典，包含基本信息、字幕URLs，以及可选的详细字幕内容
        """
        try:
            # 1. 使用yt-dlp获取基本信息和字幕URLs
            opts = self.base_opts.copy()
            opts.update({
                'writesubtitles': True,
                'writeautomaticsub': True,
                'listsubtitles': True,
            })
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                
                if not info:
                    return None
                
                result = {
                    'id': info.get('id'),
                    'title': info.get('title'),
                    'duration': info.get('duration'),
                    'uploader': info.get('uploader'),
                    'uploader_id': info.get('uploader_id'),
                    'upload_date': info.get('upload_date'),
                    'view_count': info.get('view_count'),
                    'like_count': info.get('like_count'),
                    'description': info.get('description'),
                    'webpage_url': info.get('webpage_url'),
                    'thumbnail': info.get('thumbnail'),
                    'tags': info.get('tags', []),
                }
                
                # 处理字幕URLs信息
                subtitles = {}
                auto_subtitles = {}
                
                if info.get('subtitles'):
                    for lang, subs in info['subtitles'].items():
                        subtitles[lang] = [{
                            'url': sub.get('url'),
                            'ext': sub.get('ext'),
                            'name': sub.get('name', lang)
                        } for sub in subs if sub.get('url')]
                
                # 自动生成字幕
                if info.get('automatic_captions'):
                    for lang, subs in info['automatic_captions'].items():
                        auto_subtitles[lang] = [{
                            'url': sub.get('url'),
                            'ext': sub.get('ext'),
                            'name': sub.get('name', f'{lang} (auto)')
                        } for sub in subs if sub.get('url')]
                
                result['subtitles'] = subtitles
                result['automatic_subtitles'] = auto_subtitles
                result['has_subtitles'] = bool(subtitles or auto_subtitles)
                
                # 2. 如果需要详细字幕内容，则获取并处理
                if include_detailed_subtitles:
                    detailed_subtitle_result = self._get_detailed_subtitles_internal(url, should_show_timestamp)
                    if detailed_subtitle_result:
                        result['detailed_subtitles'] = {
                            'title': detailed_subtitle_result.get('title'),
                            'subtitles_array': detailed_subtitle_result.get('subtitles_array'),
                            'description_text': detailed_subtitle_result.get('description_text')
                        }
                        logger.info(f"已获取详细字幕内容，分组数: {len(detailed_subtitle_result.get('subtitles_array', []))}")
                    else:
                        result['detailed_subtitles'] = None
                        logger.warning("详细字幕获取失败")
                
                # 3. 如果需要保存JSON文件
                if save_to_json:
                    self._save_to_json(result, detailed_subtitle_result)
                
                logger.info(f"成功获取视频信息: {result['title']}")
                return result
                
        except Exception as e:
            logger.error(f"获取视频信息失败: {e}")
            return None
    
    def get_user_videos(self, user_url: str, max_videos: int = 20) -> Optional[Dict[str, Any]]:
        """
        获取用户主页的视频列表（核心方法）
        
        Args:
            user_url: B站用户主页URL (如: https://space.bilibili.com/用户ID)
            max_videos: 最大获取视频数量
            
        Returns:
            包含用户信息和视频列表的字典，如果失败返回None
        """
        try:
            # 配置选项 - 不使用extract_flat，一次性获取详细信息
            opts = self.base_opts.copy()
            opts.update({
                'extract_flat': False,  # 获取详细信息
                'playlistend': max_videos,  # 限制获取数量
                'writesubtitles': False,  # 不获取字幕以提高速度
                'writeautomaticsub': False,
            })
            
            with yt_dlp.YoutubeDL(opts) as ydl:
                # 获取用户频道信息和视频列表
                user_info = ydl.extract_info(user_url, download=False)
                
                if not user_info:
                    logger.error("无法获取用户信息")
                    return None
                
                videos = []
                entries = user_info.get('entries', [])
                
                if entries:
                    logger.info(f"找到 {len(entries)} 个视频")
                    
                    # 处理已经获取到的详细信息
                    for i, video_info in enumerate(entries[:max_videos]):
                        if video_info:
                            try:
                                video_data = {
                                    'id': video_info.get('id'),
                                    'title': video_info.get('title'),
                                    'duration': video_info.get('duration'),
                                    'upload_date': video_info.get('upload_date'),
                                    'view_count': video_info.get('view_count'),
                                    'like_count': video_info.get('like_count'),
                                    'webpage_url': video_info.get('webpage_url'),
                                    'thumbnail': video_info.get('thumbnail'),
                                    'description': self._truncate_description(video_info.get('description', '')),
                                }
                                videos.append(video_data)
                                logger.info(f"已处理第 {i+1}/{min(len(entries), max_videos)} 个视频信息")
                            except Exception as e:
                                logger.warning(f"处理视频 {video_info.get('title', 'Unknown')} 信息失败: {e}")
                                continue
                
                # 按上传时间排序（最新在前）
                videos.sort(key=lambda x: x.get('upload_date', ''), reverse=True)
                
                result = {
                    'user_info': {
                        'uploader': user_info.get('uploader'),
                        'uploader_id': user_info.get('uploader_id'),
                        'channel_url': user_info.get('channel_url'),
                        'description': user_info.get('description'),
                        'subscriber_count': user_info.get('subscriber_count'),
                    },
                    'videos': videos,
                    'total_videos': len(videos),
                    'requested_max': max_videos,
                }
                
                logger.info(f"成功获取用户 {user_info.get('uploader', 'Unknown')} 的 {len(videos)} 个视频")
                return result
                    
        except Exception as e:
            logger.error(f"获取用户视频列表失败: {e}")
            return None
    
    # === 私有辅助方法 ===
    
    def _get_detailed_subtitles_internal(self, url: str, should_show_timestamp: bool = True) -> Optional[Dict[str, Any]]:
        """内部方法：获取详细字幕"""
        result = self._extract_video_id(url)
        if not result:
            logger.error("无法提取视频ID")
            return None
        
        video_id, page_number_str = result
        page_number = int(page_number_str) if page_number_str else None
        
        return self._fetch_bilibili_subtitle(video_id, page_number, should_show_timestamp)
    
    def _extract_video_id(self, url: str) -> Optional[Tuple[str, Optional[str]]]:
        """从B站视频URL提取视频ID"""
        match_result = re.search(r'/video/([^/\?]+)', url)
        if not match_result:
            logger.warning(f"无法从URL提取视频ID: {url}")
            return None
            
        video_id = match_result.group(1)
        
        # 正则获取p=后面的数字
        page_number = re.search(r'p=(\d+)', url)
        page_str = page_number.group(1) if page_number else None
        
        return video_id, page_str
    
    def _fetch_bilibili_subtitle(self, video_id: str, page_number: Optional[int] = None, should_show_timestamp: bool = True) -> Optional[Dict[str, Any]]:
        """获取B站视频字幕"""
        try:
            # 1. 获取字幕URLs
            res = self._fetch_bilibili_subtitle_urls(video_id)
            if not res:
                return None
            
            title = res.get('title')
            desc = res.get('desc')
            dynamic = res.get('dynamic')
            subtitle = res.get('subtitle')
            
            # 处理描述文本
            has_description = desc or dynamic
            description_text = f"{desc or ''} {dynamic or ''}".strip() if has_description else None
            
            subtitle_list = subtitle.get('list') if subtitle else None
            if not subtitle_list or len(subtitle_list) < 1:
                return {
                    'title': title,
                    'subtitles_array': None,
                    'description_text': description_text
                }
            
            # 2. 选择最佳字幕 (优先中文)
            better_subtitle = None
            for sub in subtitle_list:
                if sub.get('lan') == 'zh-CN':
                    better_subtitle = sub
                    break
            
            if not better_subtitle:
                better_subtitle = subtitle_list[0]
            
            # 3. 处理字幕URL 
            subtitle_url = better_subtitle.get('subtitle_url', '')
            if not subtitle_url:
                subtitle_url = better_subtitle.get('url', '')
            
            # 处理相对URL
            if subtitle_url and subtitle_url.startswith('//'):
                subtitle_url = f"https:{subtitle_url}"
            
            logger.info(f"选择的字幕: {better_subtitle.get('lan_doc', better_subtitle.get('lan', 'unknown'))}")
            logger.info(f"字幕URL: {subtitle_url}")
            
            # 4. 下载字幕内容
            subtitle_response = self._download_subtitle_content(subtitle_url)
            if not subtitle_response:
                return {
                    'title': title,
                    'subtitles_array': None,
                    'description_text': description_text
                }
            
            # 5. 处理字幕并分组
            transcripts = self._reduce_bilibili_subtitle_timestamp(
                subtitle_response, 
                should_show_timestamp
            )   
            
            return {
                'title': title,
                'subtitles_array': transcripts,
                'description_text': description_text
            }
                    
        except Exception as e:
            logger.error(f"获取字幕失败: {e}")
            return None
    
    def _fetch_video_basic_info(self, video_id: str) -> Optional[Dict[str, Any]]:
        """获取B站视频基本信息"""
        try:
            # 构建请求参数
            if video_id.startswith('av'):
                params = f"?aid={video_id[2:]}"
            else:
                params = f"?bvid={video_id}"
            
            request_url = f"https://api.bilibili.com/x/web-interface/view{params}"
            logger.info(f"请求视频基本信息: {request_url}")
            
            response = requests.get(request_url, headers=self.headers, cookies=self.cookies)
            response.raise_for_status()
            
            json_data = response.json()
            
            if json_data.get('code') != 0:
                logger.error(f"API错误: {json_data.get('message', 'unknown error')}")
                return None
            
            return json_data.get('data', {})
                        
        except Exception as e:
            logger.error(f"获取视频基本信息失败: {e}")
            return None
    
    def _fetch_subtitle_list(self, aid: str, cid: str) -> Optional[List[Dict]]:
        """获取视频字幕列表"""
        try:
            page_url = f"https://api.bilibili.com/x/player/wbi/v2?aid={aid}&cid={cid}"
            logger.info(f"获取字幕列表: {page_url}")
            
            response = requests.get(page_url, headers=self.headers, cookies=self.cookies)
            response.raise_for_status()
            
            page_data = response.json()
            
            if page_data.get('code') == 0:
                subtitle_data = page_data.get('data', {}).get('subtitle', {})
                subtitles = subtitle_data.get('subtitles', [])
                
                if subtitles:
                    logger.info(f"找到字幕: {len(subtitles)}个")
                    return subtitles
                    
        except Exception as e:
            logger.warning(f"获取字幕列表失败: {e}")
            
        return None
    
    def _fetch_bilibili_subtitle_urls(self, video_id: str) -> Optional[Dict[str, Any]]:
        """获取B站视频字幕URLs"""
        # 1. 获取视频基本信息
        video_data = self._fetch_video_basic_info(video_id)
        if not video_data:
            return None
        
        # 2. 获取字幕列表
        aid = video_data.get('aid')
        cid = video_data.get('cid')
        
        if aid and cid:
            subtitle_list = self._fetch_subtitle_list(str(aid), str(cid))
            if subtitle_list:
                video_data['subtitle'] = {'list': subtitle_list}
        
        return video_data
    
    def _reduce_bilibili_subtitle_timestamp(self, subtitles: List[Dict], should_show_timestamp: bool = True) -> List[Dict]:
        """字幕分组和时间戳处理"""
        if not subtitles:
            return []
        
        # 把字幕数组总共分成30组
        TOTAL_GROUP_COUNT = 30
        # 如果字幕不够多，就每7句话合并一下
        MINIMUM_COUNT_ONE_GROUP = 7
        
        each_group_count = (
            len(subtitles) / TOTAL_GROUP_COUNT 
            if len(subtitles) > TOTAL_GROUP_COUNT 
            else MINIMUM_COUNT_ONE_GROUP
        )
        
        accumulator = []
        
        for index, current in enumerate(subtitles):
            # 计算当前元素在哪一组
            group_index = index // MINIMUM_COUNT_ONE_GROUP
            
            # 如果是当前组的第一个元素，初始化这一组
            if group_index >= len(accumulator):
                start_time = current.get('from', 0)
                text_prefix = f"{start_time} - " if should_show_timestamp else ""
                
                accumulator.append({
                    'index': group_index,
                    's': start_time,  # 开始时间
                    'text': text_prefix
                })
            
            # 将当前元素添加到当前组的字符串末尾
            content = current.get('content', '')
            accumulator[group_index]['text'] += content + ' '
        
        return accumulator
    
    def _download_subtitle_content(self, subtitle_url: str) -> Optional[List[Dict]]:
        """下载字幕内容"""
        try:
            # 处理相对URL
            if subtitle_url.startswith('//'):
                subtitle_url = f"https:{subtitle_url}"
            
            response = requests.get(subtitle_url, headers=self.headers)
            response.raise_for_status()
            
            subtitle_data = response.json()
            return subtitle_data.get('body', [])
            
        except Exception as e:
            logger.error(f"下载字幕内容失败: {e}")
            return None
    
    def _truncate_description(self, description: str, max_length: int = 200) -> str:
        """截取描述文本"""
        if not description:
            return ''
        
        return description[:max_length] + '...' if len(description) > max_length else description
    
    def _save_to_json(self, result: Dict[str, Any], detailed_subtitle_result: Optional[Dict[str, Any]]):
        """保存视频信息到JSON文件"""
        try:
            import os
            from pathlib import Path
            
            # 获取视频ID (BV号)
            video_id = result.get('id')
            if not video_id:
                logger.warning("无法获取视频ID，跳过JSON文件保存")
                return
            
            # 创建保存目录
            data_dir = Path(__file__).parent.parent.parent / "data"
            data_dir.mkdir(exist_ok=True)
            
            # 构建要保存的数据
            json_data = {
                'video_info': {
                    'id': result.get('id'),
                    'title': result.get('title'),
                    'duration': result.get('duration'),
                    'uploader': result.get('uploader'),
                    'upload_date': result.get('upload_date'),
                    'view_count': result.get('view_count'),
                    'webpage_url': result.get('webpage_url')
                }
            }
            
            # 如果有详细字幕，添加字幕时间戳信息
            if detailed_subtitle_result and detailed_subtitle_result.get('subtitles_array'):
                json_data['subtitles'] = detailed_subtitle_result['subtitles_array']
            
            # 保存为JSON文件
            json_file = data_dir / f"{video_id}.json"
            with open(json_file, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)
            
            logger.info(f"已保存视频信息到: {json_file}")
            
        except Exception as save_error:
            logger.error(f"保存JSON文件失败: {save_error}")


# === 工具函数 ===

def is_bilibili_url(url: str) -> bool:
    """检查URL是否为B站链接"""
    bilibili_domains = [
        'bilibili.com',
        'www.bilibili.com',
        'b23.tv',
        'm.bilibili.com'
    ]
    
    return any(domain in url.lower() for domain in bilibili_domains)


def is_bilibili_user_url(url: str) -> bool:
    """检查URL是否为B站用户主页链接"""
    return 'space.bilibili.com' in url.lower()


def is_bilibili_video_url(url: str) -> bool:
    """检查URL是否为B站视频链接"""
    return '/video/' in url.lower() or 'b23.tv' in url.lower()


# 使用示例
if __name__ == "__main__":
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    extractor = BilibiliInfoExtractor(session_token="84e144f4%2C1772509098%2C3d909%2A92CjDTmHbR_xUerE1j5O1oB7te_QyW0WfRZzdy70BJKjuDHek8ZG5wVX6W85UGdMj4C4ISVnNyN2xBd0NTZkk1UkIwZ2hJRUpQNnU5ajlLV1VacEdyNjZ3ZW1JZnFPNGlwcmR2TDBqN2d1ZWJEbENwckpHc1VmanAzM3Z6bjhLWHIwVzR4SVdPYXpRIIEC")
    
    # 示例URL（需要替换为实际的B站视频URL和用户URL）
    test_video_url = "https://www.bilibili.com/video/BV1VYvKzmERx/?spm_id_from=333.1387.upload.video_card.click"
    test_user_url = "https://space.bilibili.com/21442590/?spm_id_from=333.788.upinfo.head.click"  # 替换为实际用户ID
    
    print("=== B站视频信息提取器示例（简化版）===")
    
    print("\n1. 获取完整视频信息（包含详细字幕内容）")
    if is_bilibili_video_url(test_video_url):
        complete_info = extractor.get_video_info(test_video_url, include_detailed_subtitles=True, should_show_timestamp=True, save_to_json=True)
        
        if complete_info:
            print(f"✅ 视频标题: {complete_info['title']}")
            print(f"   视频时长: {complete_info['duration']}秒")
            print(f"   上传者: {complete_info['uploader']}")
            print(f"   是否有字幕: {complete_info['has_subtitles']}")
            
            # 显示详细字幕信息
            if complete_info.get('detailed_subtitles') and complete_info['detailed_subtitles'].get('subtitles_array'):
                subtitles_array = complete_info['detailed_subtitles']['subtitles_array']
                print(f"   详细字幕分组数: {len(subtitles_array)}")
                print("   前3个字幕分组:")
                for i, group in enumerate(subtitles_array[:3], 1):
                    print(f"     分组{i} (开始时间: {group['s']}秒): {group['text'][:100]}...")
            else:
                print("   该视频没有可用的详细字幕")
        else:
            print("❌ 获取完整视频信息失败")
    
    print("\n2. 获取用户视频列表")
    if is_bilibili_user_url(test_user_url):
        user_data = extractor.get_user_videos(test_user_url, max_videos=5)
        if user_data:
            print(f"✅ 用户: {user_data['user_info']['uploader']}")
            print(f"   用户ID: {user_data['user_info']['uploader_id']}")
            print(f"   获取到 {user_data['total_videos']} 个视频（按时间排序）:")
            
            for i, video in enumerate(user_data['videos'][:3], 1):
                print(f"   {i}. {video['title']}")
                print(f"      上传日期: {video.get('upload_date', 'Unknown')}")
                print(f"      观看次数: {video.get('view_count', 'Unknown')}")
                print(f"      视频链接: {video.get('webpage_url', 'Unknown')}")
        else:
            print("❌ 获取用户视频列表失败")
    
    print("注意：请将示例URL替换为真实的B站链接进行测试")