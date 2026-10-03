"""涌潮图像拼接工具包。

顶层包保持轻量，避免在只使用纯 Python 子模块时立即导入 OpenCV。
"""

__version__ = "1.0.0"
__all__ = [
    'TidalStitcher', 'create_stitcher', 'resolve_stitcher_config',
    'FeatureMatcher', 'LoFTRMatcher', 'AKAZEMatcher', 'create_matcher',
    'ImagePreprocessor', 'create_preprocessor',
    'StitchingEvaluator', 'create_evaluator',
]

_EXPORT_MODULES = {
    'TidalStitcher': 'stitcher',
    'create_stitcher': 'stitcher',
    'resolve_stitcher_config': 'stitcher',
    'FeatureMatcher': 'matcher',
    'LoFTRMatcher': 'matcher',
    'AKAZEMatcher': 'matcher',
    'create_matcher': 'matcher',
    'ImagePreprocessor': 'preprocessor',
    'create_preprocessor': 'preprocessor',
    'StitchingEvaluator': 'evaluator',
    'create_evaluator': 'evaluator',
}


def __getattr__(name):
    """按需导入 OpenCV 相关对象。"""
    if name not in _EXPORT_MODULES:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

    module_name = _EXPORT_MODULES[name]
    module = __import__(f"{__name__}.{module_name}", fromlist=[name])
    value = getattr(module, name)
    globals()[name] = value
    return value
