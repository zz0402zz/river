"""GPU环境诊断"""

import sys

def main():
    print("=" * 50)
    print("GPU 环境诊断")
    print("=" * 50)
    
    try:
        import torch
        print(f"\nPyTorch: {torch.__version__}")
        print(f"CUDA可用: {torch.cuda.is_available()}")
        
        if torch.cuda.is_available():
            print(f"CUDA版本: {torch.version.cuda}")
            for i in range(torch.cuda.device_count()):
                p = torch.cuda.get_device_properties(i)
                print(f"GPU {i}: {p.name} ({p.total_memory/1024**3:.1f}GB)")
            
            # 测试
            x = torch.randn(1000, 1000).cuda()
            torch.mm(x, x)
            print("✓ GPU运算测试通过")
            torch.cuda.empty_cache()
        else:
            print("\n⚠️ CUDA不可用!")
            print("安装GPU版PyTorch:")
            print("pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118")
            
    except ImportError:
        print("✗ PyTorch未安装")
        return 1
    
    try:
        import kornia
        from kornia.feature import LoFTR
        print(f"\nKornia: {kornia.__version__} ✓")
    except ImportError:
        print("\n✗ Kornia未安装: pip install kornia")
    
    return 0 if torch.cuda.is_available() else 1

if __name__ == '__main__':
    sys.exit(main())
