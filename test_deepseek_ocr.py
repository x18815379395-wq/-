#!/usr/bin/env python3
"""
测试DeepSeek-OCR解析器的功能
"""

import os
import logging
import sys

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_deepseek_ocr_parser():
    """
    测试DeepSeek-OCR解析器
    """
    try:
        # 添加项目根目录到Python路径
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        from src.utils.pdf_parser.unified_pdf_parser import UnifiedPDFParser
        
        logger.info("正在测试DeepSeek-OCR解析器...")
        
        # 创建统一PDF解析器实例，指定使用DeepSeek引擎
        parser = UnifiedPDFParser(engine="deepseek", use_gpu=False)
        
        # 测试解析器初始化
        logger.info("DeepSeek-OCR解析器初始化成功")
        
        # 测试是否能获取解析器实例
        deepseek_parser = parser._get_parser()
        logger.info(f"成功获取解析器实例: {type(deepseek_parser).__name__}")
        
        # 测试自动检测引擎功能
        # 这里可以根据需要添加实际PDF文件的测试
        logger.info("DeepSeek-OCR解析器测试完成")
        
        return True
        
    except Exception as e:
        logger.error(f"DeepSeek-OCR解析器测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

def test_scanned_pdf_detection():
    """
    测试扫描版PDF检测功能
    """
    try:
        # 添加项目根目录到Python路径
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        
        from src.utils.pdf_parser.unified_pdf_parser import UnifiedPDFParser
        
        logger.info("正在测试扫描版PDF检测功能...")
        
        # 创建统一PDF解析器实例
        parser = UnifiedPDFParser(use_gpu=False)
        
        # 创建一个简单的测试PDF（如果需要）
        # 这里可以添加实际的测试PDF路径
        test_pdf_path = None
        
        if test_pdf_path and os.path.exists(test_pdf_path):
            # 测试自动检测引擎
            engine = parser._auto_detect_engine(test_pdf_path)
            logger.info(f"自动检测到的引擎: {engine}")
        else:
            logger.info("跳过实际PDF检测测试，需要提供测试PDF文件")
        
        logger.info("扫描版PDF检测功能测试完成")
        
        return True
        
    except Exception as e:
        logger.error(f"扫描版PDF检测功能测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    logger.info("开始DeepSeek-OCR集成测试")
    
    # 测试DeepSeek-OCR解析器
    test_deepseek_ocr_parser()
    
    # 测试扫描版PDF检测功能
    test_scanned_pdf_detection()
    
    logger.info("DeepSeek-OCR集成测试完成")
