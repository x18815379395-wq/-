"""
期间识别和标准化模块
负责从财务报表中识别期间信息并标准化为YYYY-MM-DD格式
"""

import re
from typing import List, Dict, Tuple
from datetime import datetime

class PeriodDetector:
    """期间识别和标准化器"""
    
    def __init__(self):
        """初始化期间识别器"""
        pass
    
    def detect_and_standardize_periods(self, table_data: List[List[str]], page_text: str) -> List[str]:
        """
        从表格数据和页面文本中识别并标准化期间信息
        
        :param table_data: 表格数据
        :param page_text: 页面文本
        :return: 标准化后的期间列表，格式为YYYY-MM-DD
        """
        # 首先从表格标题行提取期间信息
        periods = []
        
        if table_data:
            # 检查第一行是否包含期间信息
            first_row = table_data[0]
            if first_row:
                for cell in first_row[1:]:  # 跳过第一列（通常是科目名称）
                    if cell:
                        standardized_period = self._standardize_period(cell, page_text)
                        if standardized_period:
                            periods.append(standardized_period)
        
        # 如果第一行没有提取到足够的期间信息，检查第二行
        if len(periods) < 2 and len(table_data) > 1:
            second_row = table_data[1]
            if second_row:
                for cell in second_row[1:]:  # 跳过第一列
                    if cell:
                        standardized_period = self._standardize_period(cell, page_text)
                        if standardized_period and standardized_period not in periods:
                            periods.append(standardized_period)
        
        # 如果还是没有提取到足够的期间信息，从页面文本中提取
        if len(periods) < 2:
            text_periods = self._extract_periods_from_text(page_text)
            for period in text_periods:
                standardized_period = self._standardize_period(period, page_text)
                if standardized_period and standardized_period not in periods:
                    periods.append(standardized_period)
        
        # 如果仍然没有提取到期间信息，使用默认期间
        if not periods:
            # 默认使用最近的三年一期
            current_year = datetime.now().year
            periods = [
                f"{current_year-3}-12-31",
                f"{current_year-2}-12-31",
                f"{current_year-1}-12-31",
                f"{current_year}-09-30"
            ]
        
        # 去重并排序
        periods = list(set(periods))
        periods.sort()
        
        return periods
    
    def _standardize_period(self, period_text: str, context_text: str = "") -> str:
        """
        标准化单个期间文本为YYYY-MM-DD格式
        
        :param period_text: 期间文本
        :param context_text: 上下文文本，用于辅助识别
        :return: 标准化后的期间，格式为YYYY-MM-DD
        """
        if not period_text:
            return ""
        
        # 清理文本
        cleaned = " ".join(period_text.strip().split())
        
        # 匹配完整的年份和月份格式，如"2023年12月31日"或"2023-12-31"
        date_match = re.search(r"(\d{4})[年\-](\d{1,2})[月\-](\d{1,2})[日]?", cleaned)
        if date_match:
            year = date_match.group(1)
            month = date_match.group(2).zfill(2)
            day = date_match.group(3).zfill(2)
            return f"{year}-{month}-{day}"
        
        # 匹配年份和季度，如"2023年第三季度"或"2023Q3"
        quarter_match = re.search(r"(\d{4})[年]?(?:第|Q)?(一|二|三|四|1|2|3|4)[季度]?", cleaned)
        if quarter_match:
            year = quarter_match.group(1)
            quarter = quarter_match.group(2)
            quarter_map = {
                "一": "03", "1": "03",
                "二": "06", "2": "06",
                "三": "09", "3": "09",
                "四": "12", "4": "12"
            }
            month = quarter_map.get(quarter, "12")
            # 季度报表通常截止到季度最后一天
            return f"{year}-{month}-{'31' if month in ['03', '05', '07', '08', '10', '12'] else '30'}"
        
        # 匹配年份，如"2023年"或"2023"
        year_match = re.search(r"(\d{4})[年]?", cleaned)
        if year_match:
            year = year_match.group(1)
            # 年度报表通常截止到12月31日
            return f"{year}-12-31"
        
        # 匹配相对期间，如"本期"、"上期"、"上年同期"等
        relative_match = re.search(r"(本期|上期|上年同期|同比|环比)", cleaned)
        if relative_match:
            # 从上下文获取基准年份
            base_year = self._extract_base_year(context_text)
            if base_year:
                relative_type = relative_match.group(1)
                if relative_type == "本期":
                    return f"{base_year}-12-31"
                elif relative_type == "上期" or relative_type == "上年同期":
                    return f"{base_year-1}-12-31"
        
        # 匹配"三年一期"中的期间，如"2021年1月1日至2024年9月30日"
        range_match = re.search(r"(\d{4})[年]?\d{1,2}[月]?\d{1,2}[日]?至(\d{4})[年]?\d{1,2}[月]?\d{1,2}[日]?", context_text)
        if range_match:
            start_year = range_match.group(1)
            end_year = range_match.group(2)
            # 返回期间范围内的年份
            return f"{end_year}-12-31"  # 暂时只返回结束年份，后续可以扩展
        
        return ""
    
    def _extract_base_year(self, text: str) -> int:
        """
        从文本中提取基准年份
        
        :param text: 上下文文本
        :return: 基准年份
        """
        # 查找最近的年份
        year_matches = re.findall(r"\d{4}", text)
        if year_matches:
            # 转换为整数并排序
            years = sorted([int(year) for year in year_matches], reverse=True)
            # 返回最近的年份
            return years[0]
        
        # 如果没有找到年份，使用当前年份
        return datetime.now().year
    
    def _extract_periods_from_text(self, text: str) -> List[str]:
        """
        从文本中提取所有可能的期间信息
        
        :param text: 页面文本
        :return: 期间信息列表
        """
        periods = []
        
        # 提取完整日期
        date_matches = re.findall(r"\d{4}[年\-]\d{1,2}[月\-]\d{1,2}[日]?", text)
        periods.extend(date_matches)
        
        # 提取年份
        year_matches = re.findall(r"\d{4}[年]?", text)
        periods.extend(year_matches)
        
        # 提取季度
        quarter_matches = re.findall(r"\d{4}[年]?(?:第|Q)?(?:一|二|三|四|1|2|3|4)[季度]?", text)
        periods.extend(quarter_matches)
        
        return periods


def detect_and_standardize_periods(table_data: List[List[str]], page_text: str = "") -> List[str]:
    """
    检测并标准化期间信息的便捷函数
    
    :param table_data: 表格数据
    :param page_text: 页面文本，用于辅助识别
    :return: 标准化后的期间列表
    """
    detector = PeriodDetector()
    return detector.detect_and_standardize_periods(table_data, page_text)