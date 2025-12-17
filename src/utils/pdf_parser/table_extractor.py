"""
PDF表格提取模块
负责从PDF文件中提取表格数据
"""

import pdfplumber
from typing import List, Dict, Any
import logging

class TableExtractor:
    """PDF表格提取器"""
    
    def __init__(self):
        """初始化表格提取器"""
        self.logger = logging.getLogger(__name__)
    
    def extract_tables_from_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        从PDF文件中提取所有表格
        使用纯CPU的pdfplumber直接提取
        
        :param pdf_path: PDF文件路径
        :return: 提取的表格列表，每个表格包含页面号和表格数据
        """
        tables = []
        
        try:
            with pdfplumber.open(pdf_path) as pdf:
                total_pages = len(pdf.pages)
                self.logger.info(f"开始解析PDF文件: {pdf_path}")
                self.logger.info(f"PDF文件总页数: {total_pages}")
                
                for page_num, page in enumerate(pdf.pages):
                    # 提取文本，用于判断页面是否包含财务报表
                    text = page.extract_text() or ""
                    
                    # 定义更多的关键词变体，降低匹配严格性
                    financial_keywords = [
                        "合并资产负债表", "资产负债表", "balance sheet",
                        "合并利润表", "利润表", "损益表", "income statement", "profit statement",
                        "合并现金流量表", "现金流量表", "cash flow statement",
                        "所有者权益变动表", "股东权益变动表", "statement of changes in equity",
                        "财务报表", "financial statements", "财报"
                    ]
                    
                    # 检查页面是否包含财务报表相关关键词
                    has_financial_keyword = any(keyword in text for keyword in financial_keywords)
                    
                    # 打印调试信息
                    self.logger.debug(f"第{page_num + 1}页: 包含财务关键词={has_financial_keyword}")
                    
                    # 增强表格提取参数，提高表格识别率
                    table_settings = {
                        "vertical_strategy": "text",
                        "horizontal_strategy": "text",
                        "min_words_vertical": 1,  # 降低最小单词数要求
                        "min_words_horizontal": 1,  # 降低最小单词数要求
                        "text_tolerance": 5,        # 增加文本容忍度
                        "intersection_tolerance": 10, # 增加交差点容忍度
                        "join_tolerance": 10,        # 增加连接容忍度
                        "edge_min_length": 2,        # 降低边缘最小长度
                        "snap_y_tolerance": 3,      # 增加Y轴对齐容忍度
                        "snap_x_tolerance": 3       # 增加X轴对齐容忍度
                    }
                    
                    # 增强潜在财务页面检测逻辑
                    financial_data_features = [
                        "金额", "万元", "元", "千元", "亿元",
                        "期末数", "期初数", "期末余额", "期初余额",
                        "本年累计", "上年同期", "本期金额", "上期金额",
                        "同比增长", "环比增长", "增长率",
                        "资产", "负债", "权益", "收入", "成本", "利润",
                        "现金流入", "现金流出", "净额",
                        "%", "\d+\.\d+", "\d+,\d+\.\d+"
                    ]
                    
                    # 检查页面是否包含财务数据特征
                    has_financial_features = any(feature in text for feature in financial_data_features)
                    
                    is_potential_financial_page = (
                        has_financial_keyword or 
                        has_financial_features or
                        len(text) > 300 or  # 降低文本长度要求
                        (page_num < 100)  # 前100页都尝试提取表格
                    )
                    
                    if has_financial_keyword or is_potential_financial_page or page_num < 100:  # 前100页都尝试提取表格
                        self.logger.debug(f"第{page_num + 1}页: 开始提取表格")
                        
                        # 尝试多种表格提取策略
                        page_tables = []
                        strategies = [
                            table_settings,  # 主要策略
                            {**table_settings, "vertical_strategy": "lines"},  # 线条驱动的垂直策略
                            {**table_settings, "horizontal_strategy": "lines"},  # 线条驱动的水平策略
                            {**table_settings, "text_tolerance": 10, "join_tolerance": 15, "intersection_tolerance": 15}  # 更宽松的策略，提高提取率
                        ]
                        
                        for i, strategy in enumerate(strategies):
                            try:
                                strategy_tables = page.extract_tables(table_settings=strategy)
                                if strategy_tables:
                                    page_tables = strategy_tables
                                    self.logger.debug(f"第{page_num + 1}页: 使用策略{i+1}提取到{len(page_tables)}个表格")
                                    break
                            except Exception as e:
                                self.logger.debug(f"第{page_num + 1}页: 策略{i+1}提取失败: {str(e)}")
                        
                        self.logger.debug(f"第{page_num + 1}页: 提取到{len(page_tables)}个原始表格")
                        
                        if page_tables:
                            for table_idx, table in enumerate(page_tables):
                                # 清理表格，去除空行和空列
                                cleaned_table = self._clean_table(table)
                                if cleaned_table and len(cleaned_table) > 1:
                                    # 评估表格质量，只保留高质量表格
                                    table_quality = self._assess_table_quality(cleaned_table, text)
                                    if table_quality >= 0.1:  # 降低质量阈值，保留更多可能的表格
                                        tables.append({
                                            "page_num": page_num + 1,
                                            "table_idx": table_idx,
                                            "table_data": cleaned_table,
                                            "page_text": text,
                                            "has_financial_keyword": has_financial_keyword,
                                            "has_financial_features": has_financial_features,
                                            "quality_score": table_quality
                                        })
                                        self.logger.debug(f"第{page_num + 1}页: 成功提取第{table_idx + 1}个表格，质量评分: {table_quality:.2f}")
        except Exception as e:
            self.logger.error(f"PDF表格提取失败: {str(e)}", exc_info=True)
            raise Exception(f"PDF表格提取失败: {str(e)}")
        
        self.logger.info(f"PDF表格提取完成，共提取到{len(tables)}个表格。原始提取{len([t for t in tables if 'quality_score' in t])}个表格，质量评分通过{len([t for t in tables if t.get('quality_score', 0) >= 0.1])}个")
        return tables
    
    def _clean_table(self, table: List[List[str]]) -> List[List[str]]:
        """
        增强表格清理功能，去除空行、空列和基础格式问题
        更复杂的清洗逻辑由专门的数据清洗模块处理
        
        :param table: 原始表格数据
        :return: 基础清理后的表格数据
        """
        if not table:
            return []
        
        # 去除完全为空的行
        cleaned_rows = []
        for row in table:
            # 检查行是否完全为空
            if any(cell and cell.strip() for cell in row):
                # 清理每个单元格的基础格式
                cleaned_row = []
                for cell in row:
                    if cell:
                        # 去除多余空格和换行符
                        cleaned_cell = " ".join(cell.strip().split())
                        cleaned_row.append(cleaned_cell)
                    else:
                        cleaned_row.append("")
                cleaned_rows.append(cleaned_row)
        
        if not cleaned_rows:
            return []
        
        # 去除完全为空的列
        num_cols = len(cleaned_rows[0])
        non_empty_cols = []
        
        for col_idx in range(num_cols):
            # 检查列是否完全为空
            if any(row[col_idx] for row in cleaned_rows):
                non_empty_cols.append(col_idx)
        
        # 只保留非空列
        final_table = []
        for row in cleaned_rows:
            final_row = [row[col_idx] for col_idx in non_empty_cols]
            final_table.append(final_row)
        
        return final_table
    
    def _assess_table_quality(self, table: List[List[str]], page_text: str) -> float:
        """
        评估表格质量，返回0-1之间的评分
        
        :param table: 清理后的表格数据
        :param page_text: 页面文本
        :return: 表格质量评分
        """
        if not table:
            return 0.0
        
        # 基础质量指标
        num_rows = len(table)
        num_cols = len(table[0])
        
        # 计算填充率（非空单元格比例）
        total_cells = num_rows * num_cols
        non_empty_cells = sum(1 for row in table for cell in row if cell)
        fill_rate = non_empty_cells / total_cells
        
        # 计算行一致性（每行非空单元格数量的标准差）
        row_non_empty_counts = [sum(1 for cell in row if cell) for row in table]
        if len(row_non_empty_counts) > 1:
            import numpy as np
            row_std = np.std(row_non_empty_counts)
            row_consistency = 1.0 - min(row_std / num_cols, 1.0)
        else:
            row_consistency = 1.0
        
        # 计算列一致性（每列非空单元格数量的标准差）
        col_non_empty_counts = [sum(1 for row in table if row[col_idx]) for col_idx in range(num_cols)]
        if len(col_non_empty_counts) > 1:
            import numpy as np
            col_std = np.std(col_non_empty_counts)
            col_consistency = 1.0 - min(col_std / num_rows, 1.0)
        else:
            col_consistency = 1.0
        
        # 财务特征匹配
        financial_indicators = [
            "资产", "负债", "权益", "收入", "成本", "利润", "现金",
            "期末", "期初", "本期", "上期", "累计", "余额",
            "元", "万元", "千元", "亿元", "%"
        ]
        
        # 计算表格中包含的财务指标数量
        table_text = " ".join([" ".join(row) for row in table])
        financial_matches = sum(1 for indicator in financial_indicators if indicator in table_text)
        financial_score = min(financial_matches / 5, 1.0)  # 最多5个指标匹配
        
        # 综合评分
        quality_score = (
            fill_rate * 0.3 +
            row_consistency * 0.2 +
            col_consistency * 0.2 +
            financial_score * 0.3
        )
        
        return quality_score


def extract_tables_from_pdf(pdf_path: str) -> List[Dict[str, Any]]:
    """
    从PDF文件中提取表格的便捷函数
    
    :param pdf_path: PDF文件路径
    :return: 提取的表格列表
    """
    extractor = TableExtractor()
    return extractor.extract_tables_from_pdf(pdf_path)