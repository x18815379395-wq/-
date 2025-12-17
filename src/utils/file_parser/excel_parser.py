"""
Excel文件解析器
负责解析Excel文件，提取结构化数据
"""

import os
import logging
import pandas as pd
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class ExcelParser:
    """
    Excel文件解析器，用于解析Excel文件并提取结构化数据
    """
    
    def __init__(self):
        """
        初始化Excel解析器
        """
        logger.info("ExcelParser已初始化")
    
    def parse(self, file_path: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析Excel文件
        
        Args:
            file_path: Excel文件路径
            output_format: 输出格式，支持json
            
        Returns:
            解析结果，包含所有工作表的数据
        """
        try:
            logger.info(f"开始解析Excel文件: {file_path}")
            
            # 读取Excel文件
            excel_file = pd.ExcelFile(file_path)
            
            # 获取所有工作表名称
            sheet_names = excel_file.sheet_names
            logger.info(f"Excel文件包含工作表: {sheet_names}")
            
            # 解析每个工作表
            result = {
                'file_info': {
                    'filename': os.path.basename(file_path),
                    'sheet_count': len(sheet_names)
                },
                'sheets': {}
            }
            
            for sheet_name in sheet_names:
                # 读取工作表数据
                df = excel_file.parse(sheet_name)
                
                # 转换为字典格式
                sheet_data = {
                    'name': sheet_name,
                    'rows': len(df),
                    'columns': len(df.columns),
                    'headers': list(df.columns),
                    'data': df.to_dict(orient='records')
                }
                
                result['sheets'][sheet_name] = sheet_data
            
            logger.info(f"Excel文件解析完成: {file_path}")
            
            return result
        except Exception as e:
            logger.error(f"解析Excel文件失败: {str(e)}")
            raise
    
    def get_sheet_names(self, file_path: str) -> List[str]:
        """
        获取Excel文件中的所有工作表名称
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            工作表名称列表
        """
        try:
            excel_file = pd.ExcelFile(file_path)
            return excel_file.sheet_names
        except Exception as e:
            logger.error(f"获取Excel工作表名称失败: {str(e)}")
            raise
    
    def parse_sheet(self, file_path: str, sheet_name: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析Excel文件中的指定工作表
        
        Args:
            file_path: Excel文件路径
            sheet_name: 工作表名称
            output_format: 输出格式，支持json
            
        Returns:
            工作表解析结果
        """
        try:
            logger.info(f"开始解析Excel工作表: {sheet_name} 来自文件: {file_path}")
            
            # 读取指定工作表
            df = pd.read_excel(file_path, sheet_name=sheet_name)
            
            # 转换为字典格式
            result = {
                'sheet_info': {
                    'name': sheet_name,
                    'rows': len(df),
                    'columns': len(df.columns)
                },
                'headers': list(df.columns),
                'data': df.to_dict(orient='records')
            }
            
            logger.info(f"Excel工作表解析完成: {sheet_name}")
            
            return result
        except Exception as e:
            logger.error(f"解析Excel工作表失败: {str(e)}")
            raise
    
    def extract_tables(self, file_path: str) -> Dict[str, Any]:
        """
        从Excel文件中提取所有表格数据
        
        Args:
            file_path: Excel文件路径
            
        Returns:
            包含所有表格数据的字典
        """
        # Excel文件本身就是表格数据，直接调用parse方法
        return self.parse(file_path)
