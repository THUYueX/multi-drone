#!/home/wumengyu/anaconda3/envs/drone/bin/python
# -*- coding: utf-8 -*-

import numpy as np
from geometry_msgs.msg import Twist
import rospy

class DRLAgent:
    def __init__(self, ns):
        self.ns = ns
        # 决策参数 - 调整阈值
        self.danger_threshold = 300.0  # 增加阈值
        self.safe_threshold = 3.0
        
        rospy.loginfo(f"[{self.ns}] DRL Agent initialized")
        
    def make_decision(self, depth_map):
        """
        基于深度图做出决策
        返回: 速度指令 Twist
        """
        if depth_map is None:
            rospy.logwarn(f"[{self.ns}] No depth map available")
            return self._create_twist(0, 0, 0)  # 悬停
        
        try:
            # 打印深度图统计信息
            depth_min = np.min(depth_map)
            depth_max = np.max(depth_map)
            depth_mean = np.mean(depth_map)
            self.danger_threshold = depth_mean * 0.5
            
            rospy.loginfo(f"[{self.ns}] Depth map - min:{depth_min:.2f}, max:{depth_max:.2f}, mean:{depth_mean:.2f}")

            # 分区域分析
            height, width = depth_map.shape
            left_region = depth_map[:, :width // 3]
            center_region = depth_map[:, width // 3: 2 * width // 3]
            right_region = depth_map[:, 2 * width // 3:]

            # 计算每个区域的平均深度
            left_depth = np.mean(left_region)
            center_depth = np.mean(center_region)
            right_depth = np.mean(right_region)

            rospy.loginfo(f"[{self.ns}] Regions - Center:{center_depth:.2f}, Left:{left_depth:.2f}, Right:{right_depth:.2f}")

            # 决策逻辑 - 总是选择最安全的方向
            depths = {
                'center': center_depth,
                'left': left_depth, 
                'right': right_depth
            }

            # 找到深度值最大的方向（最安全的方向）
            best_direction = max(depths, key=depths.get)
            best_depth = depths[best_direction]

            if best_depth > self.danger_threshold:
                if best_direction == 'center':
                    rospy.loginfo(f"[{self.ns}] DECISION - Forward (center safest: {best_depth:.2f})")
                    return self._create_twist(0.1, 0, 0)
                elif best_direction == 'left':
                    rospy.loginfo(f"[{self.ns}] DECISION - Left (left safest: {best_depth:.2f})")
                    return self._create_twist(0, 0.1, 0)
                else:  # right
                    rospy.loginfo(f"[{self.ns}] DECISION - Right (right safest: {best_depth:.2f})")
                    return self._create_twist(0, -0.1, 0)
            else:
                # 所有方向都不安全，后退
                rospy.loginfo(f"[{self.ns}] DECISION - Backward (all unsafe, best: {best_depth:.2f})")
                return self._create_twist(-0.1, 0, 0)  # 低速后退
                
        except Exception as e:
            rospy.logerr(f"[{self.ns}] Decision making error: {e}")
            return self._create_twist(0, 0, 0)
    
    def _create_twist(self, linear_x, linear_y, angular_z):
        """创建速度指令"""
        cmd_vel = Twist()
        cmd_vel.linear.x = linear_x
        cmd_vel.linear.y = linear_y
        cmd_vel.angular.z = angular_z
        return cmd_vel
    
    def get_depth_features(self, depth_map):
        """提取深度图特征(为后续DRL准备)"""
        if depth_map is None:
            return None
            
        height, width = depth_map.shape
        
        # 分区域特征
        regions = [
            depth_map[:height//2, :width//3],        # 左前
            depth_map[:height//2, width//3:2*width//3],  # 前中
            depth_map[:height//2, 2*width//3:],      # 右前
            depth_map[height//2:, :width//3],        # 左后  
            depth_map[height//2:, width//3:2*width//3],  # 后中
            depth_map[height//2:, 2*width//3:]       # 右后
        ]
        
        features = {
            'region_means': [np.mean(region) for region in regions],
            'min_depth': np.min(depth_map),
            'max_depth': np.max(depth_map),
            'mean_depth': np.mean(depth_map)
        }
        
        return features