"""
视频处理和向量化模块
"""
import logging
import os
import json
from typing import Any, Dict, List, Optional

from pymilvus import MilvusClient
import requests
import numpy as np

# LangChain embedding imports
from langchain_community.embeddings import DashScopeEmbeddings
from langchain.embeddings.openai import OpenAIEmbeddings
from langchain.embeddings.base import Embeddings

try:
    # 尝试相对导入（当作为模块运行时）
    from .bilibiliInfoExtractor import BilibiliInfoExtractor
    from ..core.config import get_settings
    from ..storage.video_manager import get_video_manager
except ImportError:
    # 如果相对导入失败，使用绝对导入（当直接运行时）
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
    from src.pipeline.bilibiliInfoExtractor import BilibiliInfoExtractor
    from src.core.config import get_settings
    from src.storage.video_manager import get_video_manager

logger = logging.getLogger(__name__)


class VideoVectorizer:
    """
    负责处理视频信息，将字幕分块、向量化并存入Milvus
    """
    def __init__(self, session_token: Optional[str] = None):
        self.settings = get_settings()
        self.bilibili_extractor = BilibiliInfoExtractor(
            session_token=session_token or self.settings.bilibili.session_token
        )
        self.video_manager = get_video_manager()  # 初始化视频管理器
        self._init_milvus_connection()
        self._init_embedding_service()

    def _init_milvus_connection(self):
        """初始化Milvus Lite连接"""    
        try:
            # 获取Milvus配置
            milvus_config = self.settings.get_milvus_config()
            self.collection_name = milvus_config["collection_name"]
            self.db_file = milvus_config["db_file"]
            
            # 创建Milvus Lite客户端，使用本地数据库文件
            self.milvus_client = MilvusClient(self.db_file)
            
            logger.info(f"成功初始化 Milvus Lite 客户端")
            logger.info(f"数据库文件: {self.db_file}")
            logger.info(f"集合名称: {self.collection_name}")
            
        except Exception as e:
            logger.error(f"初始化 Milvus Lite 连接失败: {e}")
            raise

    def _init_embedding_service(self):
        """初始化embedding服务"""
        self.embedding_config = self.settings.get_embedding_config()
        self.embeddings: Optional[Embeddings] = None
        
        try:
            if self.embedding_config["service"] == "bailian":
                if self.embedding_config["api_key"]:
                    self.embeddings = DashScopeEmbeddings(
                        dashscope_api_key=self.embedding_config["api_key"],
                        model=self.embedding_config["model"]
                    )
                    logger.info("百炼embedding服务初始化成功")
                else:
                    logger.warning("百炼API密钥未配置，将使用虚拟向量")
                    
            else:
                logger.warning("未知的embedding服务，将使用虚拟向量")
                
        except Exception as e:
            logger.error(f"初始化embedding服务失败: {e}")
            self.embeddings = None

    def segment_subtitles_by_time(self, raw_subtitles: List[Dict], interval_seconds: Optional[int] = None) -> List[Dict[str, Any]]:
        """
        将原始字幕按固定时间间隔（如60秒）分段

        Args:
            raw_subtitles: BilibiliInfoExtractor 返回的原始字幕列表
            interval_seconds: 每个分段的时长（秒），如果为None则使用配置文件中的值

        Returns:
            分段后的字幕块列表，每个块包含 start_time, end_time 和 text
        """
        if not raw_subtitles:
            return []

        print(f"raw_subtitles: {raw_subtitles}")

        
        if interval_seconds is None:
            interval_seconds = self.settings.app.chunk_interval_seconds

        print(f"interval_seconds: {interval_seconds}")
        chunks = []
        current_chunk_text = ""
        chunk_start_time = 0
        
        for sub in raw_subtitles:
            sub_start_time = sub.get('s', 0)
            
            print(f"sub_start_time: {sub_start_time}")
            print(f"chunk_start_time: {chunk_start_time}")
            print(f"interval_seconds: {interval_seconds}")
            if sub_start_time > chunk_start_time + interval_seconds:
                # 结束当前块
                if current_chunk_text:
                    chunks.append({
                        "start_time": chunk_start_time,
                        "end_time": chunk_start_time + interval_seconds,
                        "text": current_chunk_text.strip()
                    })
                # 开始新块
                chunk_start_time = int(sub_start_time // interval_seconds) * interval_seconds
                current_chunk_text = ""

            current_chunk_text += sub.get('content', '') + " "

        # 添加最后一个块
        if current_chunk_text:
            chunks.append({
                "start_time": chunk_start_time,
                "end_time": chunk_start_time + interval_seconds, # 简化处理，可精确计算
                "text": current_chunk_text.strip()
            })
            
        logger.info(f"原始字幕被分成了 {len(chunks)} 个时间块")
        return chunks

    def _vectorize_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        将文本块向量化（使用LangChain）
        """
        logger.info(f"开始向量化 {len(chunks)} 个文本块...")
        
    
        
        # 收集所有非空文本
        texts = []
        text_indices = []
        
        for i, chunk in enumerate(chunks):
            text = chunk['text'].strip()
            
            texts.append(text)
            text_indices.append(i)
            
        
        # 批量向量化
        if texts:
            try:
                logger.info(f"批量向量化 {len(texts)} 个文本...")
                embeddings = self.embeddings.embed_documents(texts)
                
                # 将向量分配回对应的chunk
                for embedding, chunk_idx in zip(embeddings, text_indices):
                    chunks[chunk_idx]['vector'] = embedding
                    
                logger.info("批量向量化完成")
                
            except Exception as e:
                logger.error(f"批量向量化失败: {e}，改为逐个处理")
                # 如果批量失败，尝试逐个处理
                for text, chunk_idx in zip(texts, text_indices):
                    try:
                        embedding = self.embeddings.embed_query(text)
                        chunks[chunk_idx]['vector'] = embedding
                    except Exception as e2:
                        logger.error(f"向量化单个文本失败: {e2}")
                        chunks[chunk_idx]['vector'] = np.random.rand(self.settings.milvus.dimension).tolist()
        
        logger.info("向量化完成")
        return chunks
        
    def _upsert_to_milvus(self, video_info: Dict, vectorized_chunks: List[Dict[str, Any]]):
        """
        将向量化后的数据存入Milvus Lite
        """
        video_id = video_info.get('id') or video_info.get('bvid')
        if not video_id:
            logger.error("无法从视频信息中获取 video_id")
            return False

        try:
            # 确保集合存在
            self._ensure_collection_exists()
            
            # 准备数据
            data = []
            for i, chunk in enumerate(vectorized_chunks):
                data.append({
                    "id": i + 1,  # 主键ID
                    "video_id": video_id,
                    "start_time_seconds": int(chunk['start_time']),
                    "end_time_seconds": int(chunk['end_time']),
                    "content_text": chunk['text'],
                    "vector": chunk['vector']
                })
            
            if not data:
                logger.warning("没有可存入 Milvus 的数据")
                return False

            # 插入数据到Milvus Lite
            res = self.milvus_client.insert(
                collection_name=self.collection_name,
                data=data
            )
            
            logger.info(f"成功向 Milvus 插入 {len(data)} 条数据 for video {video_id}")
            return True
                
        except Exception as e:
            logger.error(f"向 Milvus 插入数据时发生错误: {e}")
            return False
    
    def _ensure_collection_exists(self):
        """确保Milvus集合存在，如果不存在则创建"""
        try:
            if not self.milvus_client.has_collection(collection_name=self.collection_name):
                # 创建集合，使用默认配置
                self.milvus_client.create_collection(
                    collection_name=self.collection_name,
                    dimension=self.settings.milvus.dimension
                )
                logger.info(f"成功创建集合: {self.collection_name}")
            else:
                logger.info(f"集合已存在: {self.collection_name}")
                
        except Exception as e:
            logger.error(f"创建集合失败: {e}")
            raise
    

            
    def process_video_url(self, url: str, force_reprocess: bool = False):
        """
        处理单个视频URL的完整流程：获取字幕 -> 分块 -> 向量化 -> 存储
        
        Args:
            url: 视频URL
            force_reprocess: 是否强制重新处理（即使已存在）
            use_mock_data: 是否使用模拟数据（用于测试）
        """
        logger.info(f"开始处理视频: {url}")
        
        try:
            
            # 1. 获取视频信息和字幕
            video_data = self.bilibili_extractor.get_video_info(url, include_detailed_subtitles=True, should_show_timestamp=True, save_to_json=True)
            complete_info = video_data
            # print(complete_info)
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

            if not video_data or not video_data.get('detailed_subtitles'):
                logger.error(f"无法获取视频 {url} 的字幕，处理中止")
                return None
            
            # 提取字幕数组
            raw_subtitles = video_data['detailed_subtitles']['subtitles_array']
            
            # 2. 添加视频到数据库（去重）
            video_data['url'] = url  # 确保URL字段存在
            video_id, is_new = self.video_manager.add_video_if_not_exists(video_data)
            
            # 3. 检查是否需要处理yy
            if not is_new and not force_reprocess:
                video_info = self.video_manager.get_video_info(video_id)
                if video_info and video_info.get('processing_status') == 'completed':
                    logger.info(f"视频 {url} 已处理完成，跳过处理")
                    return video_id
            
            # 4. 开始处理
            if not self.video_manager.start_processing(video_id):
                logger.error(f"无法设置视频 {video_id} 处理状态")
                return None
            
            # 5. 按时间分块
            chunks = self.segment_subtitles_by_time(raw_subtitles)
            if not chunks:
                logger.warning(f"视频 {url} 没有生成有效的文本块")
                self.video_manager.fail_processing(video_id, "没有生成有效的文本块")
                return None
            
            # 6. 向量化
            vectorized_chunks = self._vectorize_chunks(chunks)
            
            # 7. 存入Milvus Lite
            success = self._upsert_to_milvus(video_data, vectorized_chunks)
            
            if success:
                # 8. 更新处理状态为完成
                self.video_manager.complete_processing(video_id, len(vectorized_chunks))
                logger.info(f"视频 {url} 处理完成，生成 {len(vectorized_chunks)} 个向量")
                return video_id
            else:
                # 处理失败
                self.video_manager.fail_processing(video_id, "向量存储失败")
                return None
                
        except Exception as e:
            logger.error(f"处理视频 {url} 时发生错误: {e}")
            # 如果video_id已创建，标记为失败
            try:
                if 'video_id' in locals():
                    self.video_manager.fail_processing(video_id, str(e))
            except:
                pass
            return None

    def search_similar_content(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        在Milvus Lite中搜索相似内容
        
        Args:
            query: 查询文本
            top_k: 返回结果数量
            
        Returns:
            相似内容列表
        """
        try:
            # 1. 将查询文本向量化
            if self.embeddings is None:
                logger.error("Embedding服务未初始化")
                return []
            
            query_embedding = self.embeddings.embed_query(query)
            
            
            # 2. 确保集合存在
            self._ensure_collection_exists()
            
            # 3. 在Milvus Lite中搜索
            results = self.milvus_client.search(
                collection_name=self.collection_name,
                data=[query_embedding],
                limit=top_k,
                output_fields=["video_id", "start_time_seconds", "end_time_seconds", "content_text"]
            )
            

            print(f"results: {results}")
            sys.exit()


            # 4. 格式化搜索结果
            formatted_results = []
            for result in results:
                for hit in result:
                    formatted_results.append({
                        'video_id': hit['entity'].get('video_id'),
                        'start_time_seconds': hit['entity'].get('start_time_seconds'),
                        'end_time_seconds': hit['entity'].get('end_time_seconds'),
                        'content_snippet': hit['entity'].get('content_text', '')[:200] + '...' if len(hit['entity'].get('content_text', '')) > 200 else hit['entity'].get('content_text', ''),
                        'relevance_score': hit['distance']
                    })
            
            logger.info(f"搜索到 {len(formatted_results)} 个相似内容")
            return formatted_results
                
        except Exception as e:
            logger.error(f"搜索相似内容时发生错误: {e}")
            return []


# 使用示例和测试
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    # 确保您已经启动了Milvus服务并配置了相关环境变量
    # 配置方法：
    # 1. 复制 env.example 为 .env: cp env.example .env
    # 2. 编辑 .env 文件，填入真实的配置值
    # 3. 加载环境变量: export $(cat .env | xargs)
    
    def test_video_processing():
        """测试视频处理功能"""
        print("=" * 50)
        print("测试视频处理功能")
        print("=" * 50)
        
        # 测试视频URL（请替换为实际的B站视频链接）
        test_url = "https://www.bilibili.com/video/BV1VYvKzmERx/?spm_id_from=333.1387.upload.video_card.click"
        
        try:
            # 初始化向量化器
            print("1. 初始化VideoVectorizer...")
            vectorizer = VideoVectorizer()
            print("✅ VideoVectorizer初始化成功")
            
            # 处理视频
            print(f"2. 开始处理视频: {test_url}")
            video_id = vectorizer.process_video_url(test_url, force_reprocess=True)
            
            if video_id:
                print(f"✅ 视频处理成功，video_id: {video_id}")
                return video_id
            else:
                print("❌ 视频处理失败")
                return None
                
        except Exception as e:
            print(f"❌ 处理失败: {e}")
            return None
    
    def test_search_functionality(video_id: str = None):
        """测试搜索功能"""
        print("\n" + "=" * 50)
        print("测试搜索功能")
        print("=" * 50)
        
        try:
            # 初始化向量化器
            print("1. 初始化VideoVectorizer...")
            vectorizer = VideoVectorizer()
            print("✅ VideoVectorizer初始化成功")
            
            # 测试搜索查询
            test_queries = [
                "中药",
                "健康",
                "养生",
                "治疗",
                "疾病"
            ]
            
            for query in test_queries:
                print(f"\n2. 搜索查询: '{query}'")
                results = vectorizer.search_similar_content(query, top_k=3)
                
                if results:
                    print(f"✅ 找到 {len(results)} 个相关结果:")
                    for i, result in enumerate(results, 1):
                        print(f"   {i}. 视频ID: {result['video_id']}")
                        print(f"      时间: {result['start_time_seconds']}s - {result['end_time_seconds']}s")
                        print(f"      相关性: {result['relevance_score']:.3f}")
                        print(f"      内容: {result['content_snippet'][:100]}...")
                        print()
                else:
                    print("❌ 没有找到相关结果")
                    
        except Exception as e:
            print(f"❌ 搜索测试失败: {e}")
    
    def test_configuration():
        """测试配置验证"""
        print("\n" + "=" * 50)
        print("测试配置验证")
        print("=" * 50)
        
        try:
            settings = get_settings()
            validation_result = settings.validate_config()
            print(f"配置验证结果: {validation_result}")
            
            # 显示关键配置信息
            print(f"- 分块间隔: {settings.app.chunk_interval_seconds}秒")
            print(f"- Embedding服务: {settings.get_embedding_config()['service']}")
            
        except Exception as e:
            print(f"❌ 配置验证失败: {e}")
    
    
    # 运行所有测试
    print("开始运行VideoVectorizer测试...")
    
    # 1. 测试配置
    test_configuration()
    
    # 2. 测试视频处理（需要真实的B站视频链接）
    print("\n注意: 视频处理测试需要真实的B站视频链接和网络连接")
    user_input = input("是否继续测试视频处理功能？(y/n): ")
    if user_input.lower() == 'y':
        video_id = test_video_processing()
        
        # 4. 测试搜索功能
        if video_id:
            test_search_functionality(video_id)
        else:
            print("跳过搜索测试，因为视频处理失败")
    else:
        print("跳过视频处理测试")
    
    print("\n" + "=" * 50)
    print("测试完成")
    print("=" * 50)
