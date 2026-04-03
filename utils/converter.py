import cv2
import os
from typing import List, Optional, Dict
import numpy as np
import subprocess
import json


def video_to_images(video_path: str, output_folder: str, every_n_frames: int = 1) -> Dict:
    """
    将视频转换为图片帧
    
    Args:
        video_path: 输入视频路径
        output_folder: 输出图片文件夹
        every_n_frames: 每隔多少帧保存一次，默认为 1（逐帧保存）
    
    Returns:
        Dict: 包含转换结果和元数据
    """
    result = {
        'success': False,
        'frame_count': 0,
        'saved_count': 0,
        'original_fps': 0,
        'original_duration': 0,
        'width': 0,
        'height': 0,
        'error': None
    }
    
    try:
        # 验证视频文件存在
        if not os.path.exists(video_path):
            result['error'] = f"Video file not found: {video_path}"
            return result
        
        # 创建输出文件夹
        os.makedirs(output_folder, exist_ok=True)
        
        # 打开视频
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            result['error'] = f"Could not open video {video_path}"
            return result
        
        # 获取视频参数
        fps = cap.get(cv2.CAP_PROP_FPS)
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        duration = total_frames / fps if fps > 0 else 0
        
        result['original_fps'] = fps
        result['original_duration'] = duration
        result['width'] = width
        result['height'] = height
        
        print(f"📹 视频信息：FPS={fps}, 总帧数={total_frames}, 分辨率={width}x{height}, 时长={duration:.2f}s")
        
        frame_count = 0
        saved_count = 0
        skipped_count = 0
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print(f"⚠️ 帧读取结束，已读取 {frame_count} 帧")
                break
            
            # 验证帧有效性
            if frame is None or frame.size == 0:
                print(f"⚠️ 第 {frame_count} 帧为空，跳过")
                skipped_count += 1
                frame_count += 1
                continue
            
            # 每隔 every_n_frames 帧保存一次
            if (frame_count + 1) % every_n_frames == 0:
                # 生成文件名，使用 zfill 确保文件名排序正确
                filename = f"frame_{saved_count:05d}.jpg"
                filepath = os.path.join(output_folder, filename)
                
                # 保存图片 - 使用更高的 JPEG 质量
                success = cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, 95])
                if not success:
                    print(f"Error: Could not save frame {frame_count} to {filepath}")
                else:
                    saved_count += 1
                    if saved_count % 100 == 0:
                        print(f"📊 已保存 {saved_count} 帧...")
            
            frame_count += 1
        
        cap.release()
        
        # 保存元数据文件
        metadata = {
            'original_fps': fps,
            'original_duration': duration,
            'total_frames': total_frames,
            'extracted_frames': saved_count,
            'every_n_frames': every_n_frames,
            'width': width,
            'height': height,
            'resulting_fps': fps,  # 建议合成时使用的 FPS
            'resulting_duration': saved_count / fps if fps > 0 else 0  # 合成后的预期时长
        }
        
        metadata_path = os.path.join(output_folder, 'metadata.json')
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        print(f"✅ 元数据已保存到：{metadata_path}")
        
        # 验证输出
        actual_files = len([f for f in os.listdir(output_folder) if f.lower().endswith(('.jpg', '.png'))])
        
        print(f"✅ 转换完成！")
        print(f"📊 统计：读取 {frame_count} 帧，保存 {saved_count} 帧，跳过 {skipped_count} 帧")
        print(f"📁 输出文件：{actual_files} 个")
        print(f"⏱️ 原视频时长：{duration:.2f}s, 预期合成时长：{metadata['resulting_duration']:.2f}s")
        
        result['success'] = True
        result['frame_count'] = frame_count
        result['saved_count'] = saved_count
        result['metadata'] = metadata
        
        return result
    except Exception as e:
        print(f"❌ Error during video to images conversion: {e}")
        import traceback
        traceback.print_exc()
        result['error'] = str(e)
        return result


def video_to_images_ffmpeg(video_path: str, output_folder: str, every_n_frames: int = 1) -> Dict:
    """
    使用 ffmpeg 将视频转换为图片帧（更可靠，适合复杂编码视频）
    
    Args:
        video_path: 输入视频路径
        output_folder: 输出图片文件夹
        every_n_frames: 每隔多少帧保存一次，默认为 1（逐帧保存）
    
    Returns:
        Dict: 包含转换结果和元数据
    """
    result = {
        'success': False,
        'frame_count': 0,
        'saved_count': 0,
        'original_fps': 0,
        'original_duration': 0,
        'error': None
    }
    
    try:
        if not check_ffmpeg():
            print("⚠️ ffmpeg 未安装，使用 OpenCV 方法")
            return video_to_images(video_path, output_folder, every_n_frames)
        
        # 获取视频信息
        probe_cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-print_format', 'json',
            '-show_format',
            '-show_streams',
            video_path
        ]
        
        probe_result = subprocess.run(probe_cmd, capture_output=True, text=True)
        video_info = json.loads(probe_result.stdout)
        
        # 提取视频流信息
        video_stream = None
        for stream in video_info.get('streams', []):
            if stream.get('codec_type') == 'video':
                video_stream = stream
                break
        
        if not video_stream:
            result['error'] = "未找到视频流"
            return result
        
        fps = eval(video_stream.get('r_frame_rate', '30/1'))
        duration = float(video_info.get('format', {}).get('duration', 0))
        width = video_stream.get('width', 0)
        height = video_stream.get('height', 0)
        total_frames = int(duration * fps)
        
        result['original_fps'] = fps
        result['original_duration'] = duration
        result['width'] = width
        result['height'] = height
        
        # 创建输出文件夹
        os.makedirs(output_folder, exist_ok=True)
        
        # 构建 ffmpeg 命令
        output_pattern = os.path.join(output_folder, "frame_%05d.jpg")
        
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vf', f"select=not(mod(n\\,{every_n_frames}))",
            '-vsync', 'vfr',
            '-q:v', '2',
            output_pattern
        ]
        
        print(f"🎬 使用 ffmpeg 提取帧：{' '.join(cmd)}")
        
        ffmpeg_result = subprocess.run(cmd, capture_output=True, text=True)
        
        if ffmpeg_result.returncode == 0:
            # 统计输出的图片数量
            image_files = [f for f in os.listdir(output_folder) if f.lower().endswith(('.jpg', '.png'))]
            saved_count = len(image_files)
            
            # 保存元数据
            metadata = {
                'original_fps': fps,
                'original_duration': duration,
                'total_frames': total_frames,
                'extracted_frames': saved_count,
                'every_n_frames': every_n_frames,
                'width': width,
                'height': height,
                'resulting_fps': fps,
                'resulting_duration': saved_count / fps if fps > 0 else 0
            }
            
            metadata_path = os.path.join(output_folder, 'metadata.json')
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            print(f"✅ ffmpeg 提取成功！共生成 {saved_count} 张图片")
            print(f"⏱️ 原视频时长：{duration:.2f}s, 预期合成时长：{metadata['resulting_duration']:.2f}s")
            
            result['success'] = True
            result['saved_count'] = saved_count
            result['metadata'] = metadata
            
            return result
        else:
            print(f"❌ ffmpeg 提取失败：{ffmpeg_result.stderr}")
            result['error'] = ffmpeg_result.stderr
            # 回退到 OpenCV 方法
            return video_to_images(video_path, output_folder, every_n_frames)
    except Exception as e:
        print(f"❌ Error during ffmpeg conversion: {e}")
        result['error'] = str(e)
        # 回退到 OpenCV 方法
        return video_to_images(video_path, output_folder, every_n_frames)


def extract_audio(video_path: str, output_audio_path: str) -> bool:
    """
    从视频中提取音频
    
    Args:
        video_path: 输入视频路径
        output_audio_path: 输出音频文件路径
    
    Returns:
        bool: 提取是否成功
    """
    try:
        if not check_ffmpeg():
            print("⚠️ ffmpeg 未安装，无法提取音频")
            return False
        
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vn',
            '-acodec', 'libmp3lame',
            '-ab', '192k',
            '-y',
            output_audio_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ 音频提取成功：{output_audio_path}")
            return True
        else:
            print(f"❌ 音频提取失败：{result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error during audio extraction: {e}")
        return False


def extract_audio_segment(audio_path: str, output_path: str, duration: float) -> bool:
    """
    截取音频到指定时长
    
    Args:
        audio_path: 输入音频路径
        output_path: 输出音频路径
        duration: 目标时长（秒）
    
    Returns:
        bool: 是否成功
    """
    try:
        if not check_ffmpeg():
            return False
        
        cmd = [
            'ffmpeg',
            '-i', audio_path,
            '-t', str(duration),
            '-c', 'copy',
            '-y',
            output_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        if result.returncode == 0:
            print(f"✅ 音频截取成功：{output_path}, 时长={duration:.2f}s")
            return True
        else:
            print(f"❌ 音频截取失败：{result.stderr}")
            return False
    except Exception as e:
        print(f"❌ Error during audio segment extraction: {e}")
        return False


def images_to_video(
    image_folder: str, 
    output_video_path: str, 
    fps: Optional[float] = None,
    audio_path: Optional[str] = None,
    audio_loop: bool = False,
    target_duration: Optional[float] = None
) -> bool:
    """
    将图片帧转换为视频，可选添加音频
    
    Args:
        image_folder: 包含图片帧的文件夹路径
        output_video_path: 输出视频路径
        fps: 输出视频的帧率（如为 None，则尝试从 metadata.json 读取）
        audio_path: 可选的音频文件路径
        audio_loop: 是否循环音频
        target_duration: 目标视频时长（用于调整音频）
    
    Returns:
        bool: 转换是否成功
    """
    try:
        # 验证文件夹存在
        if not os.path.exists(image_folder):
            print(f"Error: Image folder not found: {image_folder}")
            return False
        
        # 尝试读取元数据
        metadata_path = os.path.join(image_folder, 'metadata.json')
        metadata = None
        if os.path.exists(metadata_path):
            with open(metadata_path, 'r', encoding='utf-8') as f:
                metadata = json.load(f)
            print(f"📋 读取到元数据：FPS={metadata.get('original_fps')}, 预期时长={metadata.get('resulting_duration')}s")
        
        # 如果没有指定 FPS，使用元数据中的 FPS
        if fps is None:
            if metadata and 'original_fps' in metadata:
                fps = metadata['original_fps']
                print(f"📊 使用元数据中的 FPS: {fps}")
            else:
                fps = 30.0
                print(f"⚠️ 未找到元数据，使用默认 FPS: {fps}")
        
        # 获取文件夹中的所有图片文件（排除 metadata.json）
        image_files = []
        for file in os.listdir(image_folder):
            if file.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff')):
                image_files.append(file)
        
        # 按名称排序以确保正确的顺序
        image_files.sort()
        
        print(f"📁 找到 {len(image_files)} 张图片文件")
        
        if len(image_files) == 0:
            print("❌ No images found in the specified folder")
            return False
        
        # 计算实际视频时长
        actual_duration = len(image_files) / fps
        print(f"⏱️ 预计视频时长：{actual_duration:.2f}s")
        
        # 读取第一张图片以获取尺寸
        first_img_path = os.path.join(image_folder, image_files[0])
        print(f"🔍 尝试读取第一张图片：{first_img_path}")
        
        frame = cv2.imread(first_img_path)
        if frame is None:
            print(f"❌ Could not read first image: {first_img_path}")
            return False
        
        height, width, layers = frame.shape
        size = (width, height)
        print(f"📐 图片尺寸：{width}x{height}")
        
        # 创建临时视频文件（无音频）
        temp_video_path = output_video_path.replace('.mp4', '_temp.mp4')
        
        # 使用 ffmpeg 创建视频（更可靠）
        if check_ffmpeg():
            print(f"🎬 使用 ffmpeg 创建视频...")
            
            # 创建图片列表文件
            list_file = os.path.join(image_folder, 'images_list.txt')
            with open(list_file, 'w', encoding='utf-8') as f:
                for img_file in image_files:
                    img_path = os.path.join(image_folder, img_file)
                    # 转义路径中的特殊字符
                    img_path_escaped = img_path.replace("'", "'\\''")
                    f.write(f"file '{img_path_escaped}'\n")
                    f.write(f"duration {1/fps}\n")
            
            # 使用 concat demuxer 创建视频
            cmd = [
                'ffmpeg',
                '-y',
                '-f', 'concat',
                '-safe', '0',
                '-i', list_file,
                '-vsync', 'vfr',
                '-pix_fmt', 'yuv420p',
                temp_video_path
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            # 清理列表文件
            if os.path.exists(list_file):
                os.remove(list_file)
            
            if result.returncode != 0:
                print(f"⚠️ ffmpeg concat 失败，回退到 OpenCV 方法")
                # 回退到 OpenCV 方法
                return _images_to_video_opencv(
                    image_folder, image_files, temp_video_path, fps, size
                )
        else:
            # 使用 OpenCV 方法
            if not _images_to_video_opencv(
                image_folder, image_files, temp_video_path, fps, size
            ):
                return False
        
        # 处理音频
        final_audio_path = audio_path
        if audio_path and os.path.exists(audio_path):
            print(f"🎵 正在处理音频...")
            
            # 如果指定了目标时长，截取音频
            if target_duration:
                trimmed_audio = os.path.join(tempfile.gettempdir(), f"trimmed_audio_{os.getpid()}.mp3")
                if extract_audio_segment(audio_path, trimmed_audio, target_duration):
                    final_audio_path = trimmed_audio
                    print(f"✂️ 音频已截取到 {target_duration:.2f}s")
            elif actual_duration < get_audio_duration(audio_path):
                # 如果音频比视频长，截取音频
                trimmed_audio = os.path.join(tempfile.gettempdir(), f"trimmed_audio_{os.getpid()}.mp3")
                if extract_audio_segment(audio_path, trimmed_audio, actual_duration):
                    final_audio_path = trimmed_audio
                    print(f"✂️ 音频已截取到视频时长 {actual_duration:.2f}s")
            
            # 合并音视频
            if check_ffmpeg():
                if audio_loop and actual_duration > get_audio_duration(audio_path):
                    # 循环音频
                    cmd = [
                        'ffmpeg',
                        '-i', temp_video_path,
                        '-stream_loop', '-1',
                        '-i', final_audio_path,
                        '-t', str(actual_duration),
                        '-c:v', 'copy',
                        '-c:a', 'aac',
                        '-shortest',
                        '-y',
                        output_video_path
                    ]
                else:
                    # 不循环
                    cmd = [
                        'ffmpeg',
                        '-i', temp_video_path,
                        '-i', final_audio_path,
                        '-c:v', 'copy',
                        '-c:a', 'aac',
                        '-shortest',
                        '-y',
                        output_video_path
                    ]
                
                result = subprocess.run(cmd, capture_output=True, text=True)
                
                if os.path.exists(temp_video_path):
                    os.remove(temp_video_path)
                if final_audio_path != audio_path and os.path.exists(final_audio_path):
                    os.remove(final_audio_path)
                
                if result.returncode == 0:
                    print(f"✅ 音视频合并成功")
                else:
                    print(f"⚠️ 音视频合并失败：{result.stderr}")
                    if os.path.exists(temp_video_path):
                        os.rename(temp_video_path, output_video_path)
            else:
                print("⚠️ ffmpeg 未安装，无法添加音频")
                if os.path.exists(temp_video_path):
                    os.rename(temp_video_path, output_video_path)
        else:
            # 没有音频，直接重命名
            if os.path.exists(temp_video_path):
                os.rename(temp_video_path, output_video_path)
        
        # 验证输出视频
        if os.path.exists(output_video_path):
            video_size = os.path.getsize(output_video_path)
            print(f"✅ Successfully created video: {output_video_path}")
            print(f"📦 视频文件大小：{video_size} bytes")
            return True
        else:
            print(f"❌ 视频文件创建失败：{output_video_path}")
            return False
    except Exception as e:
        print(f"❌ Error during images to video conversion: {e}")
        import traceback
        traceback.print_exc()
        return False


def _images_to_video_opencv(
    image_folder: str, 
    image_files: List[str], 
    output_path: str, 
    fps: float, 
    size: tuple
) -> bool:
    """使用 OpenCV 创建视频（内部方法）"""
    try:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(output_path, fourcc, fps, size)
        
        if not out.isOpened():
            print(f"❌ 无法创建视频写入器：{output_path}")
            return False
        
        success_count = 0
        skip_count = 0
        
        for image_file in image_files:
            img_path = os.path.join(image_folder, image_file)
            img = cv2.imread(img_path)
            
            if img is None:
                print(f"⚠️ Warning: Could not read image {img_path}, skipping...")
                skip_count += 1
                continue
            
            if img.shape[0] != size[1] or img.shape[1] != size[0]:
                img = cv2.resize(img, size)
            
            out.write(img)
            success_count += 1
        
        out.release()
        print(f"📊 OpenCV 写入完成：成功 {success_count} 帧，跳过 {skip_count} 帧")
        return True
    except Exception as e:
        print(f"❌ OpenCV 写入失败：{e}")
        return False


def get_audio_duration(audio_path: str) -> float:
    """获取音频时长（秒）"""
    try:
        if not check_ffmpeg():
            return 0
        
        cmd = [
            'ffprobe',
            '-v', 'quiet',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1',
            audio_path
        ]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode == 0:
            return float(result.stdout.strip())
        return 0
    except Exception:
        return 0


def check_ffmpeg() -> bool:
    """检查 ffmpeg 是否已安装"""
    try:
        result = subprocess.run(['ffmpeg', '-version'], capture_output=True, text=True)
        return result.returncode == 0
    except Exception:
        return False


def validate_images(folder_path: str) -> tuple:
    """验证文件夹中的所有图片是否可读"""
    try:
        if not os.path.exists(folder_path):
            return False, f"文件夹不存在：{folder_path}"
        
        image_files = [f for f in os.listdir(folder_path) 
                      if f.lower().endswith(('.png', '.jpg', '.jpeg', '.bmp', '.tiff'))]
        
        if len(image_files) == 0:
            return False, "未找到图片文件"
        
        invalid_files = []
        for img_file in image_files:
            img_path = os.path.join(folder_path, img_file)
            img = cv2.imread(img_path)
            if img is None:
                invalid_files.append(img_file)
        
        if invalid_files:
            return False, f"以下图片无法读取：{', '.join(invalid_files[:5])}"
        
        return True, f"验证通过，共 {len(image_files)} 张图片"
    except Exception as e:
        return False, f"验证出错：{str(e)}"