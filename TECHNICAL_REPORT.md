# 湧潮图像拼接项目技术报告 (Tidal Image Stitcher)

版本: v1.1  日期: 2025-11-14

## 1. 项目总体架构
```
tidal_image_stitcher/
  README.md                使用与概览
  main.py                  命令行拼接入口
  validate.py              结果质量验证与可视化
  optimize.py              参数网格搜索优化
  diagnose.py              切片与原图关系诊断
  src/
    stitcher.py            核心拼接逻辑 (变换估计 / 平移检测 / 融合)
    matcher.py             特征匹配 (LoFTR / AKAZE) + 置信度过滤
    preprocessor.py        图像预处理 (对比度增强 / 纹理强化 / 边缘提取)
    evaluator.py           质量评估 (PSNR/SSIM/MSE/拼接缝等)
  models/                  预训练模型存储(占位)
  output/                  输出结果目录
```
核心数据流: 预处理(ImagePreprocessor) → 特征匹配(FeatureMatcher) → 单应估计+平移智能判定(TidalStitcher.estimate_transform / is_simple_translation) → 拼接路径(简单平移或透视) → 掩膜生成与融合(TidalStitcher.blend_images) → 质量评估(StitchingEvaluator)。

## 2. 核心模块与代码功能映射
### 2.1 预处理模块 preprocessor.py
类: ImagePreprocessor
- __init__: 初始化 CLAHE 对比度增强参数 (clipLimit, tileGridSize)。
- enhance_contrast: LAB 色彩空间，L 通道应用 CLAHE，提高低纹理水面亮度对比，便于特征检测。
- extract_edges: Canny 边缘提取 (用于诊断或潜在纹理分析)。
- enhance_water_texture: 级联处理 (对比度增强 → 双边滤波保纹理降噪 → 锐化卷积 → 混合增强)，提高 LoFTR/AKAZE 对平滑水面微结构的感知。
- preprocess: 统一入口，返回增强图与边缘图；拼接前调用 (stitcher.estimate_transform 中通过 self.preprocessor.preprocess)。
- adjust_brightness_contrast / denoise: 备用调节与降噪接口，当前主流程未显式调用，可扩展自适应增强。
工厂函数 create_preprocessor(mode): 根据模式选择不同 CLAHE 强度 (gentle/standard/aggressive)。

### 2.2 特征匹配模块 matcher.py
基类: FeatureMatcher 定义接口 match(img1,img2)。

LoFTRMatcher:
- __init__: 自动选择 CUDA 或 CPU；尝试导入 Kornia LoFTR 预训练模型 (outdoor 默认)。失败则回退到 AKAZE (fallback_matcher = AKAZEMatcher)。
- _preprocess_image: BGR→Gray→Float→归一化→[1,1,H,W] Tensor，适配 LoFTR 输入。
- match: 组装输入 dict 调用 self.matcher；产出 keypoints0/keypoints1 及 confidence；若回退则调用 AKAZE。
- filter_matches_by_confidence: 按 mconf > threshold 过滤，提高 RANSAC 估计稳定性；由 stitcher.estimate_transform 调用。

AKAZEMatcher:
- __init__: 创建 AKAZE 特征检测器 + BFMatcher(Hamming)。ratio_threshold 用于 Lowe 比率测试抑制假匹配。
- match: 灰度化 → detectAndCompute → knnMatch(k=2) → Lowe ratio test → 提取 pts1/pts2 与匹配距离转换成简易置信度 (1 - d/max_d)。若特征不足 (<4) 返回空数组，驱动外层逻辑失败早停。

工厂函数 create_matcher(method): 返回对应匹配器供 TidalStitcher 初始化。

### 2.3 拼接与变换模块 stitcher.py
类: TidalStitcher (核心 orchestrator)
初始化参数: matcher_type, preprocess_mode, confidence_threshold, ransac_threshold, blend_mode。

关键方法:
1. estimate_transform(img1,img2,enhance):
   - 调用预处理增强 (self.preprocessor.preprocess)。
   - 特征匹配 (self.matcher.match)。
   - 置信度过滤 (matcher.filter_matches_by_confidence)。
   - 使用 cv2.findHomography(mkpts1, mkpts0, RANSAC, ransac_threshold) 得到单应矩阵 H 与 inlier mask。
   - 返回 (H, inliers)。少于 4 点或 H=None 判定失败。
2. is_simple_translation(H, threshold):
   - 检查 H 的前 2x2 是否接近单位矩阵 + 透视分量 H[2,0:2]≈0 + H[2,2]≈1。判定为纯平移时走简化流程，避免水面被 warpPerspective 拉伸造成扭曲伪影。
3. refine_translation(img1,img2,tx_init,ty_init):
   - 针对纯平移场景估计 X 平移精细值。若初值过小(<0.7*w1)假设估计偏差，限定合理重叠范围 (60%~90% w1)，扫描 20 个候选，用重叠区域像素差绝对值均值作为评分，取最小差值更新 tx。
4. stitch_simple_translation(img1,img2,tx,ty):
   - 不做透视变换，直接平移第二幅图放入大画布。计算重叠区域线性权重 alpha（从左到右渐变），执行通道逐像素融合。避免透视插值模糊保持原始质量。
5. warp_image(img,H,output_shape): 封装 cv2.warpPerspective。
6. compute_panorama_size(img1,img2,H):
   - 透视变换四角 → 合并两幅图角点 → 求整体最小/最大边界 → 构造平移矩阵 translation，将变换后内容移入正坐标系 → 返回 (output_shape, translation)。
7. blend_images(img1,img2_warped,mask1,mask2): 根据 blend_mode 分派到 _linear_blend 或 _multiband_blend。
8. _linear_blend: 计算两个掩膜距离变换 dist1/dist2 → 归一化为权重 → 重叠区按权重通道融合，减少缝隙突跳。
9. _multiband_blend: 当前实现退化为线性融合 (注释说明可扩展为拉普拉斯金字塔)。
10. stitch_pair(img1,img2,enhance): 核心流程入口。
    - 调用 estimate_transform。
    - 如果 is_simple_translation → refine_translation → stitch_simple_translation。
    - 否则 → compute_panorama_size → 透视变换两图 → 掩膜生成 → blend_images → 返回结果。
11. stitch_multiple(images,enhance): 左到右迭代调用 stitch_pair 聚合全景。任何一步失败立即退出。

工厂函数 create_stitcher(preset): fast/balanced/quality 三预设映射不同 matcher + preprocess + blend。fast 使用 AKAZE+linear；quality 使用 LoFTR+aggressive+multiband。

### 2.4 评估模块 evaluator.py
类: StitchingEvaluator
- calculate_psnr / calculate_ssim / calculate_mse: 自动对齐尺寸后计算客观指标 (使用 skimage.metrics)。SSIM 灰度化处理。
- evaluate_overlap_consistency(img1,img2,overlap_ratio): 假设水平拼接，取右侧 overlap_ratio 宽度作为重叠区，对比三指标，辅助诊断局部一致性。
- compare_with_ground_truth(stitched, ground_truth): resize ground truth → 计算 PSNR/SSIM/MSE → 输出分级 (优秀/良好/中等/需改进)。供 validate.py 与 optimize.py 使用。
- create_comparison_visualization: 生成四联图 (原图 / 拼接 / 差异增强 / 热力图) 叠加标签后保存。
- evaluate_stitching_quality(stitched, img1=None, img2=None): 无 Ground Truth 时的内部质量感知：
  - seam_density: Canny 边缘占比 (较低表示无明显缝线)。
  - sharpness: Laplacian 方差衡量清晰度。
  - contrast: 灰度标准差。
工厂函数 create_evaluator(): 返回实例。

### 2.5 应用脚本
1. main.py:
   - 解析 CLI 参数 (--preset/--matcher/--blend/--confidence/--ransac-threshold/--no-enhance)。
   - 根据是否显式指定 matcher/blend 构造 TidalStitcher 或使用 create_stitcher(preset)。
   - 根据图像数量调用 stitch_pair 或 stitch_multiple。
   - save_result 输出并打印最终尺寸。
2. validate.py:
   - 若提供 --stitched 直接评估；否则先根据 preset 拼接切片图像。
   - 使用 create_evaluator() 对结果与原图 compare_with_ground_truth，接着调用 evaluate_stitching_quality 增补 seam_density 等内部指标。
   - create_comparison_visualization 生成 comparison.jpg；可选 --save-metrics 序列化 JSON。
3. optimize.py:
   - 构造参数网格 param_grid (随 --mode fast/standard/exhaustive 调整搜索空间)。
   - 遍历组合：创建 TidalStitcher(**params) → 拼接 → evaluator.compare_with_ground_truth() 得到 metrics。
   - 评分公式: score = SSIM*0.7 + min(PSNR/50,1)*0.3 (平衡结构相似与信噪)。
   - 保存每次结果图 (result_XXX_score_YYYY.jpg) 与综合报告 optimization_report.json，记录 best_params/best_metrics。
4. diagnose.py:
   - 读取 cut1/cut2/orig → 粗略滑窗搜索 cut1 在原图左半与 cut2 在右半的最佳 x 位置 (步长10)，以绝对差均值为评分。
   - 推断是否重叠或间隙、计算理想拼接宽度，对定位与切片合理性给出建议 (匹配差值阈值 <10 判为良好)。

## 3. 算法策略与设计取舍
- 简单平移检测: 通过单应矩阵接近单位矩阵判定，避免不必要的透视重采样造成水面纹理拉伸与模糊。
- 平移精细化: 针对低纹理导致特征错位的风险，二次扫描范围限定在“合理重叠比例”区间提升匹配对齐。
- 融合策略: 线性融合结合距离变换权重减轻重叠边缘突变；多频段留作未来扩展。
- 质量多层评估: 既有对比 Ground Truth 的客观指标，也有无 Ground Truth 时的 seam/清晰度/对比度，覆盖多场景。
- 参数优化: 网格搜索简洁明确，评分权重突出 SSIM (结构一致性)；PSNR 归一化避免其数值量级干扰。

## 4. 失败与异常处理路径
- 特征不足 (<4) 或 RANSAC 无法估计 → stitch_pair 返回 None → 上层脚本输出“拼接失败”。
- LoFTR 导入失败自动回退 AKAZE，保障最小可用性。
- 预处理与融合中尺寸/掩膜不匹配采取显式形状裁剪与条件检查。
- optimize.py 中异常捕获 (except Exception as e) 记录错误并继续下一个组合，提升鲁棒性。

## 5. 可扩展与改进建议
| 模块 | 当前实现 | 改进方向 |
|------|----------|----------|
| _multiband_blend | 退化为线性融合 | 实现拉普拉斯金字塔多频段处理保留低频平滑+高频细节 |
| refine_translation | 仅扫描 X 方向 | 引入相位相关或互相关快速估计 2D 平移 |
| optimize 搜索 | 穷举网格 | 加入贝叶斯优化 / 进化搜索加速高维调参 |
| 质量评估 | 简单 seam_density | 引入 seam detect (能量最小路径)、曝光/色彩一致性检测 |
| 预处理 | 静态参数 | 根据图像统计自适应调整 CLAHE / 锐化强度 |
| 匹配回退 | AKAZE 单一路径 | 增加 ORB/SIFT 备用结合 RANSAC 过滤 |

## 6. 运行性能与资源
- LoFTR 需 GPU 以保障速度；CPU 下可能显著变慢。fast 模式使用 AKAZE 适合资源受限环境。
- 预处理 CLAHE + 双边滤波在大分辨率下开销较高，可按需关闭 (--no-enhance)。

## 7. 关键函数速查
| 文件 | 函数/方法 | 作用 |
|------|-----------|------|
| stitcher.py | estimate_transform | 预处理+匹配+RANSAC 单应估计 |
| stitcher.py | is_simple_translation | 判定是否为平移场景 |
| stitcher.py | refine_translation | 平移量内容级细化 |
| stitcher.py | stitch_simple_translation | 无透视平移+线性重叠融合 |
| stitcher.py | compute_panorama_size | 计算输出画布及平移矩阵 |
| stitcher.py | blend_images/_linear_blend | 掩膜与距离权重融合 |
| matcher.py | LoFTRMatcher.match | 深度匹配生成稠密关键点 |
| matcher.py | AKAZEMatcher.match | 传统特征匹配+比率测试 |
| preprocessor.py | enhance_water_texture | 多步骤纹理增强管线 |
| evaluator.py | compare_with_ground_truth | 全局客观指标计算与分级 |
| evaluator.py | create_comparison_visualization | 四联可视化输出 |
| optimize.py | optimize_parameters | 网格搜索、打分与报告生成 |
| diagnose.py | analyze_images | 切片定位与重叠/间隙分析 |

## 8. 使用建议总结
- 首选 balanced 预设；若 LoFTR 不可用或稳定性差用 fast (AKAZE)。
- 水面纹理极少时适当降低 --confidence 到 0.3 增加匹配数量。
- 质量不理想先用 diagnose.py 检查切片来源再运行 optimize.py standard 模式。

## 9. 安全与稳定注意
- 输入图像尺寸过大可能导致内存飙升，建议先缩放。
- RANSAC 阈值过高可能接受错误匹配，过低则无法估计；默认 5.0 为折中。
- 多张拼接链式误差累积，可考虑未来引入全局优化 (Bundle Adjustment)。

## 10. 结语
该项目以“智能平移判定 + 可回退特征匹配 + 可视化评估 + 参数优化”构成完整低纹理场景拼接工作流。通过模块化设计，易于替换匹配器、增强器与融合策略，为进一步扩展高级全景/水面监测应用提供良好基础。

(完)
