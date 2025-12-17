"""
Markdown文件解析器
负责解析Markdown文件，提取结构化数据
"""

import os
import logging
import re
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class MarkdownParser:
    """
    Markdown文件解析器，用于解析Markdown文件并提取结构化数据
    """
    
    def __init__(self):
        """
        初始化Markdown解析器
        """
        logger.info("MarkdownParser已初始化")
    
    def parse(self, file_path: str, output_format: str = 'json') -> Dict[str, Any]:
        """
        解析Markdown文件
        
        Args:
            file_path: Markdown文件路径
            output_format: 输出格式，支持json、markdown
            
        Returns:
            解析结果，包含Markdown的结构化数据
        """
        try:
            logger.info(f"开始解析Markdown文件: {file_path}")
            
            # 读取Markdown文件内容
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 解析Markdown内容
            parsed_content = {
                'file_info': {
                    'filename': os.path.basename(file_path)
                },
                'raw_content': content,
                'structure': self._parse_markdown_structure(content)
            }
            
            logger.info(f"Markdown文件解析完成: {file_path}")
            
            if output_format == 'markdown':
                return content
            else:  # 默认返回JSON格式
                return parsed_content
        except Exception as e:
            logger.error(f"解析Markdown文件失败: {str(e)}")
            raise
    
    def _parse_markdown_structure(self, content: str) -> Dict[str, Any]:
        """
        解析Markdown内容的结构
        
        Args:
            content: Markdown内容
            
        Returns:
            Markdown结构解析结果
        """
        # 提取标题
        headings = self._extract_headings(content)
        
        # 提取段落
        paragraphs = self._extract_paragraphs(content)
        
        # 提取列表
        lists = self._extract_lists(content)
        
        # 提取代码块
        code_blocks = self._extract_code_blocks(content)
        
        # 提取表格
        tables = self._extract_tables(content)
        
        return {
            'headings': headings,
            'paragraphs': paragraphs,
            'lists': lists,
            'code_blocks': code_blocks,
            'tables': tables
        }
    
    def _extract_headings(self, content: str) -> List[Dict[str, Any]]:
        """
        提取Markdown中的标题
        
        Args:
            content: Markdown内容
            
        Returns:
            标题列表
        """
        headings = []
        # 匹配#开头的标题
        heading_pattern = re.compile(r'^(#{1,6})\s+(.*)$', re.MULTILINE)
        matches = heading_pattern.findall(content)
        
        for match in matches:
            level = len(match[0])
            text = match[1].strip()
            headings.append({
                'level': level,
                'text': text
            })
        
        return headings
    
    def _extract_paragraphs(self, content: str) -> List[str]:
        """
        提取Markdown中的段落
        
        Args:
            content: Markdown内容
            
        Returns:
            段落列表
        """
        # 先移除各种块级元素
        # 移除标题
        temp_content = re.sub(r'^(#{1,6})\s+(.*)$', '', content, flags=re.MULTILINE)
        # 移除列表
        temp_content = re.sub(r'^([*+-]|\d+\.)\s+', '', temp_content, flags=re.MULTILINE)
        # 移除代码块
        temp_content = re.sub(r'```[\s\S]*?```', '', temp_content)
        # 移除表格
        temp_content = re.sub(r'\|.*\|\n\|[-:]+\|[-:|]+\|\n(\|.*\|\n)*', '', temp_content)
        # 移除空行
        paragraphs = [p.strip() for p in temp_content.split('\n\n') if p.strip()]
        
        return paragraphs
    
    def _extract_lists(self, content: str) -> List[Dict[str, Any]]:
        """
        提取Markdown中的列表
        
        Args:
            content: Markdown内容
            
        Returns:
            列表列表
        """
        lists = []
        
        # 匹配无序列表
        ul_pattern = re.compile(r'^([*+-])\s+(.*)$', re.MULTILINE)
        ul_matches = ul_pattern.findall(content)
        if ul_matches:
            lists.append({
                'type': 'unordered',
                'items': [match[1].strip() for match in ul_matches]
            })
        
        # 匹配有序列表
        ol_pattern = re.compile(r'^(\d+)\.\s+(.*)$', re.MULTILINE)
        ol_matches = ol_pattern.findall(content)
        if ol_matches:
            lists.append({
                'type': 'ordered',
                'items': [match[1].strip() for match in ol_matches]
            })
        
        return lists
    
    def _extract_code_blocks(self, content: str) -> List[Dict[str, Any]]:
        """
        提取Markdown中的代码块
        
        Args:
            content: Markdown内容
            
        Returns:
            代码块列表
        """
        code_blocks = []
        # 匹配```开头和结尾的代码块
        code_pattern = re.compile(r'```(\w*)\n([\s\S]*?)```', re.MULTILINE)
        matches = code_pattern.findall(content)
        
        for match in matches:
            language = match[0] if match[0] else 'plaintext'
            code = match[1]
            code_blocks.append({
                'language': language,
                'code': code
            })
        
        return code_blocks
    
    def _extract_tables(self, content: str) -> List[Dict[str, Any]]:
        """
        提取Markdown中的表格
        
        Args:
            content: Markdown内容
            
        Returns:
            表格列表
        """
        tables = []
        # 匹配Markdown表格
        table_pattern = re.compile(r'(?:\|.*\|\n){2,}', re.MULTILINE)
        table_matches = table_pattern.findall(content)
        
        for table_match in table_matches:
            lines = [line.strip() for line in table_match.strip().split('\n') if line.strip()]
            if len(lines) < 2:  # 至少需要表头和分隔线
                continue
            
            # 解析表头
            headers = [h.strip() for h in lines[0].split('|') if h.strip()]
            
            # 解析数据行
            data = []
            for line in lines[2:]:  # 跳过表头和分隔线
                row = [cell.strip() for cell in line.split('|') if cell.strip()]
                if len(row) == len(headers):
                    data.append(dict(zip(headers, row)))
            
            tables.append({
                'headers': headers,
                'data': data
            })
        
        return tables
    
    def extract_text(self, file_path: str) -> str:
        """
        提取Markdown文件中的纯文本
        
        Args:
            file_path: Markdown文件路径
            
        Returns:
            纯文本内容
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # 移除Markdown标记
            # 移除标题标记
            plain_text = re.sub(r'^#{1,6}\s+', '', content, flags=re.MULTILINE)
            # 移除列表标记
            plain_text = re.sub(r'^([*+-]|\d+\.)\s+', '', plain_text, flags=re.MULTILINE)
            # 移除代码块
            plain_text = re.sub(r'```[\s\S]*?```', '', plain_text)
            # 移除表格
            plain_text = re.sub(r'\|.*\|\n\|[-:]+\|[-:|]+\|\n(\|.*\|\n)*', '', plain_text)
            # 移除链接和图片
            plain_text = re.sub(r'!\[.*?\]\(.*?\)', '', plain_text)
            plain_text = re.sub(r'\[.*?\]\(.*?\)', '', plain_text)
            # 移除加粗和斜体
            plain_text = re.sub(r'\*{1,3}(.*?)\*{1,3}', r'\1', plain_text)
            plain_text = re.sub(r'_{1,3}(.*?)_{1,3}', r'\1', plain_text)
            
            return plain_text.strip()
        except Exception as e:
            logger.error(f"提取Markdown纯文本失败: {str(e)}")
            raise
