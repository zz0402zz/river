# 涌潮图像拼接工具

当前版本：1.0.0。版本值定义在 `src/__init__.py`，主程序从同一位置读取。

项目提供 LoFTR / AKAZE 匹配、RANSAC 单应性估计、顺序拼接及实验评估工具。
目前是研究原型，不是经过真实多无人机涌潮数据验证的完整测量系统。

## 安装与运行

代码使用 Python 3.10+ 语法；现有依赖上限较旧，建议使用 Python 3.12 环境。
不要直接将已有虚拟环境升级或覆盖。安装全部依赖：

```bash
python -m pip install -r requirements.txt
```

OpenCV 只安装 `opencv-python`，不要同时安装 `opencv-contrib-python` 等共享
`cv2` 命名空间的发行包。PyTorch / Kornia 用于 LoFTR；AKAZE 路径按需导入，
不要求先导入 PyTorch。首次使用 LoFTR 可能需要下载模型权重。

```bash
# 默认 balanced：LoFTR + standard CLAHE + linear
python main.py left.jpg right.jpg -o output/result.jpg

# 传统匹配器基线
python main.py left.jpg right.jpg --preset fast

# 显式覆盖预设
python main.py left.jpg right.jpg --matcher akaze --blend multiband --no-enhance
```

普通模式会提示并跳过无法读取的图片，剩余不足两张时失败。
多机模式必须成功读取全部选中帧，否则停止，避免规划与实际输入不一致。
主程序和验证工具的图片输出自动加上含微秒的时间戳，并检查保存是否成功。

## 实际处理流程

1. 可选的 LAB 亮度通道 CLAHE；主流程不使用 Canny 边缘输出。
2. LoFTR 或 AKAZE 匹配；LoFTR 对应置信度筛选。
3. RANSAC 估计单应性矩阵。
4. 根据已有启发式规则选择平移或透视路径，逐张拼接。
5. 根据融合模式输出图像。

| 预设 | 匹配器 | 预处理 | 融合 |
| --- | --- | --- | --- |
| fast | AKAZE | standard | linear |
| balanced | LoFTR | standard | linear |
| quality | LoFTR | aggressive | multiband |
| multi-uav | 默认复用 fast，可用 --matcher 覆盖 | standard | linear |

预设名称不代表实测精度排名。平移路径中的 `multiband` 使用图像金字塔；
透视路径下同名选项目前使用距离加权融合，并非完整的多频段融合。

## 主要参数

| 参数 | 说明 |
| --- | --- |
| --preset | fast / balanced / quality / multi-uav，默认 balanced |
| --matcher | loftr / akaze，覆盖预设 |
| --preprocess | gentle / standard / aggressive |
| --blend | none / linear / multiband |
| --confidence | LoFTR 匹配置信度阈值，默认 0.5；不控制 AKAZE 的比值测试 |
| --ransac-threshold | 原图像素坐标下的 RANSAC 阈值，默认 5.0 |
| --max-size | LoFTR 匹配缩放上限，默认 1024；AKAZE 不使用此参数 |
| --no-enhance | 禁用 CLAHE |
| -o / --output | 输出路径模板，实际文件名会添加时间戳 |

## 多无人机规划与初始拼接

支持两台或更多无人机，计算覆盖建议、按时间差选帧和构建名义重叠图。
目前不包含相机标定、真实曝光同步、GPS/IMU 几何约束或图像级全局优化。

元数据示例，坐标和宽度采用一致的地面长度单位，时间戳单位为秒：

```csv
image_path,uav_id,timestamp,center_x,footprint_width
left.jpg,left,10.00,260,520
middle.jpg,middle,10.10,620,520
right.jpg,right,10.15,980,520
```

`image_path` 相对当前工作目录解析。可选姿态、GPS 和相机字段只解析存储，
尚未参与配准。缺少中心位置时使用规划位置，不是实测位置。

```bash
python main.py --preset multi-uav --metadata flight_metadata.csv \
  --river-width 1200 --footprint-width 520 --overlap-ratio 0.3 \
  --tide-speed 6 --max-spatial-error 1 --plan-only

# 去掉 --plan-only 后调用现有顺序拼接器
python main.py --preset multi-uav --metadata flight_metadata.csv \
  --river-width 1200 --footprint-width 520 --matcher loftr \
  -o output/tide_full_width.jpg
```

重要限制：
- 无元数据模式会填入零时间戳和假定位置，只能演示规划，不能证明真实同步。
- 规划置信度不是图像匹配质量，也不能保证完整覆盖河宽。
- 选帧尚无指定目标时刻，枚举组合不适合直接输入长视频全部帧。
- 缺少中心位置且输入机数超出规划机数的情况尚待修复，应提供完整位置。
- 规划警告目前不会全部阻止后续拼接，不应将输出直接作为测量依据。

## 验证、优化与诊断

```bash
# 与参考全图比较，图片输出加时间戳
python validate.py original.jpg cut1.jpg cut2.jpg --save-metrics metrics.json
python validate.py original.jpg --stitched result.jpg

# 默认分别测试 1 / 108 / 882 种组合；显式选项会改变数量
python optimize.py original.jpg cut1.jpg cut2.jpg --mode fast
python optimize.py original.jpg cut1.jpg cut2.jpg --mode standard

# 仅诊断同一原图的水平切片，双图与多图共用同一实现
python diagnose.py cut1.jpg cut2.jpg original.jpg --step 1
python slice_random.py original.jpg --num 3 -o output/slices
python check_gpu.py
```

`diagnose.py` 默认每 10 像素搜索一次，并检查右边界；`--step 1` 才逐像素搜索。
切片按顶部对齐，只估计水平位置，不估计旋转、缩放或透视。
诊断分别报告覆盖并集、重复覆盖和跨度内空缺；不能用它验证真实多视角配准。

优化工具逐组合保存图片和 JSON 报告，再次使用同一目录会覆盖同名结果，
不同实验请指定不同的 `--output-dir`。它不是神经网络训练工具。

PSNR / SSIM / MSE 仅用于参考图像比较。现有评估会缩放参考图以匹配结果尺寸，
可能掩盖几何尺度错误。`seam_density` 实际是全图边缘密度，不是潮头接缝精度。
这些指标及优化分数不能单独证明涌潮拼接正确，也没有本项目实测支持的优劣等级。
`check_gpu.py` 只诊断 CUDA / Kornia，不是完整的跨平台加速检查。

## 代码结构与实验边界

- `main.py`：拼接与多机规划入口。
- `src/stitcher.py`、`matcher.py`、`preprocessor.py`：正式图像处理路径。
- `src/image_io.py`：公共读取与保存，支持严格读取和写入失败检查。
- `src/evaluator.py`：参考图比较；固定比例水平重叠评估是独立辅助方法。
- `src/visualizer.py`：可手动调用的调试工具，尚未接入主程序。
- `src/multi_uav/`：覆盖、元数据、选帧及重叠图规划。
- `src/multi_uav/seam_blender.py`：实验性接缝能量和路径搜索，仅有独立测试。
  它要求调用者提供掩膜，不检测潮头，不执行融合，也未接入主拼接。
- `validate.py`、`optimize.py`、`diagnose.py`、`slice_random.py`：独立实验脚本。
- `tests/`：规划、公共读写、诊断和命令行回归测试。
- `data/`、`output/`：输入数据与历史结果，不自动清理。

已移除未引用且不完整的 `core/` 残留实现和未使用的进度条模块。
旧实现中的相邻原图匹配、局部 ROI 匹配可作为后续研究思路，不视为当前功能。
未更换匹配模型；原有低内点退化平移、顺序拼接漂移等算法风险仍需单独改进。

## Python API 与测试

```python
from src.image_io import load_images, save_image
from src.stitcher import create_stitcher

images = load_images(["left.jpg", "right.jpg"], strict=True)
result = create_stitcher("balanced").stitch_multiple(images)
if result is not None:
    save_image(result, "output/result.jpg")
```

```bash
python -B -m unittest discover -s tests -v
```

规划和 mock 读写测试不需要 OpenCV。真实图片读写、诊断及 AKAZE 冒烟测试
需要 NumPy、OpenCV、scikit-image，依赖缺失时会明确跳过。测试不下载 LoFTR 权重。
