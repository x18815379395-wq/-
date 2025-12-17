"""
JSON文件解析器
负责解析JSON文件，提取结构化数据
"""

import os
import logging
import json
import re
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class JSONParser:
    """
    JSON文件解析器，用于解析JSON文件并提取结构化数据
    """
    
    def __init__(self):
        """
        初始化JSON解析器
        """
        logger.info("JSONParser已初始化")
    
    def parse(self, file_path: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析JSON文件
        
        Args:
            file_path: JSON文件路径
            output_format: 输出格式，支持json
            
        Returns:
            解析结果，包含JSON的结构化数据
        """
        try:
            logger.info(f"开始解析JSON文件: {file_path}")
            
            # 读取JSON文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析JSON内容
            parsed_data = json.loads(content)
            
            # 构建结果
            result = {
                'file_info': {
                    'filename': os.path.basename(file_path)
                },
                'data': parsed_data
            }
            
            logger.info(f"JSON文件解析完成: {file_path}")
            
            return result
        except json.JSONDecodeError as e:
            logger.error(f"JSON格式错误: {str(e)}")
            raise ValueError(f"JSON格式错误: {str(e)}") from e
        except Exception as e:
            logger.error(f"解析JSON文件失败: {str(e)}")
            raise
    
    def extract_data(self, file_path: str, path: Optional[str] = None) -> Any:
        """
        从JSON文件中提取指定路径的数据
        
        Args:
            file_path: JSON文件路径
            path: 数据路径，使用点分隔，如"data.results[0].name"
            
        Returns:
            提取的数据
        """
        try:
            logger.info(f"从JSON文件中提取数据: {file_path}, 路径: {path}")
            
            # 解析JSON文件
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 如果没有指定路径，返回整个数据
            if not path:
                return data
            
            # 解析路径并提取数据
            current = data
            # 处理数组索引，如"results[0]" -> "results", "0"
            path_parts = re.split(r'\.|\[(\d+)\]', path) 
            # 过滤掉空字符串
            path_parts = [part for part in path_parts if part]
            
            for part in path_parts:
                if part.isdigit():
                    # 数组索引
                    current = current[int(part)]
                else:
                    # 对象属性
                    current = current[part]
            
            logger.info(f"数据提取完成: {file_path}, 路径: {path}")
            
            return current
        except KeyError as e:
            logger.error(f"JSON路径不存在: {str(e)}")
            raise ValueError(f"JSON路径不存在: {str(e)}") from e
        except IndexError as e:
            logger.error(f"JSON数组索引越界: {str(e)}")
            raise ValueError(f"JSON数组索引越界: {str(e)}") from e
        except Exception as e:
            logger.error(f"从JSON文件提取数据失败: {str(e)}")
            raise
    
    def validate_json(self, file_path: str) -> bool:
        """
        验证JSON文件格式是否正确
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            如果JSON格式正确返回True，否则返回False
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                json.load(f)
            return True
        except json.JSONDecodeError:
            return False
        except Exception:
            return False
    
    def get_json_structure(self, file_path: str) -> Dict[str, Any]:
        """
        获取JSON文件的结构
        
        Args:
            file_path: JSON文件路径
            
        Returns:
            JSON结构描述
        """
        try:
            logger.info(f"获取JSON文件结构: {file_path}")
            
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            structure = self._describe_json_structure(data)
            
            logger.info(f"JSON文件结构获取完成: {file_path}")
            
            return structure
        except Exception as e:
            logger.error(f"获取JSON文件结构失败: {str(e)}")
            raise
    
    def _describe_json_structure(self, data: Any, level: int = 0) -> Dict[str, Any]:
        """
        递归描述JSON数据结构
        
        Args:
            data: JSON数据
            level: 当前递归级别
            
        Returns:
            结构描述
        """
        if isinstance(data, dict):
            structure = {
                'type': 'object',
                'properties': {}
            }
            for key, value in data.items():
                structure['properties'][key] = self._describe_json_structure(value, level + 1)
            return structure
        elif isinstance(data, list):
            if not data:
                return {
                    'type': 'array',
                    'items': 'empty'
                }
            # 描述数组中第一个元素的结构
            item_structure = self._describe_json_structure(data[0], level + 1)
            return {
                'type': 'array',
                'items': item_structure,
                'count': len(data)
            }
        elif isinstance(data, str):
            return {
                'type': 'string',
                'length': len(data)
            }
        elif isinstance(data, int):
            return {
                'type': 'integer'
            }
        elif isinstance(data, float):
            return {
                'type': 'number'
            }
        elif isinstance(data, bool):
            return {
                'type': 'boolean'
            }
        elif data is None:
            return {
                'type': 'null'
            }
        else:
            return {
                'type': 'unknown'
            }
