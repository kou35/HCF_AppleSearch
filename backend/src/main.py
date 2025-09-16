import typer
from fastapi import FastAPI
from typing_extensions import Annotated
import logging
from pathlib import Path

from .api.download import router as download_router
from .api.transcription import router as transcription_router
from .api.config import router as config_router

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

# --- FastAPI App ---
# 预留FastAPI应用实例，后续开发API时会用到
# This is the placeholder for the FastAPI application instance, which will be used for API development later.
app = FastAPI(
    title="Video Retrieval API",
    description="B站视频检索系统API",
    version="1.0.0"
)

# 包含API路由
app.include_router(download_router)
app.include_router(transcription_router)
app.include_router(config_router)

@app.get("/")
def read_root():
    return {"message": "Video Retrieval API is running."}

# --- CLI App ---
# 使用typer创建命令行应用
# Create a command-line application using typer.
cli = typer.Typer()

@cli.command()
def process_video(
    video_url: Annotated[str, typer.Argument(help="The URL of the Bilibili video to process.")]
):
    """
    Downloads, transcribes, and indexes a single video from Bilibili.
    """
    from .pipeline.bilibili_downloader import BilibiliDownloader, is_bilibili_url
    
    print(f"🚀 Starting to process video: {video_url}")
    
    # 验证是否为B站链接
    if not is_bilibili_url(video_url):
        print("❌ 错误: 仅支持B站视频链接")
        return
    
    # 1. 下载视频音频
    print("📥 正在下载音频...")
    downloader = BilibiliDownloader()
    
    # 先获取视频信息
    info = downloader.get_video_info(video_url)
    if info:
        print(f"📹 视频标题: {info['title']}")
        print(f"⏱️  视频时长: {info['duration']}秒")
        print(f"👤 上传者: {info['uploader']}")
    
    # 下载音频
    result = downloader.download_audio(video_url)
    if result and result.get('success'):
        print(f"✅ 音频下载成功: {result['audio_file']}")
        print(f"📁 文件大小: {result['file_size']} bytes")
        
        # 2. 调用转录服务进行转录
        print("🎙️  正在转录音频...")
        from .pipeline.transcription import TranscriptionManager, save_transcription_result
        
        transcription_manager = TranscriptionManager()
        transcription_result = transcription_manager.transcribe(result['audio_file'])
        
        if transcription_result:
            print(f"✅ 转录成功: {len(transcription_result.text)}字符")
            print(f"📝 转录文本预览: {transcription_result.text[:100]}...")
            
            # 保存转录结果
            transcript_file = str(Path(result['audio_file']).with_suffix('.json'))
            save_transcription_result(transcription_result, transcript_file)
            print(f"💾 转录结果已保存: {transcript_file}")
        else:
            print("❌ 转录失败")
        
        # TODO: 3. 调用 pipeline 模块进行文本分块、向量化并存入Milvus (Call the pipeline module to chunk, vectorize, and store in Milvus)
        print("📊 向量化和索引尚未实现...")
        
        print("✅ 视频处理完成（已实现下载和转录）")
    else:
        print("❌ 音频下载失败，请检查链接是否有效")

@cli.command()
def search(
    query: Annotated[str, typer.Argument(help="The search query text.")]
):
    """
    Searches for a query in the indexed videos.
    """
    print(f"🔍 Searching for: '{query}'")
    # TODO: 1. 调用 retrieval 模块进行搜索 (Call the retrieval module to perform the search)
    # TODO: 2. 格式化并打印搜索结果 (Format and print the search results)
    print("✅ Search (mock) finished.")


if __name__ == "__main__":
    cli()
