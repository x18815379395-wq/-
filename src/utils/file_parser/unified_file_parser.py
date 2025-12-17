"""
统一文件解析器
根据文件类型自动选择合适的解析器，提供统一的解析接口
"""

import os
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)


class UnifiedFileParser:
    """
    统一文件解析器，根据文件类型自动选择合适的解析器
    """
    
    def __init__(self, use_gpu: bool = False, cache_dir: Optional[str] = None):
        """
        初始化统一文件解析器
        
        Args:
            use_gpu: 是否使用GPU加速（仅对PDF解析有效）
            cache_dir: 缓存目录，用于存储解析结果
        """
        self.use_gpu = use_gpu
        self.cache_dir = cache_dir
        self.parsers = {}
        self._initialize_parsers()
        
    def _initialize_parsers(self):
        """
        初始化各种文件类型的解析器
        """
        try:
            from .pdf_parser_adapter import PDFParserAdapter
            self.parsers['pdf'] = PDFParserAdapter(use_gpu=self.use_gpu, cache_dir=self.cache_dir)
            logger.info("PDF解析器已初始化")
        except ImportError as e:
            logger.warning(f"PDF解析器初始化失败: {str(e)}")
        
        try:
            from .excel_parser import ExcelParser
            self.parsers['xlsx'] = ExcelParser()
            self.parsers['xls'] = ExcelParser()
            logger.info("Excel解析器已初始化")
        except ImportError as e:
            logger.warning(f"Excel解析器初始化失败: {str(e)}")
        
        try:
            from .markdown_parser import MarkdownParser
            self.parsers['md'] = MarkdownParser()
            self.parsers['markdown'] = MarkdownParser()
            logger.info("Markdown解析器已初始化")
        except ImportError as e:
            logger.warning(f"Markdown解析器初始化失败: {str(e)}")
        
        try:
            from .json_parser import JSONParser
            self.parsers['json'] = JSONParser()
            logger.info("JSON解析器已初始化")
        except ImportError as e:
            logger.warning(f"JSON解析器初始化失败: {str(e)}")
    
    def get_parser_for_file(self, file_path: str) -> Optional[Any]:
        """
        根据文件路径获取合适的解析器
        
        Args:
            file_path: 文件路径
            
        Returns:
            合适的解析器实例，或None如果不支持该文件类型
        """
        ext = os.path.splitext(file_path)[1].lower().lstrip('.')
        parser = self.parsers.get(ext)
        if not parser:
            logger.error(f"不支持的文件类型: {ext}")
        return parser
    
    def parse_file(self, file_path: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析文件，根据文件类型自动选择合适的解析器
        
        Args:
            file_path: 文件路径
            output_format: 输出格式，支持json、markdown、html
            
        Returns:
            解析结果
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        
        parser = self.get_parser_for_file(file_path)
        if not parser:
            raise ValueError(f"不支持的文件类型: {os.path.splitext(file_path)[1]}")
        
        return parser.parse(file_path, output_format)
    
    def to_markdown(self, parsed_result: Dict[str, Any]) -> str:
        """
        将解析结果转换为Markdown格式
        
        Args:
            parsed_result: 解析结果
            
        Returns:
            Markdown格式的字符串
        """
        # 检查解析结果中是否包含markdown转换方法
        if hasattr(parsed_result, 'to_markdown'):
            return parsed_result.to_markdown()
        
        # 通用转换逻辑
        import json
        return f"# 文件解析结果\n\n```json\n{json.dumps(parsed_result, ensure_ascii=False, indent=2)}\n```"
    
    def to_html(self, parsed_result: Dict[str, Any]) -> str:
        """
        将解析结果转换为HTML格式
        
        Args:
            parsed_result: 解析结果
            
        Returns:
            HTML格式的字符串
        """
        # 检查解析结果中是否包含html转换方法
        if hasattr(parsed_result, 'to_html'):
            return parsed_result.to_html()
        
        # 通用转换逻辑
        import json
        return f"<h1>文件解析结果</h1>\n<pre>{json.dumps(parsed_result, ensure_ascii=False, indent=2)}</pre>"


def get_file_parser(use_gpu: bool = False, cache_dir: Optional[str] = None) -> UnifiedFileParser:
    """
    获取文件解析器实例
    
    Args:
        use_gpu: 是否使用GPU加速（仅对PDF解析有效）
        cache_dir: 缓存目录，用于存储解析结果
        
    Returns:
        UnifiedFileParser实例
    """
    return UnifiedFileParser(use_gpu=use_gpu, cache_dir=cache_dir)
