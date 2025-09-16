#!/usr/bin/env python3
"""
转换音频文件格式并测试转录
"""

import os
import sys
import logging
from pathlib import Path

def convert_audio_format():
    """转换音频格式为WAV"""
    try:
        from pydub import AudioSegment
        
        # 输入和输出文件路径
        input_file = "/root/project/video-retrieval/data/audio/重磅！百姓榨不出油了，新的问题开始暴露，9月经济即将大变化！！.m4a"
        output_file = "/root/project/video-retrieval/data/audio/bilibili_audio_converted.wav"
        
        print(f"🔄 正在转换音频格式...")
        print(f"📁 输入: {os.path.basename(input_file)}")
        print(f"📁 输出: {os.path.basename(output_file)}")
        
        # 加载m4a文件
        audio = AudioSegment.from_file(input_file, format="m4a")
        
        print(f"📊 原始音频信息:")
        print(f"   时长: {len(audio) / 1000:.1f}秒")
        print(f"   采样率: {audio.frame_rate}Hz")
        print(f"   声道数: {audio.channels}")
        print(f"   位深度: {audio.sample_width * 8}bit")
        
        # 转换为16kHz单声道WAV (语音识别标准格式)
        audio_converted = audio.set_frame_rate(16000).set_channels(1)
        
        # 导出为WAV格式
        audio_converted.export(output_file, format="wav")
        
        converted_size = os.path.getsize(output_file)
        print(f"\n✅ 转换完成!")
        print(f"📊 转换后音频信息:")
        print(f"   格式: WAV (PCM)")
        print(f"   采样率: 16000Hz")
        print(f"   声道数: 1 (单声道)")
        print(f"   文件大小: {converted_size / 1024 / 1024:.1f}MB")
        
        return output_file
        
    except ImportError:
        print("❌ 需要安装pydub: pip install pydub")
        return None
    except Exception as e:
        print(f"❌ 音频转换失败: {e}")
        return None

def test_converted_audio():
    """测试转换后的音频文件"""
    
    # 首先转换音频
    converted_file = convert_audio_format()
    if not converted_file:
        return
    
    # 添加src路径到sys.path
    sys.path.append(str(Path(__file__).parent / "src"))
    
    from src.core.config import set_api_key
    from src.pipeline.transcription import DashScopeTranscriptionService, save_transcription_result
    
    # 设置日志
    logging.basicConfig(level=logging.INFO)
    
    # 设置API密钥
    api_key = 'sk-b2fcba0f7fd046b8975eb3e0f402f538'
    set_api_key(api_key)
    
    print(f"\n🎙️ 开始测试转换后的音频文件转录...")
    
    try:
        # 上传转换后的文件到tmpfiles.org
        import requests
        
        print("📤 正在上传转换后的WAV文件...")
        filename = os.path.basename(converted_file)
        with open(converted_file, 'rb') as f:
            response = requests.post(
                'https://tmpfiles.org/api/v1/upload',
                files={'file': (filename, f)},
                timeout=120
            )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('status') == 'success':
                upload_url = result['data']['url']
                file_url = upload_url.replace('tmpfiles.org/', 'tmpfiles.org/dl/')
                print(f"✅ WAV文件上传成功: {file_url}")
            else:
                print(f"❌ 上传失败: {result}")
                return
        else:
            print(f"❌ 上传失败: {response.status_code}")
            return
        
        # 创建转录服务
        service = DashScopeTranscriptionService(api_key)
        
        print(f"\n📡 使用转换后的WAV文件进行转录...")
        
        # 直接调用转录API
        from http import HTTPStatus
        
        print("🚀 提交转录任务...")
        task_response = service.Transcription.async_call(
            model='paraformer-v2',
            file_urls=[file_url],
            language_hints=['zh', 'en']
        )
        
        if task_response.status_code != HTTPStatus.OK:
            print(f"❌ 转录任务提交失败: {task_response}")
            return
        
        task_id = task_response.output.task_id
        print(f"✅ 转录任务已提交，任务ID: {task_id}")
        print("⏳ 等待转录完成...")
        
        # 等待转录完成
        transcribe_response = service.Transcription.wait(task=task_id)
        
        if transcribe_response.status_code != HTTPStatus.OK:
            print(f"❌ 转录失败: {transcribe_response}")
            print(f"📄 详细错误信息: {transcribe_response.output}")
            return
        
        print(f"📄 转录原始返回: {transcribe_response.output}")
        print("📄 转录完成，解析结果...")
        
        # 解析转录结果
        result = service._parse_transcription_result(
            transcribe_response.output, 
            converted_file
        )
        
        if result:
            print(f"\n🎉 真实B站音频转录成功!")
            print(f"📝 转录文本: {result.text[:300]}{'...' if len(result.text) > 300 else ''}")
            print(f"⏱️  音频时长: {result.duration_ms}ms ({result.duration_ms/1000/60:.1f}分钟)")
            print(f"🔤 单词数量: {len(result.words)}")
            
            # 保存结果
            output_file = "final_bilibili_transcription.json"
            save_transcription_result(result, output_file)
            print(f"💾 结果已保存到: {output_file}")
            
            # 显示前20个单词的时间戳
            print(f"\n🕐 前20个单词的时间戳:")
            for i, word in enumerate(result.words[:20]):
                start_sec = word['start_time'] / 1000
                end_sec = word['end_time'] / 1000
                print(f"   {i+1:2d}. '{word['text']}' ({start_sec:.1f}s - {end_sec:.1f}s)")
            
            if len(result.words) > 20:
                print(f"\n... (还有 {len(result.words) - 20} 个单词)")
            
            # 统计信息
            total_seconds = result.duration_ms / 1000
            words_per_minute = len(result.words) / (total_seconds / 60) if total_seconds > 0 else 0
            print(f"\n📊 统计信息:")
            print(f"   总时长: {total_seconds/60:.1f}分钟")
            print(f"   总字符: {len(result.text)}")
            print(f"   单词数: {len(result.words)}")
            print(f"   语速: {words_per_minute:.1f}词/分钟")
            
            print(f"\n🎯 转录成功！您的14.5MB B站音频文件已成功转录为带时间戳的文本！")
                
        else:
            print("❌ 转录结果解析失败")
            
    except Exception as e:
        print(f"❌ 转录过程中发生错误: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_converted_audio()
