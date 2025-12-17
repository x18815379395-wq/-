"""
表格处理模块
用于优化表格结构化结果，支持跨页续表和精确的行列定位
"""

import os
import json
from typing import List, Dict, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class TableProcessor:
    """表格处理器，用于优化表格结构化结果"""
    
    def __init__(self):
        """初始化表格处理器"""
        self.tables = []
        self.current_table_id = 0
    
    def process_tables(self, pdf_structure: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        处理PDF解析结果中的所有表格
        
        :param pdf_structure: PDF解析结果
        :return: 处理后的表格列表
        """
        logger.info("开始处理表格结构化结果")
        
        # 1. 提取所有表格
        all_tables = self._extract_all_tables(pdf_structure)
        
        # 2. 处理跨页续表
        processed_tables = self._handle_cross_page_tables(all_tables)
        
        # 3. 优化表格结构化结果
        optimized_tables = [self._optimize_table_structure(table) for table in processed_tables]
        
        logger.info(f"表格处理完成，共处理 {len(optimized_tables)} 个表格")
        
        return optimized_tables
    
    def _extract_all_tables(self, pdf_structure: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        从PDF解析结果中提取所有表格
        
        :param pdf_structure: PDF解析结果
        :return: 表格列表
        """
        tables = []
        
        for page in pdf_structure.get("pages", []):
            page_num = page.get("page_number", 0)
            
            for element in page.get("elements", []):
                if element.get("type") == "table":
                    # 添加页码信息
                    table = element.copy()
                    table["page_number"] = page_num
                    tables.append(table)
        
        logger.info(f"共提取到 {len(tables)} 个表格元素")
        return tables
    
    def _handle_cross_page_tables(self, tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        处理跨页续表
        
        :param tables: 表格列表
        :return: 合并跨页续表后的表格列表
        """
        if len(tables) <= 1:
            return tables
        
        merged_tables = []
        i = 0
        
        while i < len(tables):
            current_table = tables[i]
            current_page = current_table.get("page_number", 0)
            
            # 检查是否存在跨页续表
            if i + 1 < len(tables):
                next_table = tables[i + 1]
                next_page = next_table.get("page_number", 0)
                
                # 如果下一页有表格，且页码连续，尝试合并
                if next_page == current_page + 1:
                    # 检查是否为续表（通过表格内容判断）
                    if self._is_continuation_table(current_table, next_table):
                        logger.info(f"合并第 {current_page} 页和第 {next_page} 页的跨页续表")
                        merged_table = self._merge_cross_page_tables(current_table, next_table)
                        merged_tables.append(merged_table)
                        i += 2  # 跳过下一个表格
                        continue
            
            # 不是续表，直接添加
            merged_tables.append(current_table)
            i += 1
        
        return merged_tables
    
    def _is_continuation_table(self, table1: Dict[str, Any], table2: Dict[str, Any]) -> bool:
        """
        判断两个表格是否为跨页续表
        
        :param table1: 前一页表格
        :param table2: 后一页表格
        :return: 是否为续表
        """
        # 简单的判断逻辑：检查表格列数是否相同
        # 更复杂的逻辑可以考虑表格内容的连续性
        cols1 = table1.get("cols", 0)
        cols2 = table2.get("cols", 0)
        
        return cols1 == cols2 and cols1 > 1
    
    def _merge_cross_page_tables(self, table1: Dict[str, Any], table2: Dict[str, Any]) -> Dict[str, Any]:
        """
        合并跨页续表
        
        :param table1: 前一页表格
        :param table2: 后一页表格
        :return: 合并后的表格
        """
        # 合并表格数组
        table_array1 = table1.get("table_array", [])
        table_array2 = table2.get("table_array", [])
        
        # 合并HTML内容
        html1 = table1.get("content", "")
        html2 = table2.get("content", "")
        merged_html = html1.replace("</table>", "") + html2.replace("<table>", "")
        
        # 合并单元格信息
        cells1 = table1.get("cells", [])
        cells2 = table2.get("cells", [])
        merged_cells = cells1 + cells2
        
        # 更新行数
        merged_rows = len(table_array1) + len(table_array2)
        merged_cols = table1.get("cols", 0)
        
        # 合并bbox（取并集）
        bbox1 = table1.get("bbox", [])
        bbox2 = table2.get("bbox", [])
        merged_bbox = [
            min(bbox1[0], bbox2[0]),
            min(bbox1[1], bbox2[1]),
            max(bbox1[2], bbox2[2]),
            max(bbox1[3], bbox2[3])
        ]
        
        # 创建合并后的表格
        merged_table = table1.copy()
        merged_table["table_array"] = table_array1 + table_array2
        merged_table["content"] = merged_html
        merged_table["cells"] = merged_cells
        merged_table["rows"] = merged_rows
        merged_table["bbox"] = merged_bbox
        merged_table["pages"] = [table1.get("page_number"), table2.get("page_number")]
        
        return merged_table
    
    def _optimize_table_structure(self, table: Dict[str, Any]) -> Dict[str, Any]:
        """
        优化表格结构化结果
        
        :param table: 原始表格
        :return: 优化后的表格
        """
        # 1. 提取表头信息
        table_array = table.get("table_array", [])
        if table_array:
            table["header"] = table_array[0]  # 假设第一行为表头
        
        # 2. 识别表格类型（财务报表/普通表格）
        table["table_type"] = self._identify_table_type(table)
        
        # 3. 提取期间信息（针对财务报表）
        if table["table_type"] == "financial":
            table["periods"] = self._extract_periods_from_table(table)
        
        # 4. 优化单元格定位
        table["cells_with_position"] = self._optimize_cell_positions(table)
        
        return table
    
    def _identify_table_type(self, table: Dict[str, Any]) -> str:
        """
        识别表格类型
        
        :param table: 表格
        :return: 表格类型（financial/normal）
        """
        table_array = table.get("table_array", [])
        if not table_array:
            return "normal"
        
        # 检查是否包含财务报表关键词
        financial_keywords = [
            "资产", "负债", "所有者权益", "利润", "收入", "成本", "费用",
            "现金流量", "期末", "期初", "本期", "上期", "余额", "净额"
        ]
        
        # 检查表头和前几行
        check_rows = min(5, len(table_array))
        for row in table_array[:check_rows]:
            for cell in row:
                if any(keyword in cell for keyword in financial_keywords):
                    return "financial"
        
        return "normal"
    
    def _extract_periods_from_table(self, table: Dict[str, Any]) -> List[str]:
        """
        从财务报表中提取期间信息
        
        :param table: 财务报表表格
        :return: 期间列表
        """
        periods = []
        header = table.get("header", [])
        
        # 从表头提取期间信息
        for cell in header:
            # 查找包含年份或期间的单元格
            if any(char.isdigit() for char in cell):
                periods.append(cell.strip())
        
        return periods
    
    def _optimize_cell_positions(self, table: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        优化单元格定位信息
        
        :param table: 表格
        :return: 优化后的单元格列表
        """
        optimized_cells = []
        cells = table.get("cells", [])
        
        for i, cell in enumerate(cells):
            # 添加单元格ID和位置信息
            optimized_cell = cell.copy()
            optimized_cell["cell_id"] = f"cell_{i}"
            optimized_cell["table_id"] = table.get("id", f"table_{self.current_table_id}")
            
            # 计算单元格在表格中的相对位置
            if "bbox" in table and "bbox" in cell:
                table_bbox = table["bbox"]
                cell_bbox = cell["bbox"]
                
                # 计算相对位置（0-1范围）
                relative_x = (cell_bbox[0] - table_bbox[0]) / (table_bbox[2] - table_bbox[0])
                relative_y = (cell_bbox[1] - table_bbox[1]) / (table_bbox[3] - table_bbox[1])
                relative_width = (cell_bbox[2] - cell_bbox[0]) / (table_bbox[2] - table_bbox[0])
                relative_height = (cell_bbox[3] - cell_bbox[1]) / (table_bbox[3] - table_bbox[1])
                
                optimized_cell["relative_position"] = {
                    "x": relative_x,
                    "y": relative_y,
                    "width": relative_width,
                    "height": relative_height
                }
            
            optimized_cells.append(optimized_cell)
        
        return optimized_cells
    
    def extract_financial_statements(self, tables: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        从表格列表中提取三表（资产负债表、利润表、现金流量表）
        
        :param tables: 处理后的表格列表
        :return: 包含三表的字典
        """
        statements = {
            "balance_sheet": None,
            "income_statement": None,
            "cash_flow_statement": None
        }
        
        for table in tables:
            if table.get("table_type") != "financial":
                continue
            
            table_content = "".join([" ".join(row) for row in table.get("table_array", [])])
            
            # 判断表格类型
            if any(keyword in table_content for keyword in ["资产负债表", "资产及负债"]):
                statements["balance_sheet"] = table
            elif any(keyword in table_content for keyword in ["利润表", "损益表", "经营成果"]):
                statements["income_statement"] = table
            elif any(keyword in table_content for keyword in ["现金流量表", "现金及现金等价物"]):
                statements["cash_flow_statement"] = table
        
        return statements
