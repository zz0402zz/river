# 涌潮图像拼接工具 (Tidal Image Stitcher)

专为低纹理水面图像设计的智能拼接工具，支持深度学习特征匹配和质量验证。

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 基础拼接

```bash
# 拼接两张图像（推荐使用AKAZE匹配器）
python main.py image1.jpg image2.jpg --matcher akaze -o output/result.jpg

# 拼接多张图像
python main.py img1.jpg img2.jpg img3.jpg -o output/panorama.jpg
```

### 3. 验证质量（如果有原图）

```bash
python validate.py original.jpg cut1.jpg cut2.jpg
```

---

## 核心功能

### ✨ 智能拼接
- **自动检测简单平移** - 避免图像扭曲
- **双匹配器支持** - LoFTR深度学习 + AKAZE传统方法
- **智能融合** - 线性融合 / 多频段融合
- **批量处理** - 支持多张图像序列拼接

### 📊 质量验证
- **客观评估** - PSNR、SSIM、MSE指标
- **可视化对比** - 四层对比图（原图/拼接/差异/热力图）
- **参数优化** - 自动搜索最佳拼接参数
- **诊断工具** - 分析切割图与原图关系

---

## 使用指南

### 基础拼接

```bash
# 默认模式（平衡）
python main.py img1.jpg img2.jpg

# 快速模式
python main.py img1.jpg img2.jpg --preset fast

# 高质量模式
python main.py img1.jpg img2.jpg --preset quality

# 自定义参数
python main.py img1.jpg img2.jpg \
  --matcher akaze \
  --blend multiband \
  --confidence 0.5
```

### 质量验证

```bash
# 拼接并与原图对比
python validate.py original.jpg cut1.jpg cut2.jpg

# 评估已有结果
python validate.py original.jpg --stitched result.jpg

# 保存评估指标
python validate.py original.jpg cut1.jpg cut2.jpg \
  --save-metrics metrics.json \
  --comparison comparison.jpg
```

**输出**：
- `output/validated.jpg` - 拼接结果
- `output/comparison.jpg` - 四层对比图
- 控制台显示PSNR、SSIM、MSE指标

### 参数优化

```bash
# 快速优化（约10种组合）
python optimize.py original.jpg cut1.jpg cut2.jpg --mode fast

# 标准优化（约108种组合，推荐）
python optimize.py original.jpg cut1.jpg cut2.jpg --mode standard
```

**输出**：
- `output/optimization/optimization_report.json` - 完整报告
- `output/optimization/result_*.jpg` - 每个参数组合的结果

### 诊断分析

```bash
# 分析切割图与原图关系
python diagnose.py cut1.jpg cut2.jpg original.jpg
```

**输出信息**：切割位置、重叠区域、理想拼接尺寸等

---

## 评估指标

### PSNR (峰值信噪比)
- 单位：dB（分贝）
- **越高越好**
- 参考：>40dB 优秀 | 30-40dB 良好 | <30dB 需改进

### SSIM (结构相似性)
- 范围：0-1
- **越接近1越好**
- 参考：>0.95 优秀 | 0.90-0.95 良好 | <0.9 需改进

### MSE (均方误差)
- **越小越好**
- 参考：<100 优秀 | 100-500 良好 | >500 较差

---

## 命令行参数

### main.py 参数

| 参数 | 选项 | 说明 |
|------|------|------|
| `--preset` | fast/balanced/quality | 预设模式（默认：balanced） |
| `--matcher` | **akaze**/loftr | 特征匹配方法（推荐akaze） |
| `--blend` | none/linear/multiband | 图像融合模式 |
| `--confidence` | 0-1 | 匹配置信度阈值（默认：0.5） |
| `--ransac-threshold` | 数值 | RANSAC阈值（默认：5.0） |
| `--no-enhance` | - | 禁用预处理增强 |

### 预设配置

| 预设 | 匹配器 | 融合模式 | 速度 | 质量 |
|------|--------|---------|------|------|
| fast | AKAZE | linear | ⚡⚡⚡ | ⭐⭐ |
| balanced | LoFTR | linear | ⚡⚡ | ⭐⭐⭐ |
| quality | LoFTR | multiband | ⚡ | ⭐⭐⭐⭐ |

**推荐配置**：AKAZE + linear + balanced

---

## 项目结构

```
tidal_image_stitcher/
├── src/                      # 核心代码
│   ├── stitcher.py          # 拼接核心（已优化）
│   ├── matcher.py           # 特征匹配
│   ├── preprocessor.py      # 图像预处理
│   └── evaluator.py         # 质量评估
│
├── main.py                  # 主程序
├── validate.py              # 验证工具
├── optimize.py              # 参数优化工具
├── diagnose.py              # 诊断工具
├── test_install.py          # 安装测试
│
├── README.md                # 本文档
├── QUICK_REFERENCE.md       # 快速参考
├── USAGE_EXAMPLES.md        # 详细示例
├── OPTIMIZATION_SUMMARY.md  # 优化报告
│
├── requirements.txt         # 依赖列表
├── data/                    # 数据目录
├── output/                  # 输出目录
└── examples/                # 示例代码
```

---

## 核心优化 (v1.1)

### ✅ 智能简单平移检测
自动识别水平/垂直平移场景，避免使用`warpPerspective`导致的图像扭曲。

### ✅ 平移量精细化估计
自动修正特征匹配的不准确估计，基于图像内容搜索最佳对齐位置。

### ✅ 稳定性改进
- 修复内存错误
- 改进融合算法
- 推荐使用AKAZE匹配器（避免LoFTR段错误）

**详细说明**: `OPTIMIZATION_SUMMARY.md`

---

## 常见问题

### Q: 拼接失败怎么办？

```bash
# 1. 使用AKAZE匹配器
python main.py img1.jpg img2.jpg --matcher akaze

# 2. 降低置信度阈值
python main.py img1.jpg img2.jpg --confidence 0.3

# 3. 使用quality模式
python main.py img1.jpg img2.jpg --preset quality
```

### Q: 质量不理想怎么办？

```bash
# 1. 诊断分析
python diagnose.py cut1.jpg cut2.jpg original.jpg

# 2. 参数优化
python optimize.py original.jpg cut1.jpg cut2.jpg --mode standard

# 3. 使用最佳参数重新拼接
```

### Q: LoFTR导致段错误？

**推荐使用AKAZE**：
```bash
python main.py img1.jpg img2.jpg --matcher akaze
```

AKAZE更稳定，且对简单平移拼接效果很好。

---

## Python API

### 基础使用

```python
import cv2
from src.stitcher import create_stitcher

# 读取图像
img1 = cv2.imread('data/image1.jpg')
img2 = cv2.imread('data/image2.jpg')

# 创建拼接器
stitcher = create_stitcher('balanced')

# 拼接
result = stitcher.stitch_pair(img1, img2)

# 保存
if result is not None:
    cv2.imwrite('output/result.jpg', result)
```

### 高级自定义

```python
from src.stitcher import TidalStitcher

# 自定义拼接器
stitcher = TidalStitcher(
    matcher_type='akaze',
    preprocess_mode='standard',
    confidence_threshold=0.5,
    ransac_threshold=5.0,
    blend_mode='linear'
)

# 拼接多张图像
images = [cv2.imread(f'img{i}.jpg') for i in range(1, 5)]
result = stitcher.stitch_multiple(images)
```

**更多示例**: `examples/` 目录

---

## 依赖要求

- Python 3.7+
- NumPy >= 1.21.0, < 2.0.0
- OpenCV >= 4.5.0, < 4.10.0
- PyTorch >= 1.9.0
- Kornia >= 0.6.0
- scikit-image >= 0.18.0

```bash
pip install -r requirements.txt
```

---

## 更多文档

- **快速参考**: `QUICK_REFERENCE.md` - 常用命令速查
- **详细示例**: `USAGE_EXAMPLES.md` - 各种使用场景
- **优化报告**: `OPTIMIZATION_SUMMARY.md` - 最新优化说明

---

## 版本历史

**v1.1** (当前版本)
- ✅ 添加智能简单平移检测
- ✅ 实现平移量精细化估计
- ✅ 修复内存错误和稳定性问题
- ✅ 添加完整验证和优化工具

**v1.0**
- 初始版本，基础拼接功能

---

## 技术支持

如遇问题，请：
1. 查看 `OPTIMIZATION_SUMMARY.md` 了解已知限制
2. 使用诊断工具分析问题：`python diagnose.py`
3. 参考 `USAGE_EXAMPLES.md` 中的详细示例

---

祝您使用愉快！🎉
