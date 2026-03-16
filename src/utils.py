"""工具函数模块"""

import sys
import time


class ProgressBar:
    """简单的进度条"""
    
    def __init__(self, total: int, prefix: str = '', length: int = 40):
        self.total = total
        self.prefix = prefix
        self.length = length
        self.current = 0
        self.start_time = time.time()
    
    def update(self, step: int = 1, suffix: str = ''):
        self.current += step
        percent = self.current / self.total
        filled = int(self.length * percent)
        bar = '█' * filled + '░' * (self.length - filled)
        
        elapsed = time.time() - self.start_time
        eta = elapsed / percent - elapsed if percent > 0 else 0
        
        sys.stdout.write(f'\r{self.prefix} |{bar}| {percent*100:.1f}% ETA: {eta:.1f}s {suffix}')
        sys.stdout.flush()
        
        if self.current >= self.total:
            print()  # 换行
    
    def finish(self):
        self.current = self.total
        self.update(0)


def print_step(step: int, total: int, message: str):
    """打印步骤信息"""
    print(f"\n[{step}/{total}] {message}")
