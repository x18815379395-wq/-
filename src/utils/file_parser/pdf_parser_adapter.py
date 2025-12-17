"""
PDF解析器适配器
适配现有的PDF解析功能，使其符合通用文件解析接口
"""

import os
import logging
from typing import Dict, Any, Optional
from src.utils.pdf_parser import get_pdf_parser

logger = logging.getLogger(__name__)


class PDFParserAdapter:
    """
    PDF解析器适配器，将现有的PDF解析功能适配到通用文件解析接口
    """
    
    def __init__(self, use_gpu: bool = False, cache_dir: Optional[str] = None):
        """
        初始化PDF解析器适配器
        
        Args:
            use_gpu: 是否使用GPU加速
            cache_dir: 缓存目录，用于存储解析结果
        """
        self.use_gpu = use_gpu
        self.cache_dir = cache_dir
        self.parser = get_pdf_parser(use_gpu=use_gpu)
        logger.info(f"PDFParserAdapter已初始化，use_gpu={use_gpu}")
    
    def parse(self, file_path: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析PDF文件
        
        Args:
            file_path: PDF文件路径
            output_format: 输出格式，支持json、markdown、html
            
        Returns:
            解析结果
        """
        try:
            logger.info(f"开始解析PDF文件: {file_path}")
            
            # 使用现有的PDF解析器解析文件
            result = self.parser.parse_pdf(file_path)
            
            logger.info(f"PDF文件解析完成: {file_path}")
            
            # 根据输出格式转换结果
            if output_format == 'markdown':
                return self.parser.to_markdown(result)
            elif output_format == 'html':
                return self.parser.to_html(result)
            else:  # 默认返回JSON格式
                return result
        except Exception as e:
            logger.error(f"解析PDF文件失败: {str(e)}")
            raise
    
    def extract_text(self, file_path: str, page_numbers: Optional[list] = None) -> str:
        """
        提取PDF文件中的文本
        
        Args:
            file_path: PDF文件路径
            page_numbers: 要提取的页码列表，None表示提取所有页
            
        Returns:
            提取的文本
        """
        try:
            return self.parser.extract_text(file_path, page_numbers)
        except Exception as e:
            logger.error(f"提取PDF文本失败: {str(e)}")
            raise
    
    def extract_tables(self, file_path: str, page_numbers: Optional[list] = None) -> list:
        """
        提取PDF文件中的表格
        
        Args:
            file_path: PDF文件路径
            page_numbers: 要提取的页码列表，None表示提取所有页
            
        Returns:
            提取的表格列表
        """
        try:
            return self.parser.extract_tables(file_path, page_numbers)
        except Exception as e:
            logger.error(f"提取PDF表格失败: {str(e)}")
            raise
