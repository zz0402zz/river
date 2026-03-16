# ...existing code...

class ImagePreprocessor:
    # ...existing code...
    
    def preprocess(self, image):
        """预处理图像"""
        # ...existing code...
        
        # 针对窄条图像增强对比度和特征
        h, w = processed.shape[:2]
        if w < 200:
            # 极窄图像（<100px）使用更强的增强
            if w < 100:
                print(f"  检测到极窄图像(宽={w}px)，应用强化CLAHE增强")
                clip_limit = 4.0
                tile_size = (4, 4)
            else:
                print(f"  检测到窄条图像(宽={w}px)，应用CLAHE增强")
                clip_limit = 3.0
                tile_size = (8, 8)
            
            if len(processed.shape) == 3:
                # 彩色图像：转LAB空间只增强L通道
                lab = cv2.cvtColor(processed, cv2.COLOR_BGR2LAB)
                l, a, b = cv2.split(lab)
                clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
                l = clahe.apply(l)
                processed = cv2.cvtColor(cv2.merge([l,a,b]), cv2.COLOR_LAB2BGR)
            else:
                # 灰度图直接CLAHE
                clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_size)
                processed = clahe.apply(processed)
            
            # 对极窄图像额外应用锐化以增强边缘特征
            if w < 100:
                kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
                processed = cv2.filter2D(processed, -1, kernel)
                print(f"  应用锐化滤波器增强边缘特征")
        
        # ...existing code...
        
        return processed  # 保持原有返回逻辑
