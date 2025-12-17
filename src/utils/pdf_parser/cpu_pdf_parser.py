"""
纯CPU PDF解析引擎，基于pdfplumber和PyMuPDF
适合本机运行，无GPU依赖
"""

import os
import json
import fitz  # PyMuPDF
from typing import List, Dict, Any, Optional
import logging
from .table_extractor import extract_tables_from_pdf as pdfplumber_extract_tables

logger = logging.getLogger(__name__)

class CPUPDFParser:
    """基于pdfplumber和PyMuPDF的纯CPU PDF解析器"""
    
    def __init__(self):
        """初始化CPU PDF解析器"""
        self.logger = logging.getLogger(__name__)
    
    def parse_pdf(self, pdf_path: str, output_dir: str = None) -> Dict[str, Any]:
        """
        解析PDF文件，提取结构化信息
        
        :param pdf_path: PDF文件路径
        :param output_dir: 输出目录，用于保存中间结果
        :return: 结构化解析结果
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        self.logger.info(f"开始解析PDF文件: {pdf_path}")
        
        # 使用PyMuPDF打开PDF文件
        pdf_document = fitz.open(pdf_path)
        total_pages = len(pdf_document)
        
        # 初始化解析结果
        result = {
            "metadata": {
                "total_pages": total_pages,
                "parsing_engine": "CPUPDFParser (pdfplumber + PyMuPDF)",
                "title": pdf_document.metadata.get("title", ""),
                "author": pdf_document.metadata.get("author", ""),
                "creator": pdf_document.metadata.get("creator", ""),
                "producer": pdf_document.metadata.get("producer", ""),
                "creation_date": pdf_document.metadata.get("creationDate", ""),
                "modification_date": pdf_document.metadata.get("modDate", "")
            },
            "pages": []
        }
        
        # 提取表格数据
        tables_data = pdfplumber_extract_tables(pdf_path)
        
        # 提取每页的内容
        for page_num in range(total_pages):
            page = pdf_document[page_num]
            page_result = {
                "page_number": page_num + 1,
                "elements": [],
                "reading_order": [],
                "text_content": page.get_text(),
                "rotation": page.rotation,
                "dimensions": {
                    "width": page.rect.width,
                    "height": page.rect.height
                }
            }
            
            # 提取文本块
            text_blocks = page.get_text("blocks")
            element_id_counter = 0
            
            # 添加文本元素
            for block in text_blocks:
                if block[6] == 0:  # 文本块类型
                    text = block[4].strip()
                    if text:
                        text_element = {
                            "id": f"element_{page_num+1}_{element_id_counter}",
                            "type": "text",
                            "bbox": [int(coord) for coord in block[:4]],
                            "confidence": 1.0,
                            "page_number": page_num + 1,
                            "content": text,
                            "lines": text.splitlines(),
                            "line_bboxes": []  # PyMuPDF文本块没有逐行坐标信息
                        }
                        page_result["elements"].append(text_element)
                        page_result["reading_order"].append(text_element["id"])
                        element_id_counter += 1
            
            # 添加图像元素
            images = page.get_images(full=True)
            for img_index, img in enumerate(images):
                image_element = {
                    "id": f"element_{page_num+1}_{element_id_counter}",
                    "type": "image",
                    "bbox": [],  # 暂时不提取图像坐标
                    "confidence": 1.0,
                    "page_number": page_num + 1,
                    "path": f"image_{page_num+1}_{img_index}.png",
                    "width": 0,
                    "height": 0
                }
                page_result["elements"].append(image_element)
                page_result["reading_order"].append(image_element["id"])
                element_id_counter += 1
            
            # 添加表格元素
            page_tables = [table for table in tables_data if table["page_num"] == page_num + 1]
            for table in page_tables:
                table_html = self._convert_table_to_html(table["table_data"])
                table_element = {
                    "id": f"element_{page_num+1}_{element_id_counter}",
                    "type": "table",
                    "bbox": [],  # 暂时不提取表格坐标
                    "confidence": table.get("quality_score", 0.5),
                    "page_number": page_num + 1,
                    "content": table_html,
                    "cells": [],  # 简化处理，不提取详细单元格信息
                    "rows": len(table["table_data"]),
                    "cols": len(table["table_data"][0]) if table["table_data"] else 0,
                    "table_array": table["table_data"]
                }
                page_result["elements"].append(table_element)
                page_result["reading_order"].append(table_element["id"])
                element_id_counter += 1
            
            result["pages"].append(page_result)
        
        pdf_document.close()
        
        self.logger.info(f"PDF文件解析完成，共提取 {total_pages} 页")
        return result
    
    def extract_text(self, pdf_path: str, page_numbers: List[int] = None) -> str:
        """
        从PDF文件中提取文本
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :return: 提取的文本内容
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        self.logger.info(f"开始从PDF文件中提取文本: {pdf_path}")
        
        # 使用PyMuPDF打开PDF文件
        pdf_document = fitz.open(pdf_path)
        total_pages = len(pdf_document)
        
        # 确定要提取的页面
        if page_numbers is None:
            pages_to_extract = range(total_pages)
        else:
            # 转换为0-based索引，确保在有效范围内
            pages_to_extract = [page_num - 1 for page_num in page_numbers if 1 <= page_num <= total_pages]
        
        # 提取文本
        text_content = []
        for page_num in pages_to_extract:
            page = pdf_document[page_num]
            text_content.append(page.get_text())
        
        pdf_document.close()
        
        # 合并文本内容
        result = "\n\n".join(text_content)
        self.logger.info(f"文本提取完成，共提取 {len(pages_to_extract)} 页")
        return result
    
    def extract_tables(self, pdf_path: str, page_numbers: List[int] = None) -> List[Dict[str, Any]]:
        """
        从PDF文件中提取表格
        
        :param pdf_path: PDF文件路径
        :param page_numbers: 要提取的页面编号列表，None表示提取所有页面
        :return: 提取的表格列表
        """
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        self.logger.info(f"开始从PDF文件中提取表格: {pdf_path}")
        
        # 使用pdfplumber提取表格
        all_tables = pdfplumber_extract_tables(pdf_path)
        
        # 根据页码过滤表格
        if page_numbers is not None:
            filtered_tables = [table for table in all_tables if table["page_num"] in page_numbers]
        else:
            filtered_tables = all_tables
        
        self.logger.info(f"表格提取完成，共提取 {len(filtered_tables)} 个表格")
        return filtered_tables
    
    def _convert_table_to_html(self, table_data: List[List[str]]) -> str:
        """
        将表格数据转换为HTML格式
        
        :param table_data: 表格数据
        :return: HTML格式的表格
        """
        if not table_data:
            return "<table></table>"
        
        html = ["<table>"]
        
        # 添加表头
        html.append("<thead>")
        html.append("<tr>")
        for cell in table_data[0]:
            html.append(f"<th>{cell}</th>")
        html.append("</tr>")
        html.append("</thead>")
        
        # 添加表体
        html.append("<tbody>")
        for row in table_data[1:]:
            html.append("<tr>")
            for cell in row:
                html.append(f"<td>{cell}</td>")
            html.append("</tr>")
        html.append("</tbody>")
        
        html.append("</table>")
        
        return "".join(html)
    
    def to_json(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为JSON字符串
        
        :param structured_result: 结构化解析结果
        :return: JSON字符串
        """
        return json.dumps(structured_result, ensure_ascii=False, indent=2)
    
    def to_markdown(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为Markdown格式
        
        :param structured_result: 结构化解析结果
        :return: Markdown字符串
        """
        md_content = "# PDF 解析结果\n\n"
        
        # 添加元数据
        md_content += "## 文档元数据\n\n"
        metadata = structured_result["metadata"]
        md_content += f"- 总页数: {metadata['total_pages']}\n"
        md_content += f"- 解析引擎: {metadata['parsing_engine']}\n"
        if metadata['title']:
            md_content += f"- 标题: {metadata['title']}\n"
        if metadata['author']:
            md_content += f"- 作者: {metadata['author']}\n"
        if metadata['creation_date']:
            md_content += f"- 创建日期: {metadata['creation_date']}\n"
        md_content += "\n"
        
        for page in structured_result["pages"]:
            md_content += f"## 第 {page['page_number']} 页\n\n"
            
            # 添加页面文本内容
            if page.get("text_content"):
                md_content += f"{page['text_content']}\n\n"
            
            # 添加表格
            for element in page["elements"]:
                if element["type"] == "table":
                    md_content += f"### 表格\n\n"
                    md_content += f"{element['content']}\n\n"
            
            md_content += "---\n\n"
        
        return md_content
    
    def to_html(self, structured_result: Dict[str, Any]) -> str:
        """
        将结构化结果转换为HTML格式
        
        :param structured_result: 结构化解析结果
        :return: HTML字符串
        """
        html_content = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>PDF 解析结果</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; }
        .page { margin-bottom: 40px; padding: 20px; border: 1px solid #ddd; }
        .title { font-size: 24px; font-weight: bold; margin: 10px 0; }
        .paragraph { margin: 10px 0; line-height: 1.6; }
        .table { margin: 20px 0; border-collapse: collapse; width: 100%; }
        .table td, .table th { border: 1px solid #ddd; padding: 8px; text-align: left; }
        .table th { background-color: #f2f2f2; }
        .image { margin: 20px 0; text-align: center; }
        .header { color: #666; font-size: 14px; margin: 5px 0; }
        .footer { color: #666; font-size: 14px; margin: 5px 0; text-align: right; }
        .list { margin: 10px 0; padding-left: 20px; }
        .metadata { background-color: #f5f5f5; padding: 15px; border-radius: 5px; margin-bottom: 20px; }
        .metadata h2 { margin-top: 0; }
        .page-header { margin-bottom: 15px; border-bottom: 1px solid #ddd; padding-bottom: 10px; }
        .page-number { font-weight: bold; }
    </style>
</head>
<body>
    <h1>PDF 解析结果</h1>
"""
        
        # 添加元数据
        metadata = structured_result["metadata"]
        html_content += "    <div class='metadata'>\n"
        html_content += f"        <h2>文档元数据</h2>\n"
        html_content += f"        <p>总页数: {metadata['total_pages']}</p>\n"
        html_content += f"        <p>解析引擎: {metadata['parsing_engine']}</p>\n"
        if metadata['title']:
            html_content += f"        <p>标题: {metadata['title']}</p>\n"
        if metadata['author']:
            html_content += f"        <p>作者: {metadata['author']}</p>\n"
        if metadata['creation_date']:
            html_content += f"        <p>创建日期: {metadata['creation_date']}</p>\n"
        html_content += "    </div>\n"
        
        for page in structured_result["pages"]:
            html_content += f"    <div class='page'>\n"
            html_content += f"        <div class='page-header'>\n"
            html_content += f"            <h2>第 {page['page_number']} 页</h2>\n"
            html_content += f"        </div>\n"
            
            # 添加页面文本内容
            if page.get("text_content"):
                html_content += f"        <div class='text-content'>\n"
                html_content += f"            <pre>{page['text_content']}</pre>\n"
                html_content += f"        </div>\n"
            
            # 添加表格
            for element in page["elements"]:
                if element["type"] == "table":
                    html_content += f"        <div class='table-container'>\n"
                    html_content += f"            <h3>表格</h3>\n"
                    html_content += f"            {element['content']}\n"
                    html_content += f"        </div>\n"
            
            html_content += f"    </div>\n"
        
        html_content += "</body></html>"
        return html_content
    
    def close(self):
        """关闭并释放资源"""
        self.logger.info("CPU PDF解析器已关闭")
    
    def __del__(self):
        """析构函数，自动关闭资源"""
        self.close()
