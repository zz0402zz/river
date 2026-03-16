# ...existing code...

class LoFTRMatcher(BaseMatcher):
    def __init__(self, model_type='outdoor', device='cpu'):
        # ...existing code...
        self.conf_thresh = 0.25  # 进一步降低默认阈值
    
    # ...existing code...
    
    def match(self, img1, img2):
        """匹配两张图像"""
        # ...existing code...
        
        # 修改：置信度过滤部分
        conf_mask = batch['confidence'] > self.conf_thresh
        pts1 = batch['keypoints0'][conf_mask].cpu().numpy()
        pts2 = batch['keypoints1'][conf_mask].cpu().numpy()
        
        print(f"LoFTR找到 {len(pts1)} 个匹配点 (conf>{self.conf_thresh})")
        
        # 动态降低阈值
        if len(pts1) < 4:
            print(f"警告: 匹配点过少(<4)，尝试降低阈值到0.15")
            conf_mask = batch['confidence'] > 0.15
            pts1 = batch['keypoints0'][conf_mask].cpu().numpy()
            pts2 = batch['keypoints1'][conf_mask].cpu().numpy()
            print(f"  降低后: {len(pts1)} 个匹配点")
            
            if len(pts1) < 4:
                # 最后尝试0.1
                print(f"  再次降低阈值到0.1")
                conf_mask = batch['confidence'] > 0.1
                pts1 = batch['keypoints0'][conf_mask].cpu().numpy()
                pts2 = batch['keypoints1'][conf_mask].cpu().numpy()
                print(f"  最终: {len(pts1)} 个匹配点")
                
                if len(pts1) < 4:
                    print(f"错误: 置信度过滤后匹配点不足 (<4)")
                    return None
        
        return pts1, pts2
