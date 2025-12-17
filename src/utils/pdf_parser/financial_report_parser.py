"""
财务报告解析主模块
负责协调各个组件，实现完整的PDF财务报表解析流程
"""

import json
from typing import Dict, List, Any
from .table_extractor import extract_tables_from_pdf
from .account_standardizer import standardize_account_name
from .period_detector import detect_and_standardize_periods
from .data_cleaner import (
    deep_clean_tables,
    advanced_clean_account_name,
    strict_clean_numeric,
    clean_financial_data
)

class FinancialReportParser:
    """财务报告解析器"""
    
    def __init__(self):
        """初始化财务报告解析器"""
        self.company_name = ""
    
    def parse_audit_report_for_financials(self, pdf_path: str) -> Dict[str, Any]:
        """
        解析审计报告PDF，提取结构化财务数据
        
        :param pdf_path: PDF文件路径
        :return: 标准化的财务数据，格式为JSON
        """
        import logging
        logger = logging.getLogger(__name__)
        
        logger.info(f"开始解析PDF文件: {pdf_path}")
        
        try:
            # 1. 提取表格
            logger.info("开始提取表格")
            tables = extract_tables_from_pdf(pdf_path)
            
            logger.info(f"成功提取到{len(tables)}个原始表格")
            
            if tables:
                logger.debug(f"原始表格详情: 页面{[table['page_num'] for table in tables]}, 质量评分{[table.get('quality_score', 0) for table in tables]}")
            
            # 2. 深度清洗表格数据
            logger.info("开始深度清洗表格数据")
            cleaned_tables = deep_clean_tables(tables)
            tables = cleaned_tables
            
            logger.info(f"深度清洗后剩余{len(tables)}个有效表格")
            
            if tables:
                logger.debug(f"清洗后表格详情: 页面{[table['page_num'] for table in tables]}")
            
            if not tables:
                logger.warning("未找到财务报表表格，尝试简化提取")
                # 尝试简化提取，直接从文本中提取财务数据
                simplified_result = self._simplified_extraction(pdf_path)
                # 确保返回完整的结果结构
                result = {
                    "company_name": simplified_result.get("company_name", "未知公司"),
                    "reporting_periods": simplified_result.get("reporting_periods", []),
                    "balance_sheet": simplified_result.get("balance_sheet", {}),
                    "income_statement": simplified_result.get("income_statement", {}),
                    "cash_flow_statement": simplified_result.get("cash_flow_statement", {})
                }
                logger.info(f"简化提取完成，返回{len(result['balance_sheet']) + len(result['income_statement']) + len(result['cash_flow_statement'])}个财务指标")
                return result
            
            # 2. 识别公司名称
            self.company_name = self._extract_company_name(tables)
            logger.info(f"识别到公司名称: {self.company_name}")
            
            # 3. 解析三张主表，增加容错处理
            balance_sheet = self._parse_balance_sheet(tables)
            logger.info(f"解析到资产负债表数据: {len(balance_sheet)}个科目")
            
            income_statement = self._parse_income_statement(tables)
            logger.info(f"解析到利润表数据: {len(income_statement)}个科目")
            
            cash_flow_statement = self._parse_cash_flow_statement(tables)
            logger.info(f"解析到现金流量表数据: {len(cash_flow_statement)}个科目")
            
            # 4. 增加额外的表格解析尝试，提高数据完整性
            # 尝试从所有表格中提取可能的财务数据，不仅仅是包含特定关键词的表格
            all_tables_financial_data = self._parse_all_tables_for_financials(tables)
            
            # 合并从不同方法提取的数据
            if all_tables_financial_data:
                # 合并资产负债表数据
                for account, values in all_tables_financial_data.get("balance_sheet", {}).items():
                    if account not in balance_sheet:
                        balance_sheet[account] = values
                
                # 合并利润表数据
                for account, values in all_tables_financial_data.get("income_statement", {}).items():
                    if account not in income_statement:
                        income_statement[account] = values
                
                # 合并现金流量表数据
                for account, values in all_tables_financial_data.get("cash_flow_statement", {}).items():
                    if account not in cash_flow_statement:
                        cash_flow_statement[account] = values
            
            logger.info(f"合并后资产负债表数据: {len(balance_sheet)}个科目")
            logger.info(f"合并后利润表数据: {len(income_statement)}个科目")
            logger.info(f"合并后现金流量表数据: {len(cash_flow_statement)}个科目")
            
            # 4. 提取期间信息
            periods = self._extract_all_periods(tables)
            logger.info(f"提取到期间信息: {periods}")
            
            # 5. 确保期间数据对齐
            balance_sheet = self._align_periods(balance_sheet, periods)
            income_statement = self._align_periods(income_statement, periods)
            cash_flow_statement = self._align_periods(cash_flow_statement, periods)
            
            # 6. 构建最终输出格式
            result = {
                "company_name": self.company_name,
                "reporting_periods": periods,
                "balance_sheet": balance_sheet,
                "income_statement": income_statement,
                "cash_flow_statement": cash_flow_statement
            }
            
            # 7. 完整清洗财务数据 - 已注释掉，不再进行数据清洗
            # cleaned_result = clean_financial_data(result)
            
            return result
        except Exception as e:
            logger.error(f"解析财务报表失败: {str(e)}", exc_info=True)
            # 增加容错机制，返回一个包含错误信息的结果，而不是直接抛出错误
            return {
                "company_name": "未知公司",
                "reporting_periods": [],
                "balance_sheet": {},
                "income_statement": {},
                "cash_flow_statement": {},
                "error": f"解析失败: {str(e)}"
            }
    
    def _extract_company_name(self, tables: List[Dict[str, Any]]) -> str:
        """
        从表格数据中提取公司名称
        
        :param tables: 提取的表格列表
        :return: 公司名称
        """
        # 从第一页文本中提取公司名称
        for table in tables:
            if table["page_num"] == 1:
                page_text = table["page_text"]
                # 查找公司名称，通常在报告开头
                # 这里使用简单的规则，实际应用中可能需要更复杂的逻辑
                lines = page_text.split("\n")
                for line in lines:
                    if "公司" in line and len(line) > 4 and len(line) < 50:
                        # 去除可能的标点符号
                        import re
                        cleaned = re.sub(r"[、，。；：！？（）\(\)]", "", line).strip()
                        return cleaned
        
        return "未知公司"
    
    def _identify_financial_statement_type(self, table_info: Dict[str, Any]) -> str:
        """
        识别财务报表类型，基于关键词和版面特征
        
        :param table_info: 表格信息
        :return: 报表类型（balance_sheet/income_statement/cash_flow_statement/unknown）
        """
        page_text = table_info.get("page_text", "")
        table_data = table_info.get("table_data", [])
        
        # 1. 关键词匹配
        if any(keyword in page_text for keyword in ["合并资产负债表", "资产负债表"]):
            return "balance_sheet"
        elif any(keyword in page_text for keyword in ["合并利润表", "利润表", "损益表"]):
            return "income_statement"
        elif any(keyword in page_text for keyword in ["合并现金流量表", "现金流量表"]):
            return "cash_flow_statement"
        
        # 2. 版面特征匹配
        # 检查是否为大表格（行数和列数较多）
        if len(table_data) < 10:  # 至少10行
            return "unknown"
        
        # 检查是否有多列金额
        if len(table_data[0]) < 3:  # 至少3列
            return "unknown"
        
        # 检查是否包含期间关键词
        period_keywords = ["期末", "期初", "本期", "上期", "上年同期", "本年累计"]
        table_text = "\n".join([" ".join(row) for row in table_data])
        
        if any(keyword in table_text for keyword in period_keywords):
            # 进一步区分报表类型
            if any(keyword in table_text for keyword in ["资产", "负债", "所有者权益"]):
                return "balance_sheet"
            elif any(keyword in table_text for keyword in ["收入", "成本", "费用", "利润"]):
                return "income_statement"
            elif any(keyword in table_text for keyword in ["现金流量", "现金及现金等价物"]):
                return "cash_flow_statement"
        
        return "unknown"
    
    def _parse_balance_sheet(self, tables: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """
        解析资产负债表
        
        :param tables: 提取的表格列表
        :return: 解析后的资产负债表数据
        """
        return self._parse_financial_table(tables, ["balance_sheet"])
    
    def _parse_income_statement(self, tables: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """
        解析利润表
        
        :param tables: 提取的表格列表
        :return: 解析后的利润表数据
        """
        return self._parse_financial_table(tables, ["income_statement"])
    
    def _parse_cash_flow_statement(self, tables: List[Dict[str, Any]]) -> Dict[str, List[float]]:
        """
        解析现金流量表
        
        :param tables: 提取的表格列表
        :return: 解析后的现金流量表数据
        """
        return self._parse_financial_table(tables, ["cash_flow_statement"])
    
    def _parse_financial_table(self, tables: List[Dict[str, Any]], expected_types: List[str]) -> Dict[str, List[float]]:
        """
        解析财务报表表格
        
        :param tables: 提取的表格列表
        :param expected_types: 期望的报表类型列表
        :return: 解析后的财务数据
        """
        financial_data = {}
        
        # 查找匹配的财务报表表格
        for table_info in tables:
            # 识别表格类型
            table_type = self._identify_financial_statement_type(table_info)
            
            # 检查表格是否为期望的类型
            if table_type in expected_types:
                # 获取表格数据和页面文本
                page_text = table_info["page_text"]
                table_data = table_info["table_data"]
                
                # 提取期间信息
                periods = detect_and_standardize_periods(table_data, page_text)
                
                # 解析表格数据
                for row in table_data[1:]:  # 跳过标题行
                    if len(row) < 2:
                        continue
                    
                    # 获取科目名称
                    account_name = row[0]
                    if not account_name or not account_name.strip():
                        continue
                    
                    # 高级清洗科目名称
                    cleaned_account_name = advanced_clean_account_name(account_name)
                    if not cleaned_account_name:
                        continue
                    
                    # 标准化科目名称
                    standardized_account = standardize_account_name(cleaned_account_name)
                    if not standardized_account:
                        continue
                    
                    # 提取数值
                    values = []
                    for cell in row[1:]:
                        if cell and cell.strip():
                            # 严格清洗数值
                            value = strict_clean_numeric(cell)
                            values.append(value)
                        else:
                            values.append(0.0)
                    
                    # 保存数据
                    if standardized_account not in financial_data:
                        financial_data[standardized_account] = values
                    else:
                        # 如果已经存在相同科目，合并数据
                        existing_values = financial_data[standardized_account]
                        # 保留较长的数值列表
                        if len(values) > len(existing_values):
                            financial_data[standardized_account] = values
        
        return financial_data
    
    def _parse_all_tables_for_financials(self, tables: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        尝试从所有表格中提取财务数据，而不仅仅是包含特定关键词的表格
        用于提高财务数据提取的完整性
        
        :param tables: 提取的表格列表
        :return: 解析后的财务数据，按报表类型分类
        """
        result = {
            "balance_sheet": {},
            "income_statement": {},
            "cash_flow_statement": {}
        }
        
        import logging
        logger = logging.getLogger(__name__)
        
        # 尝试从所有表格中提取财务数据
        for table_info in tables:
            table_data = table_info["table_data"]
            page_text = table_info["page_text"]
            
            # 跳过行数太少的表格
            if len(table_data) < 3:
                continue
            
            try:
                # 提取期间信息
                periods = detect_and_standardize_periods(table_data, page_text)
                
                # 解析表格数据
                for row in table_data[1:]:  # 跳过标题行
                    if len(row) < 2:
                        continue
                    
                    # 获取科目名称
                    account_name = row[0]
                    if not account_name or not account_name.strip():
                        continue
                    
                    # 高级清洗科目名称
                    cleaned_account_name = advanced_clean_account_name(account_name)
                    if not cleaned_account_name:
                        continue
                    
                    # 标准化科目名称
                    standardized_account = standardize_account_name(cleaned_account_name)
                    if not standardized_account:
                        continue
                    
                    # 提取数值
                    values = []
                    for cell in row[1:]:
                        if cell and cell.strip():
                            # 严格清洗数值
                            value = strict_clean_numeric(cell)
                            values.append(value)
                        else:
                            values.append(0.0)
                    
                    # 尝试判断科目所属的报表类型
                    # 简单的规则：根据科目名称判断
                    if standardized_account in ["货币资金", "应收账款", "存货", "固定资产", "短期借款", "应付账款", "长期借款", "实收资本"]:
                        # 资产负债表科目
                        if standardized_account not in result["balance_sheet"]:
                            result["balance_sheet"][standardized_account] = values
                    elif standardized_account in ["营业收入", "营业成本", "销售费用", "管理费用", "财务费用", "净利润"]:
                        # 利润表科目
                        if standardized_account not in result["income_statement"]:
                            result["income_statement"][standardized_account] = values
                    elif standardized_account in ["经营活动现金流入净额", "投资活动现金流入净额", "筹资活动现金流入净额"]:
                        # 现金流量表科目
                        if standardized_account not in result["cash_flow_statement"]:
                            result["cash_flow_statement"][standardized_account] = values
            except Exception as e:
                logger.debug(f"解析表格时发生错误: {str(e)}")
                continue
        
        return result
    
    def _extract_all_periods(self, tables: List[Dict[str, Any]]) -> List[str]:
        """
        提取所有期间信息
        
        :param tables: 提取的表格列表
        :return: 所有期间的列表
        """
        all_periods = set()
        
        for table_info in tables:
            table_data = table_info["table_data"]
            page_text = table_info["page_text"]
            periods = detect_and_standardize_periods(table_data, page_text)
            all_periods.update(periods)
        
        # 转换为列表并排序
        periods_list = list(all_periods)
        periods_list.sort()
        
        # 确保至少有一个期间
        if not periods_list:
            # 使用默认期间
            from datetime import datetime
            current_year = datetime.now().year
            periods_list = [
                f"{current_year-3}-12-31",
                f"{current_year-2}-12-31",
                f"{current_year-1}-12-31",
                f"{current_year}-09-30"
            ]
        
        return periods_list
    
    def _align_periods(self, data: Dict[str, List[float]], periods: List[str]) -> Dict[str, List[float]]:
        """
        确保所有科目的期间数据对齐
        
        :param data: 原始财务数据
        :param periods: 标准化的期间列表
        :return: 对齐后的财务数据
        """
        aligned_data = {}
        target_length = len(periods)
        
        for account, values in data.items():
            if len(values) == target_length:
                # 如果数值列表长度与期间列表长度相同，直接使用
                aligned_data[account] = values
            else:
                # 如果数值列表长度不同，进行对齐
                aligned_values = []
                # 取较短列表的长度
                min_length = min(len(values), target_length)
                # 复制现有数值
                aligned_values.extend(values[:min_length])
                # 补充缺失的数值
                aligned_values.extend([0.0] * (target_length - min_length))
                aligned_data[account] = aligned_values
        
        return aligned_data
    
    def _simplified_extraction(self, pdf_path: str) -> Dict[str, Any]:
        """
        简化提取财务数据，从文本中直接提取关键财务指标
        当无法从PDF中提取到表格时使用此方法
        
        :param pdf_path: PDF文件路径
        :return: 简化提取的财务数据，包含公司名称、期间信息和财务指标
        """
        import logging
        logger = logging.getLogger(__name__)
        logger.info("开始简化提取财务数据")
        
        # 提取PDF文本内容
        try:
            import pdfplumber
            with pdfplumber.open(pdf_path) as pdf:
                full_text = ""
                for page in pdf.pages[:50]:  # 只处理前50页，避免处理太多无关内容
                    text = page.extract_text() or ""
                    full_text += text + "\n"
        except Exception as e:
            logger.error(f"提取PDF文本失败: {str(e)}")
            return {
                "company_name": "未知公司",
                "reporting_periods": [],
                "balance_sheet": {},
                "income_statement": {},
                "cash_flow_statement": {}
            }
        
        # 提取公司名称
        def extract_company_name(text):
            """从文本中提取公司名称"""
            import re
            # 查找包含"公司"的行，通常在报告开头
            lines = text.split("\n")
            for line in lines[:50]:  # 只检查前50行
                line = line.strip()
                if "公司" in line and 4 < len(line) < 50:
                    # 清理公司名称
                    cleaned = re.sub(r"[、，。；：！？（）\(\)]", "", line).strip()
                    return cleaned
            return "未知公司"
        
        # 提取期间信息
        def extract_periods(text):
            """从文本中提取报告期间"""
            import re
            from datetime import datetime
            
            # 查找年份
            year_pattern = re.compile(r"(20\d{2})")
            years = year_pattern.findall(text)
            
            # 去重并排序
            unique_years = sorted(list(set(years)))
            
            if unique_years:
                # 生成期间列表
                periods = []
                for year in unique_years:
                    periods.append(f"{year}-12-31")
                return periods
            else:
                # 使用默认期间
                current_year = datetime.now().year
                return [
                    f"{current_year-3}-12-31",
                    f"{current_year-2}-12-31",
                    f"{current_year-1}-12-31"
                ]
        
        # 提取财务数据
        def extract_financial_data(text):
            """从文本中提取财务数据"""
            import re
            
            # 定义财务指标关键字
            financial_indicators = {
                "营业收入": ["营业收入", "主营业务收入", "总收入", "revenue", "operating revenue"],
                "营业成本": ["营业成本", "主营业务成本", "cost of sales", "cost of revenue"],
                "净利润": ["净利润", "税后利润", "net profit", "net income"],
                "资产总计": ["资产总计", "总资产", "total assets"],
                "负债总计": ["负债总计", "总负债", "total liabilities"],
                "所有者权益总计": ["所有者权益总计", "股东权益总计", "total equity", "total shareholders' equity"],
                "经营活动现金流量净额": ["经营活动现金流量净额", "经营现金流", "cash flow from operating activities"],
                "投资活动现金流量净额": ["投资活动现金流量净额", "投资现金流", "cash flow from investing activities"],
                "筹资活动现金流量净额": ["筹资活动现金流量净额", "筹资现金流", "cash flow from financing activities"]
            }
            
            # 简化的数值提取正则表达式
            number_pattern = re.compile(r'([\d,]+(?:\.\d+)?)')
            
            extracted_data = {
                "balance_sheet": {},
                "income_statement": {},
                "cash_flow_statement": {}
            }
            
            # 提取关键财务指标
            for std_account, keywords in financial_indicators.items():
                for keyword in keywords:
                    # 在文本中查找关键字
                    keyword_pos = text.find(keyword)
                    if keyword_pos != -1:
                        # 提取关键字周围的文本
                        context_start = max(0, keyword_pos - 200)
                        context_end = min(len(text), keyword_pos + 200)
                        context = text[context_start:context_end]
                        
                        # 查找数值
                        numbers = number_pattern.findall(context)
                        if numbers:
                            # 尝试将最后一个数值作为目标值（通常指标值在指标名称后面）
                            try:
                                # 清理数值，去除千分位逗号
                                cleaned_number = numbers[-1].replace(',', '')
                                value = float(cleaned_number)
                                
                                # 根据指标类型分类
                                if std_account in ["营业收入", "营业成本", "净利润"]:
                                    extracted_data["income_statement"][std_account] = [value]
                                elif std_account in ["资产总计", "负债总计", "所有者权益总计"]:
                                    extracted_data["balance_sheet"][std_account] = [value]
                                else:
                                    extracted_data["cash_flow_statement"][std_account] = [value]
                                
                                logger.info(f"简化提取到 {std_account}: {value}")
                                break  # 找到后跳出当前关键字循环
                            except (ValueError, IndexError):
                                continue
            return extracted_data
        
        # 执行提取
        company_name = extract_company_name(full_text)
        periods = extract_periods(full_text)
        financial_data = extract_financial_data(full_text)
        
        # 构建完整结果
        result = {
            "company_name": company_name,
            "reporting_periods": periods,
            "balance_sheet": financial_data["balance_sheet"],
            "income_statement": financial_data["income_statement"],
            "cash_flow_statement": financial_data["cash_flow_statement"]
        }
        
        logger.info("简化提取完成")
        return result


def parse_audit_report_for_financials(pdf_path: str) -> Dict[str, Any]:
    """
    解析审计报告PDF的便捷函数
    
    :param pdf_path: PDF文件路径
    :return: 标准化的财务数据
    """
    parser = FinancialReportParser()
    return parser.parse_audit_report_for_financials(pdf_path)