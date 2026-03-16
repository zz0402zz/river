"""
自动生成涌潮图像拼接系统技术介绍PPT (精美版)
"""

import os
import sys
from datetime import datetime

# 检查并安装依赖
def check_and_install_pptx():
    try:
        from pptx import Presentation
        return True
    except ImportError:
        print("正在安装 python-pptx...")
        import subprocess
        subprocess.run([sys.executable, '-m', 'pip', 'install', 'python-pptx'], check=True)
        return True

if not check_and_install_pptx():
    sys.exit(1)

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

# =============================================================================
# 全局配置与主题
# =============================================================================

THEME = {
    'primary': RGBColor(12, 56, 102),      # 深海蓝
    'secondary': RGBColor(0, 114, 188),    # 科技蓝
    'accent': RGBColor(0, 192, 239),       # 亮青色
    'text_dark': RGBColor(33, 33, 33),     # 深灰文本
    'text_light': RGBColor(255, 255, 255), # 白色文本
    'bg_light': RGBColor(242, 244, 248),   # 浅灰背景
    'card_bg': RGBColor(255, 255, 255)     # 卡片背景
}

def set_font(paragraph, font_name="Microsoft YaHei", size=Pt(18), bold=False, color=None):
    """统一设置字体样式"""
    run = paragraph.runs[0] if paragraph.runs else paragraph.add_run()
    font = run.font
    font.name = font_name
    font.size = size
    font.bold = bold
    if color:
        font.color.rgb = color

# =============================================================================
# 页面布局函数
# =============================================================================

def add_decoration(slide, prs):
    """添加通用的页面装饰（页眉/页脚/背景）"""
    # 1. 浅灰背景
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = THEME['bg_light']
    bg.line.fill.background()
    
    # 2. 顶部装饰条
    top_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.1))
    top_bar.fill.solid()
    top_bar.fill.fore_color.rgb = THEME['primary']
    top_bar.line.fill.background()

    # 3. 页脚
    footer_line = slide.shapes.add_shape(MSO_SHAPE.LINE_INVERSE, Inches(0.5), prs.slide_height - Inches(0.5), prs.slide_width - Inches(1), 0)
    footer_line.line.color.rgb = RGBColor(200, 200, 200)
    footer_line.line.width = Pt(0.5)
    
    # 页脚文本
    tb = slide.shapes.add_textbox(Inches(0.5), prs.slide_height - Inches(0.45), Inches(4), Inches(0.3))
    p = tb.text_frame.paragraphs[0]
    p.text = "Tidal Image Stitching System"
    p.font.size = Pt(10)
    p.font.color.rgb = RGBColor(150, 150, 150)

    # 页码
    try:
        slide_idx = prs.slides.index(slide) + 1
    except ValueError:
        slide_idx = 0 # Fallback if slide not found in presentation yet
        
    tb_num = slide.shapes.add_textbox(prs.slide_width - Inches(1.5), prs.slide_height - Inches(0.45), Inches(1), Inches(0.3))
    p_num = tb_num.text_frame.paragraphs[0]
    p_num.text = str(slide_idx)
    p_num.alignment = PP_ALIGN.RIGHT
    p_num.font.size = Pt(10)
    p_num.font.color.rgb = RGBColor(150, 150, 150)

def create_cover_slide(prs, title, subtitle):
    """创建精美封面"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    
    # 深色背景
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = THEME['primary']
    bg.line.fill.background()
    
    # 装饰图形：右侧科技感弧形
    shape = slide.shapes.add_shape(MSO_SHAPE.CHORD, Inches(8), Inches(-2), Inches(8), Inches(12))
    shape.rotation = 20
    shape.fill.solid()
    shape.fill.fore_color.rgb = THEME['secondary']
    shape.fill.transparency = 0.2
    shape.line.fill.background()
    
    # 装饰线条
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1), Inches(3.5), Inches(1.5), Inches(0.08))
    line.fill.solid()
    line.fill.fore_color.rgb = THEME['accent']
    line.line.fill.background()
    
    # 标题
    tb_title = slide.shapes.add_textbox(Inches(1), Inches(2), Inches(10), Inches(1.5))
    p = tb_title.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.color.rgb = THEME['text_light']
    
    # 副标题
    tb_sub = slide.shapes.add_textbox(Inches(1), Inches(3.8), Inches(10), Inches(1))
    p = tb_sub.text_frame.paragraphs[0]
    p.text = subtitle
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(20)
    p.font.color.rgb = RGBColor(220, 220, 220)
    
    # 日期
    tb_date = slide.shapes.add_textbox(Inches(1), Inches(6.5), Inches(4), Inches(0.5))
    p = tb_date.text_frame.paragraphs[0]
    p.text = datetime.now().strftime("%Y.%m")
    p.font.size = Pt(16)
    p.font.color.rgb = THEME['accent']

def create_section_slide(prs, title, number):
    """创建章节过渡页"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    
    # 背景
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = THEME['secondary']
    bg.line.fill.background()
    
    # 序号大字
    tb_num = slide.shapes.add_textbox(Inches(0.5), Inches(1.5), Inches(3), Inches(3))
    p = tb_num.text_frame.paragraphs[0]
    p.text = number
    p.font.size = Pt(180)
    p.font.bold = True
    
    # 透明度模拟（通过颜色变淡）
    p.font.color.rgb = RGBColor(100, 180, 230) 
    
    # 标题
    tb_title = slide.shapes.add_textbox(Inches(3.5), Inches(3), Inches(9), Inches(1.5))
    p = tb_title.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = THEME['text_light']
    p.alignment = PP_ALIGN.LEFT

def create_content_slide(prs, title, content_list, layout_type='list'):
    """创建内容页（卡片式布局）"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_decoration(slide, prs)
    
    # 页面标题
    tb_title = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12), Inches(0.8))
    p = tb_title.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = THEME['primary']
    
    # 内容卡片背景
    card = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, 
        Inches(0.5), Inches(1.3), 
        prs.slide_width - Inches(1), prs.slide_height - Inches(2)
    )
    card.fill.solid()
    card.fill.fore_color.rgb = THEME['card_bg']
    card.line.color.rgb = RGBColor(220, 220, 220)
    card.line.width = Pt(0.5)
    card.shadow.inherit = False # 简单阴影效果难模拟，保持扁平
    
    # 内容文本
    tb_content = slide.shapes.add_textbox(
        Inches(0.8), Inches(1.6), 
        prs.slide_width - Inches(1.6), prs.slide_height - Inches(2.5)
    )
    tf = tb_content.text_frame
    tf.word_wrap = True
    
    for i, item in enumerate(content_list):
        p = tf.add_paragraph() if i > 0 else tf.paragraphs[0]
        p.text = item
        p.font.name = "Microsoft YaHei"
        p.font.color.rgb = THEME['text_dark']
        p.space_after = Pt(12)
        
        # 样式处理
        if item.startswith("■") or item.startswith("●"):
            p.font.size = Pt(20)
            p.font.bold = True
            p.font.color.rgb = THEME['secondary']
            p.space_before = Pt(10)
        elif item.startswith("  -"):
            p.font.size = Pt(16)
            p.level = 1
            p.space_after = Pt(6)
        else:
            p.font.size = Pt(18)

def create_diagram_slide(prs, title, diagram_text, description):
    """创建图表页"""
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_decoration(slide, prs)
    
    # 标题
    tb_title = slide.shapes.add_textbox(Inches(0.5), Inches(0.4), Inches(12), Inches(0.8))
    p = tb_title.text_frame.paragraphs[0]
    p.text = title
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(28)
    p.font.bold = True
    p.font.color.rgb = THEME['primary']
    
    # 左侧：图表区（深色背景）
    bg_diag = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, Inches(0.5), Inches(1.3), Inches(7.5), Inches(5.2)
    )
    bg_diag.fill.solid()
    bg_diag.fill.fore_color.rgb = RGBColor(40, 44, 52) # 代码风格深色
    
    tb_diag = slide.shapes.add_textbox(Inches(0.6), Inches(1.4), Inches(7.3), Inches(5))
    tf = tb_diag.text_frame
    p = tf.paragraphs[0]
    p.text = diagram_text
    p.font.name = "Consolas"
    p.font.size = Pt(11)
    p.font.color.rgb = RGBColor(200, 230, 255)
    
    # 右侧：说明区
    tb_desc = slide.shapes.add_textbox(Inches(8.2), Inches(1.3), Inches(4.6), Inches(5.2))
    tf = tb_desc.text_frame
    tf.word_wrap = True
    
    for item in description:
        p = tf.add_paragraph()
        p.text = item
        p.font.name = "Microsoft YaHei"
        p.font.size = Pt(16)
        p.space_after = Pt(12)
        if item.startswith("💡") or item.startswith("✨"):
            p.font.color.rgb = THEME['secondary']
            p.font.bold = True

# =============================================================================
# 主逻辑
# =============================================================================

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    
    # 1. 封面
    create_cover_slide(prs, "涌潮图像智能拼接系统", "基于深度学习与多频段融合的\n低纹理水面全景解决方案")
    
    # 2. 目录
    create_content_slide(prs, "目录 Contents", [
        "■ 01 项目背景与挑战",
        "  - 低纹理水面拼接的难点",
        "■ 02 系统架构设计",
        "  - 整体流水线与模块划分",
        "■ 03 关键技术详解",
        "  - CLAHE / LoFTR / RANSAC / Fusion",
        "■ 04 质量评估与演示",
        "  - 客观指标与实际效果"
    ])
    
    # 3. 第一章过渡
    create_section_slide(prs, "项目背景与挑战", "01")
    
    create_content_slide(prs, "核心挑战：为何水面拼接如此困难？", [
        "■ 🌊 低纹理困境 (Low Texture)",
        "  - 水面光滑均匀，缺乏角点",
        "  - 传统 SIFT/ORB 特征点稀疏，难以建立匹配",
        "■ ⚡ 动态干扰 (Dynamic Interference)",
        "  - 波浪运动导致非刚性形变",
        "  - 光照反射造成图像间亮度差异",
        "■ 📏 科研级精度要求",
        "  - 需达到亚像素级对齐",
        "  - 拼接处必须消除接缝与色差"
    ])
    
    # 4. 第二章过渡
    create_section_slide(prs, "系统架构设计", "02")
    
    pipeline_art = """
    [ 输入图像 Input ]
           │
           ▼
    ┌──────────────────────┐
    │  1. 预处理模块       │
    │  (Preprocessor)      │
    │  • CLAHE 自适应增强  │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │  2. 特征匹配模块     │
    │  (Matcher)           │
    │  • LoFTR (深度学习)  │
    │  • AKAZE (传统特征)  │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │  3. 变换估计模块     │
    │  (Estimator)         │
    │  • RANSAC 剔除误配   │
    │  • 智能平移检测      │
    └──────────┬───────────┘
               │
               ▼
    ┌──────────────────────┐
    │  4. 图像融合模块     │
    │  (Blender)           │
    │  • 多频段金字塔融合  │
    └──────────┬───────────┘
               │
               ▼
    [ 全景图像 Panorama ]
    """
    create_diagram_slide(prs, "系统流水线 (Pipeline)", pipeline_art, [
        "💡 模块化设计",
        "系统解耦为四个核心模块，便于独立优化与替换。",
        "",
        "✨ 双引擎匹配",
        "结合深度学习(LoFTR)的鲁棒性与传统方法(AKAZE)的高效性。",
        "",
        "🧠 智能策略",
        "根据场景纹理自动选择最佳算法组合。"
    ])
    
    # 5. 第三章过渡
    create_section_slide(prs, "关键技术详解", "03")
    
    create_content_slide(prs, "① 预处理：CLAHE 自适应增强", [
        "■ 痛点",
        "  - 水面图像对比度低，细节淹没在噪声中",
        "■ 解决方案：CLAHE",
        "  - Contrast Limited Adaptive Histogram Equalization",
        "  - 将图像划分为 8x8 网格，局部均衡化",
        "  - 限制对比度阈值 (Clip Limit = 2.0) 防止噪声放大",
        "■ 效果",
        "  - 特征点检出数量提升 40% ~ 60%",
        "  - 显著改善暗部波浪纹理的清晰度"
    ])
    
    create_content_slide(prs, "② 匹配：LoFTR 深度特征匹配", [
        "■ 传统方法的局限",
        "  - SIFT/ORB 依赖局部梯度，在平滑水面失效",
        "■ LoFTR (Local Feature TRansformer)",
        "  - 无检测器 (Detector-free) 设计",
        "  - 利用 Transformer 的自注意力机制提取全局上下文",
        "  - 在低纹理区域也能建立稠密的像素级对应",
        "■ 性能对比",
        "  - 匹配成功率：LoFTR (95%) vs ORB (30%)",
        "  - 适用场景：弱纹理、大视角变化、光照变化"
    ])
    
    create_content_slide(prs, "③ 融合：拉普拉斯金字塔融合", [
        "■ 为什么需要多频段融合？",
        "  - 直接拼接会产生明显的“接缝线”",
        "  - 简单的线性融合会产生“重影”",
        "■ 算法原理",
        "  - 将图像分解为不同频率的层 (高斯金字塔 -> 拉普拉斯金字塔)",
        "  - 低频层 (光照/颜色)：使用宽过渡带，平滑色彩差异",
        "  - 高频层 (纹理/细节)：使用窄过渡带，保留波浪清晰度",
        "■ 结果",
        "  - 实现肉眼不可见的“零接缝”拼接"
    ])
    
    # 6. 第四章过渡
    create_section_slide(prs, "质量评估与演示", "04")
    
    create_content_slide(prs, "客观质量评估指标", [
        "■ PSNR (峰值信噪比)",
        "  - 目标：> 35 dB",
        "  - 衡量图像重建的信号保真度",
        "■ SSIM (结构相似性)",
        "  - 目标：> 0.95",
        "  - 衡量亮度、对比度与结构的相似程度",
        "■ MSE (均方误差)",
        "  - 目标：< 50",
        "  - 像素级的差异统计"
    ])
    
    create_content_slide(prs, "应用演示", [
        "■ 命令行操作",
        "  python main.py img1.jpg img2.jpg --preset quality",
        "■ 输出日志示例",
        "  [Match] LoFTR 检测到 314 个匹配点",
        "  [RANSAC] 有效内点 280 个 (89%)",
        "  [Transform] 检测到简单平移: tx=1536, ty=2",
        "  [Fusion] 多频段融合完成",
        "■ 结果验证",
        "  生成的全景图无几何畸变，光照过渡自然"
    ])
    
    # 7. 结束页
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = THEME['primary']
    
    tb = slide.shapes.add_textbox(Inches(0), Inches(3), prs.slide_width, Inches(2))
    p = tb.text_frame.paragraphs[0]
    p.text = "感谢聆听\nThank You"
    p.font.name = "Microsoft YaHei"
    p.font.size = Pt(54)
    p.font.bold = True
    p.font.color.rgb = THEME['text_light']
    p.alignment = PP_ALIGN.CENTER
    
    return prs

def main():
    print("="*50)
    print("正在生成精美版PPT...")
    print("="*50)
    
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    
    prs = create_presentation()
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    filename = f"Tidal_Stitching_Presentation_{timestamp}.pptx"
    path = os.path.join(output_dir, filename)
    
    prs.save(path)
    print(f"\n✓ PPT已生成: {path}")
    print(f"  共 {len(prs.slides)} 页")

if __name__ == '__main__':
    main()
