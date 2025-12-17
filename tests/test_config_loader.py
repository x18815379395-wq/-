"""
测试文件
用于测试系统的各个模块
"""

import unittest
import os
import sys

# 添加src目录到Python路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from utils.config_loader import ConfigLoader


class TestConfigLoader(unittest.TestCase):
    def test_load_config(self):
        """测试配置加载功能"""
        # 使用自动查找功能，不提供具体路径
        config = ConfigLoader.load_config()
        
        # 检查是否有data_sources配置
        self.assertIn('data_sources', config)
        
        # 检查是否有report配置
        self.assertIn('report', config)
        
        # 检查是否有analysis配置
        self.assertIn('analysis', config)


if __name__ == '__main__':
    unittest.main()