import streamlit as st
import os
import tempfile
from PIL import Image
import cv2
import numpy as np
from utils.converter import video_to_images, images_to_video, extract_audio
import zipfile
import shutil


def main():
    # 设置页面配置
    st.set_page_config(
        page_title="视频图片转换工具",
        page_icon="🎬",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # 🎨 现代化 CSS 样式
    st.markdown("""
    <style>
        /* 全局样式 */
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');
        
        * {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }
        
        /* 主标题样式 */
        .main-header {
            font-size: 2.5rem;
            font-weight: 700;
            text-align: center;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.5rem;
            letter-spacing: -0.5px;
        }
        
        /* 副标题样式 */
        .sub-header {
            font-size: 1.1rem;
            color: #6b7280;
            text-align: center;
            margin-bottom: 2rem;
            font-weight: 400;
        }
        
        /* 功能卡片 */
        .feature-card {
            background: linear-gradient(145deg, #ffffff 0%, #f7fafc 100%);
            border-radius: 16px;
            padding: 24px 20px;
            margin-bottom: 16px;
            box-shadow: 0 4px 20px rgba(0, 0, 0, 0.08);
            border: 1px solid rgba(0, 0, 0, 0.05);
            transition: all 0.3s ease;
            height: 100%;
        }
        
        .feature-card:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 30px rgba(102, 126, 234, 0.2);
            border-color: rgba(102, 126, 234, 0.3);
        }
        
        .feature-card h4 {
            font-size: 1.2rem;
            font-weight: 600;
            color: #1a202c;
            margin-bottom: 10px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        .feature-card p {
            color: #718096;
            font-size: 0.9rem;
            line-height: 1.6;
            margin: 0;
        }
        
        /* 主内容卡片 */
        .main-card {
            background: #ffffff;
            border-radius: 20px;
            padding: 28px;
            box-shadow: 0 8px 40px rgba(0, 0, 0, 0.06);
            border: 1px solid rgba(0, 0, 0, 0.05);
            margin-bottom: 24px;
        }
        
        /* 侧边栏样式 */
        .stSidebar {
            background: linear-gradient(180deg, #f8fafc 0%, #edf2f7 100%);
            border-right: 1px solid rgba(0, 0, 0, 0.08);
        }
        
        .sidebar-section {
            background: #ffffff;
            border-radius: 12px;
            padding: 18px;
            margin-bottom: 14px;
            box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
            border: 1px solid rgba(0, 0, 0, 0.03);
        }
        
        .sidebar-title {
            font-size: 1rem;
            font-weight: 600;
            color: #2d3748;
            margin-bottom: 14px;
            display: flex;
            align-items: center;
            gap: 8px;
        }
        
        /* 按钮样式 */
        .stButton > button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
            color: white !important;
            border: none !important;
            border-radius: 10px !important;
            padding: 12px 28px !important;
            font-weight: 600 !important;
            font-size: 0.95rem !important;
            transition: all 0.3s ease !important;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3) !important;
        }
        
        .stButton > button:hover {
            transform: translateY(-2px) !important;
            box-shadow: 0 6px 25px rgba(102, 126, 234, 0.4) !important;
        }
        
        /* 图片预览卡片 */
        .image-preview-card {
            background: #ffffff;
            border-radius: 12px;
            padding: 12px;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
            transition: all 0.3s ease;
            border: 1px solid #e2e8f0;
            margin-bottom: 12px;
        }
        
        .image-preview-card:hover {
            transform: scale(1.03);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.15);
            border-color: rgba(102, 126, 234, 0.3);
        }
        
        .image-caption {
            font-size: 0.8rem;
            color: #6b7280;
            text-align: center;
            margin-top: 10px;
            font-weight: 500;
        }
        
        /* 成功/错误提示样式 */
        .success-box {
            background: linear-gradient(135deg, #d4edda 0%, #c3e6cb 100%);
            border: 1px solid #c3e6cb;
            border-radius: 12px;
            padding: 18px 22px;
            margin: 18px 0;
            color: #155724;
            font-weight: 500;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        .error-box {
            background: linear-gradient(135deg, #f8d7da 0%, #f5c6cb 100%);
            border: 1px solid #f5c6cb;
            border-radius: 12px;
            padding: 18px 22px;
            margin: 18px 0;
            color: #721c24;
            font-weight: 500;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        /* 下载按钮区域 */
        .download-section {
            background: linear-gradient(145deg, #f0f4ff 0%, #e8edff 100%);
            border-radius: 16px;
            padding: 24px;
            margin: 20px 0;
            border: 1px solid rgba(102, 126, 234, 0.2);
        }
        
        .download-title {
            font-size: 1.1rem;
            font-weight: 600;
            color: #2d3748;
            margin-bottom: 18px;
            display: flex;
            align-items: center;
            gap: 10px;
        }
        
        /* 分割线 */
        .divider {
            height: 1px;
            background: linear-gradient(90deg, transparent 0%, #e2e8f0 50%, transparent 100%);
            margin: 28px 0;
        }
        
        /* 底部信息 */
        .footer {
            text-align: center;
            padding: 28px 20px;
            color: #a0aec0;
            font-size: 0.85rem;
            background: linear-gradient(180deg, transparent 0%, #f8fafc 100%);
            border-radius: 16px;
            margin-top: 32px;
            border: 1px solid rgba(0, 0, 0, 0.03);
        }
        
        /* 统计信息卡片 */
        .stats-card {
            display: inline-flex;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 12px 22px;
            border-radius: 10px;
            margin: 12px 6px 12px 0;
            font-weight: 600;
            font-size: 0.9rem;
            box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3);
        }
        
        /* 上传区域样式 */
        .upload-area {
            background: linear-gradient(145deg, #f8fafc 0%, #f1f5f9 100%);
            border: 2px dashed #cbd5e0;
            border-radius: 16px;
            padding: 32px;
            text-align: center;
            margin: 18px 0;
            transition: all 0.3s ease;
        }
        
        .upload-area:hover {
            border-color: #667eea;
            background: linear-gradient(145deg, #f0f4ff 0%, #e8edff 100%);
        }
        
        /* 视频预览容器 - 限制尺寸 */
        .video-container {
            max-width: 720px;
            margin: 20px auto;
            border-radius: 16px;
            overflow: hidden;
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.12);
            border: 1px solid rgba(0, 0, 0, 0.08);
            background: #000;
        }
        
        /* 图片预览容器 - 限制尺寸 */
        .image-grid-container {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
            gap: 16px;
            margin: 20px 0;
            padding: 20px;
            background: #f8fafc;
            border-radius: 16px;
            border: 1px solid #e2e8f0;
        }
        
        .image-grid-item {
            background: #ffffff;
            border-radius: 12px;
            overflow: hidden;
            box-shadow: 0 4px 15px rgba(0, 0, 0, 0.08);
            transition: all 0.3s ease;
            border: 1px solid #e2e8f0;
        }
        
        .image-grid-item:hover {
            transform: translateY(-4px);
            box-shadow: 0 8px 25px rgba(102, 126, 234, 0.15);
        }
        
        .image-grid-item img {
            width: 100%;
            height: 160px;
            object-fit: cover;
            display: block;
        }
        
        .image-grid-caption {
            padding: 12px;
            text-align: center;
            font-size: 0.8rem;
            color: #6b7280;
            font-weight: 500;
            background: #f8fafc;
            border-top: 1px solid #e2e8f0;
        }
        
        /* 标题区域样式 */
        .section-header {
            display: flex;
            align-items: center;
            gap: 14px;
            margin-bottom: 20px;
            padding-bottom: 14px;
            border-bottom: 2px solid #f0f4ff;
        }
        
        .section-header-icon {
            font-size: 2rem;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        .section-header h2 {
            margin: 0;
            color: #1a202c;
            font-size: 1.6rem;
            font-weight: 600;
        }
        
        .section-header p {
            margin: 4px 0 0 0;
            color: #718096;
            font-size: 0.9rem;
        }
        
        /* 隐藏 Streamlit 默认菜单 */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        
        /* 响应式调整 */
        @media (max-width: 768px) {
            .main-header { font-size: 1.8rem; }
            .main-card { padding: 18px; }
            .feature-card { padding: 18px 14px; }
            .image-grid-container { 
                grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); 
                gap: 12px;
            }
            .image-grid-item img { height: 120px; }
            .video-container { max-width: 100%; }
        }
    </style>
    """, unsafe_allow_html=True)

    # 主标题
    st.markdown('<div class="main-header">🎬 视频图片转换工具</div>', unsafe_allow_html=True)
    
    # 功能说明
    st.markdown('<div class="sub-header">专业级视频与图片帧互转解决方案</div>', unsafe_allow_html=True)
    
    # 介绍卡片
    with st.container():
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            st.markdown("""
            <div class="feature-card">
                <h4>🎥 视频转图片</h4>
                <p>高精度视频帧提取，支持自定义抽取频率，保留原始画质</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div class="feature-card">
                <h4>🖼️ 图片转视频</h4>
                <p>智能图片序列合成，支持自定义帧率与音频添加</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="feature-card">
                <h4>🔊 音频处理</h4>
                <p>支持音频提取与添加，完整保留或自定义音轨</p>
            </div>
            """, unsafe_allow_html=True)
    
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    
    # 侧边栏
    st.sidebar.markdown("""
    <div style="padding: 16px 10px;">
        <h3 style="color: #2d3748; margin-bottom: 6px; font-size: 1.1rem;">⚙️ 转换设置</h3>
        <p style="color: #718096; font-size: 0.85rem;">配置您的转换参数</p>
    </div>
    """, unsafe_allow_html=True)
    
    # 选择转换模式
    mode = st.sidebar.radio(
        "选择转换模式:",
        ("视频转图片 🎥 → 🖼️", "图片转视频 🖼️ → 🎥"),
        label_visibility="collapsed"
    )
    
    # 主内容区域
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    
    if mode == "视频转图片 🎥 → 🖼️":
        # 标题区域
        st.markdown("""
        <div class="section-header">
            <span class="section-header-icon">🎥</span>
            <div>
                <h2>视频转图片</h2>
                <p>上传视频文件，将其转换为高质量图片帧序列</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 上传区域
        st.markdown('<div class="upload-area">', unsafe_allow_html=True)
        
        # 视频上传
        uploaded_video = st.file_uploader(
            "📁 选择视频文件", 
            type=['mp4', 'avi', 'mov', 'mkv', 'wmv', 'flv', 'webm'],
            help="支持 MP4, AVI, MOV, MKV, WMV, FLV, WebM 格式",
            label_visibility="collapsed"
        )
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        if uploaded_video is not None:
            # 视频信息卡片
            col_info1, col_info2, col_info3 = st.columns(3)
            with col_info1:
                st.markdown(f"""
                <div class="stats-card" style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);">
                    📹 {uploaded_video.name[:20]}{'...' if len(uploaded_video.name) > 20 else ''}
                </div>
                """, unsafe_allow_html=True)
            with col_info2:
                st.markdown(f"""
                <div class="stats-card" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);">
                    📦 {round(uploaded_video.size / 1024 / 1024, 2)} MB
                </div>
                """, unsafe_allow_html=True)
            with col_info3:
                st.markdown(f"""
                <div class="stats-card" style="background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);">
                    🎬 {uploaded_video.name.split('.')[-1].upper()}
                </div>
                """, unsafe_allow_html=True)
            
            # 显示视频预览 - 限制尺寸
            st.markdown('<div class="video-container">', unsafe_allow_html=True)
            st.video(uploaded_video)
            st.markdown('</div>', unsafe_allow_html=True)
            
            # 侧边栏设置
            st.sidebar.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
            st.sidebar.markdown('<div class="sidebar-title">📊 提取设置</div>', unsafe_allow_html=True)
            
            # 选择每 N 帧保存一次
            every_n_frames = st.sidebar.slider(
                "帧提取间隔", 
                min_value=1, 
                max_value=60, 
                value=1,
                help="设置为 1 表示逐帧保存，设置为 2 表示每隔一帧保存一次"
            )
            
            st.sidebar.markdown('</div>', unsafe_allow_html=True)
            
            # 🎵 音频选项
            st.sidebar.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
            st.sidebar.markdown('<div class="sidebar-title">🔊 音频设置</div>', unsafe_allow_html=True)
            
            extract_audio_option = st.sidebar.checkbox(
                "提取原视频音频",
                value=True,
                help="从原视频中提取音频文件，可单独下载"
            )
            
            st.sidebar.markdown('</div>', unsafe_allow_html=True)
            
            if st.button("🚀 开始转换", key="video_to_images_btn", width='stretch'):
                with st.spinner("⏳ 正在处理中，请稍候..."):
                    # 创建临时文件
                    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(uploaded_video.name)[1]) as temp_video:
                        temp_video.write(uploaded_video.read())
                        temp_video_path = temp_video.name
                    
                    # 创建输出文件夹
                    output_folder = tempfile.mkdtemp()
                    audio_path = None
                    
                    try:
                        # 执行转换
                        success = video_to_images(temp_video_path, output_folder, every_n_frames)
                        
                        # 提取音频
                        if extract_audio_option and success:
                            audio_path = os.path.join(tempfile.gettempdir(), f"extracted_audio_{os.getpid()}.mp3")
                            audio_success = extract_audio(temp_video_path, audio_path)
                            if not audio_success:
                                st.warning("⚠️ 音频提取失败，可能视频不包含音频轨道")
                                if os.path.exists(audio_path):
                                    os.remove(audio_path)
                                audio_path = None
                        
                        if success:
                            # 计算转换后的图片数量
                            image_files = [f for f in os.listdir(output_folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
                            
                            # 成功提示
                            st.markdown(f"""
                            <div class="success-box">
                                <span style="font-size: 1.2rem;">✅</span>
                                <span>转换成功！共生成 <strong>{len(image_files)}</strong> 张图片</span>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # 显示图片预览 - 网格布局，限制尺寸
                            if image_files:
                                st.markdown("""
                                <div class="section-header">
                                    <span class="section-header-icon">🖼️</span>
                                    <div>
                                        <h2>图片预览</h2>
                                        <p>展示前 6 张转换后的图片</p>
                                    </div>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                preview_count = min(6, len(image_files))
                                
                                # 使用网格布局
                                st.markdown('<div class="image-grid-container">', unsafe_allow_html=True)
                                
                                for i, img_file in enumerate(image_files[:preview_count]):
                                    img_path = os.path.join(output_folder, img_file)
                                    img = Image.open(img_path)
                                    
                                    # 调整图片尺寸用于预览
                                    img.thumbnail((220, 160), Image.Resampling.LANCZOS)
                                    
                                    st.markdown(f"""
                                    <div class="image-grid-item">
                                        <div style="text-align: center;">
                                    """, unsafe_allow_html=True)
                                    st.image(img, width='stretch')
                                    st.markdown(f"""
                                        <div class="image-grid-caption">第 {i+1} 张</div>
                                        </div>
                                    </div>
                                    """, unsafe_allow_html=True)
                                
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                                if len(image_files) > 6:
                                    st.info(f"📎 还有 {len(image_files) - 6} 张图片未显示，请下载 ZIP 文件查看全部")
                            
                            # 下载区域
                            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                            st.markdown('<div class="download-section">', unsafe_allow_html=True)
                            st.markdown('<div class="download-title">📥 下载转换结果</div>', unsafe_allow_html=True)
                            
                            # 创建 ZIP 文件供下载
                            zip_path = os.path.join(tempfile.gettempdir(), f"converted_images_{os.getpid()}.zip")
                            with zipfile.ZipFile(zip_path, 'w') as zipf:
                                for img_file in image_files:
                                    img_path = os.path.join(output_folder, img_file)
                                    zipf.write(img_path, img_file)
                            
                            # 提供下载链接
                            col1, col2 = st.columns(2)
                            with col1:
                                with open(zip_path, "rb") as f:
                                    st.download_button(
                                        label="📦 下载图片压缩包 (ZIP)",
                                        data=f,
                                        file_name="converted_images.zip",
                                        mime="application/zip",
                                        width='stretch'
                                    )
                            
                            # 提供音频下载
                            if audio_path and os.path.exists(audio_path):
                                with col2:
                                    with open(audio_path, "rb") as f:
                                        st.download_button(
                                            label="🎵 下载音频文件 (MP3)",
                                            data=f,
                                            file_name="extracted_audio.mp3",
                                            mime="audio/mp3",
                                            width='stretch'
                                        )
                            
                            st.markdown('</div>', unsafe_allow_html=True)
                        else:
                            st.markdown("""
                            <div class="error-box">
                                <span style="font-size: 1.2rem;">❌</span>
                                <span>转换失败，请检查视频格式或重试</span>
                            </div>
                            """, unsafe_allow_html=True)
                    except Exception as e:
                        st.markdown(f"""
                        <div class="error-box">
                            <span style="font-size: 1.2rem;">❌</span>
                            <span>转换过程中出错：{str(e)}</span>
                        </div>
                        """, unsafe_allow_html=True)
                    finally:
                        # 清理临时文件
                        if os.path.exists(temp_video_path):
                            os.unlink(temp_video_path)
                        if os.path.exists(output_folder):
                            shutil.rmtree(output_folder)
    
    else:  # 图片转视频
        # 标题区域
        st.markdown("""
        <div class="section-header">
            <span class="section-header-icon">🖼️</span>
            <div>
                <h2>图片转视频</h2>
                <p>上传图片序列，将其合成为流畅视频</p>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # 上传区域
        st.markdown('<div class="upload-area">', unsafe_allow_html=True)
        
        # 图片上传
        uploaded_images = st.file_uploader(
            "📁 选择图片文件（可多选）", 
            type=['png', 'jpg', 'jpeg', 'bmp', 'webp'],
            accept_multiple_files=True,
            help="支持 PNG, JPG, JPEG, BMP, WebP 格式，按文件名排序",
            label_visibility="collapsed"
        )
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        if uploaded_images:
            # 图片信息
            st.markdown(f"""
            <div class="success-box">
                <span style="font-size: 1.2rem;">✅</span>
                <span>已上传 <strong>{len(uploaded_images)}</strong> 张图片</span>
            </div>
            """, unsafe_allow_html=True)
            
            # 侧边栏设置
            st.sidebar.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
            st.sidebar.markdown('<div class="sidebar-title">🎬 视频设置</div>', unsafe_allow_html=True)
            
            # 设置输出视频参数
            fps = st.sidebar.slider(
                "视频帧率 (FPS)", 
                min_value=1, 
                max_value=60, 
                value=30,
                help="帧率越高视频越流畅，但文件体积越大"
            )
            
            st.sidebar.markdown('</div>', unsafe_allow_html=True)
            
            # 🎵 音频选项
            st.sidebar.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
            st.sidebar.markdown('<div class="sidebar-title">🔊 音频设置</div>', unsafe_allow_html=True)
            
            add_audio_option = st.sidebar.checkbox(
                "添加背景音乐",
                value=False,
                help="为生成的视频添加音频轨道"
            )
            
            uploaded_audio = None
            audio_loop = False
            if add_audio_option:
                uploaded_audio = st.sidebar.file_uploader(
                    "选择音频文件",
                    type=['mp3', 'wav', 'm4a', 'aac', 'ogg'],
                    help="支持 MP3, WAV, M4A, AAC, OGG 格式"
                )
                if uploaded_audio:
                    audio_loop = st.sidebar.checkbox(
                        "音频循环播放",
                        value=False,
                        help="如果音频短于视频，循环播放音频"
                    )
            
            st.sidebar.markdown('</div>', unsafe_allow_html=True)
            
            # 显示上传的图片预览 - 网格布局，限制尺寸
            if len(uploaded_images) > 0:
                st.markdown("""
                <div class="section-header">
                    <span class="section-header-icon">📸</span>
                    <div>
                        <h2>图片预览</h2>
                        <p>展示前 6 张上传的图片</p>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                
                preview_count = min(6, len(uploaded_images))
                
                # 使用网格布局
                st.markdown('<div class="image-grid-container">', unsafe_allow_html=True)
                
                for i, img_file in enumerate(uploaded_images[:preview_count]):
                    pil_img = Image.open(img_file)
                    # 调整图片尺寸用于预览
                    pil_img.thumbnail((220, 160), Image.Resampling.LANCZOS)
                    
                    st.markdown(f"""
                    <div class="image-grid-item">
                        <div style="text-align: center;">
                    """, unsafe_allow_html=True)
                    st.image(pil_img, width='stretch')
                    st.markdown(f"""
                        <div class="image-grid-caption">{img_file.name[:25]}{'...' if len(img_file.name) > 25 else ''}</div>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                
                st.markdown('</div>', unsafe_allow_html=True)
                
                if len(uploaded_images) > 6:
                    st.info(f"📎 还有 {len(uploaded_images) - 6} 张图片未显示")
            
            if st.button("🚀 开始转换", key="images_to_video_btn", width='stretch'):
                with st.spinner("⏳ 正在处理中，请稍候..."):
                    # 创建临时文件夹存储上传的图片
                    temp_img_dir = tempfile.mkdtemp()
                    output_video_path = None
                    audio_temp_path = None
                    
                    try:
                        # 保存上传的图片（统一转换为 JPG 格式）
                        saved_files = []
                        for i, uploaded_img in enumerate(uploaded_images):
                            # 使用标准命名格式，确保排序正确
                            img_name = f"{i:05d}_frame_{i:05d}.jpg"
                            img_path = os.path.join(temp_img_dir, img_name)
                            
                            # 读取并保存为统一格式
                            pil_img = Image.open(uploaded_img)
                            pil_img.convert('RGB').save(img_path, 'JPEG', quality=95)
                            
                            # 验证文件是否成功保存
                            if os.path.exists(img_path) and os.path.getsize(img_path) > 0:
                                saved_files.append(img_name)
                            else:
                                st.warning(f"⚠️ 图片保存可能有问题：{img_name}")
                        
                        if len(saved_files) == 0:
                            st.markdown("""
                            <div class="error-box">
                                <span style="font-size: 1.2rem;">❌</span>
                                <span>没有成功保存任何图片，请检查上传的文件</span>
                            </div>
                            """, unsafe_allow_html=True)
                            shutil.rmtree(temp_img_dir)
                            return
                        
                        # 处理上传的音频
                        if add_audio_option and uploaded_audio:
                            audio_temp_path = os.path.join(tempfile.gettempdir(), f"upload_audio_{os.getpid()}.{uploaded_audio.name.split('.')[-1]}")
                            with open(audio_temp_path, 'wb') as f:
                                f.write(uploaded_audio.read())
                        
                        # 创建输出视频文件
                        output_video_path = os.path.join(tempfile.gettempdir(), f"converted_video_{os.getpid()}.mp4")
                        
                        # 执行转换
                        success = images_to_video(
                            temp_img_dir, 
                            output_video_path, 
                            fps,
                            audio_path=audio_temp_path,
                            audio_loop=audio_loop
                        )
                        
                        if success:
                            st.markdown("""
                            <div class="success-box">
                                <span style="font-size: 1.2rem;">✅</span>
                                <span>转换成功！</span>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            # 显示生成的视频 - 限制尺寸
                            st.markdown("""
                            <div class="section-header">
                                <span class="section-header-icon">🎬</span>
                                <div>
                                    <h2>生成的视频</h2>
                                    <p>预览并下载转换后的视频</p>
                                </div>
                            </div>
                            """, unsafe_allow_html=True)
                            
                            if os.path.exists(output_video_path):
                                st.markdown('<div class="video-container">', unsafe_allow_html=True)
                                st.video(output_video_path)
                                st.markdown('</div>', unsafe_allow_html=True)
                                
                                # 下载区域
                                st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
                                st.markdown('<div class="download-section">', unsafe_allow_html=True)
                                st.markdown('<div class="download-title">📥 下载视频</div>', unsafe_allow_html=True)
                                
                                with open(output_video_path, "rb") as f:
                                    st.download_button(
                                        label="📦 下载视频文件 (MP4)",
                                        data=f,
                                        file_name="converted_video.mp4",
                                        mime="video/mp4",
                                        width='stretch'
                                    )
                                
                                st.markdown('</div>', unsafe_allow_html=True)
                        else:
                            st.markdown("""
                            <div class="error-box">
                                <span style="font-size: 1.2rem;">❌</span>
                                <span>转换失败，请检查图片格式或重试</span>
                            </div>
                            """, unsafe_allow_html=True)
                    except Exception as e:
                        st.markdown(f"""
                        <div class="error-box">
                            <span style="font-size: 1.2rem;">❌</span>
                            <span>转换过程中出错：{str(e)}</span>
                        </div>
                        """, unsafe_allow_html=True)
                    finally:
                        # 清理临时文件
                        if os.path.exists(temp_img_dir):
                            shutil.rmtree(temp_img_dir)
                        if audio_temp_path and os.path.exists(audio_temp_path):
                            os.remove(audio_temp_path)
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    # 底部信息
    st.markdown("""
    <div class="footer">
        <p style="margin: 0;">✨ 使用 Streamlit + OpenCV + FFmpeg 构建</p>
        <p style="margin: 8px 0 0 0; color: #718096;">支持视频与图片帧双向转换 | 保留/添加音频轨道</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()