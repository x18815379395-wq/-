"""
数据清洗模块
负责对PDF解析后的数据进行深度清洗和验证
"""

import re
from typing import Dict, List, Any, Tuple
import logging

logger = logging.getLogger(__name__)

class DataCleaner:
    """数据清洗器"""
    
    def __init__(self):
        """初始化数据清洗器"""
        # 定义常见的特殊字符和需要替换的模式
        self.special_chars_pattern = re.compile(r'[\r\n\t\xa0]')
        self.extra_spaces_pattern = re.compile(r'\s+')
        self.percent_pattern = re.compile(r'^([\d\.,]+)\s*%$')
        self.currency_pattern = re.compile(r'^[￥$€£]\s*([\d\.,]+)$')
        
        # 定义科目名称清洗规则
        self.account_cleaning_rules = [
            (re.compile(r'\([^)]*\)'), ''),  # 去除括号内容
            (re.compile(r'\[[^\]]*\]'), ''),  # 去除中括号内容
            (re.compile(r'【[^】]*】'), ''),  # 去除中文括号内容
            (re.compile(r'\s*[:：]\s*$'), ''),  # 去除末尾的冒号
            (re.compile(r'^\s*[-—]\s*'), ''),  # 去除开头的横线
            (re.compile(r'\s*[-—]\s*$'), ''),  # 去除末尾的横线
        ]
    
    def deep_clean_tables(self, tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        深度清洗表格数据
        
        :param tables: 原始表格列表
        :return: 深度清洗后的表格列表
        """
        cleaned_tables = []
        original_tables_count = len(tables)
        
        for table_info in tables:
            try:
                cleaned_table_data = self._clean_table_structure(table_info["table_data"])
                cleaned_table = {
                    **table_info,
                    "table_data": cleaned_table_data
                }
                cleaned_tables.append(cleaned_table)
            except Exception as e:
                logger.error(f"深度清洗表格失败: {str(e)}", exc_info=True)
                cleaned_tables.append(table_info)  # 保留原始数据，避免丢失
        
        # 过滤掉空表格
        non_empty_cleaned_tables = []
        empty_tables_count = 0
        
        for table in cleaned_tables:
            table_data = table["table_data"]
            if table_data:  # 检查表格数据是否为空
                if len(table_data) > 1:  # 检查是否至少有2行数据
                    non_empty_cleaned_tables.append(table)
                else:
                    empty_tables_count += 1
                    logger.debug(f"表格行数据不足，页面{table.get('page_num', '未知')}，表格{table.get('table_idx', '未知')}，行数: {len(table_data)}")
            else:
                empty_tables_count += 1
                logger.debug(f"表格清洗后为空，页面{table.get('page_num', '未知')}，表格{table.get('table_idx', '未知')}")
        
        # 如果所有表格都被过滤掉，保留至少一个原始表格作为回退
        if not non_empty_cleaned_tables and original_tables_count > 0:
            logger.warning(f"所有{original_tables_count}个表格在深度清洗后无效，保留第一个原始表格")
            return [tables[0]]
        
        logger.info(f"深度清洗完成: 原始表格数={original_tables_count}, 清洗后有效表格数={len(non_empty_cleaned_tables)}, 无效表格数={empty_tables_count}")
        return non_empty_cleaned_tables
    
    def _clean_table_structure(self, table_data: List[List[str]]) -> List[List[str]]:
        """
        清洗表格结构，处理异常情况
        
        :param table_data: 原始表格数据
        :return: 清洗后的表格数据
        """
        if not table_data:
            return []
        
        # 1. 首先进行基础清洗（继承原有的清洗逻辑）
        cleaned_table = self._basic_clean_table(table_data)
        
        if not cleaned_table:
            return []
        
        # 2. 处理重复行
        cleaned_table = self._remove_duplicate_rows(cleaned_table)
        
        # 3. 处理列对齐问题
        cleaned_table = self._align_columns(cleaned_table)
        
        # 4. 合并过窄的列
        cleaned_table = self._merge_narrow_columns(cleaned_table)
        
        return cleaned_table
    
    def _basic_clean_table(self, table: List[List[str]]) -> List[List[str]]:
        """
        基础表格清洗，去除空行和空列（优化原有的清洗逻辑）
        
        :param table: 原始表格数据
        :return: 清洗后的表格数据
        """
        if not table:
            return []
        
        # 去除完全为空的行
        cleaned_rows = []
        for row in table:
            # 检查行是否完全为空
            if any(cell and cell.strip() for cell in row):
                # 清理每个单元格
                cleaned_row = []
                for cell in row:
                    if cell:
                        # 去除特殊字符
                        cleaned_cell = self.special_chars_pattern.sub(' ', cell)
                        # 去除多余空格
                        cleaned_cell = self.extra_spaces_pattern.sub(' ', cleaned_cell)
                        # 去除前后空格
                        cleaned_cell = cleaned_cell.strip()
                        cleaned_row.append(cleaned_cell)
                    else:
                        cleaned_row.append("")
                cleaned_rows.append(cleaned_row)
        
        # 去除完全为空的列
        if not cleaned_rows:
            return []
        
        # 计算每列的非空单元格数量
        column_counts = [sum(1 for row in cleaned_rows if row[col_idx] != "") for col_idx in range(len(cleaned_rows[0]))]
        
        # 保留至少有一个非空单元格的列
        cleaned_table = []
        for row in cleaned_rows:
            cleaned_row = [cell for col_idx, cell in enumerate(row) if column_counts[col_idx] > 0]
            cleaned_table.append(cleaned_row)
        
        return cleaned_table
    
    def _remove_duplicate_rows(self, table: List[List[str]]) -> List[List[str]]:
        """
        去除重复行
        
        :param table: 表格数据
        :return: 去除重复行后的表格数据
        """
        seen_rows = set()
        unique_rows = []
        
        for row in table:
            # 将行转换为元组以便哈希
            row_tuple = tuple(row)
            if row_tuple not in seen_rows:
                seen_rows.add(row_tuple)
                unique_rows.append(row)
        
        return unique_rows
    
    def _align_columns(self, table: List[List[str]]) -> List[List[str]]:
        """
        对齐列，确保所有行具有相同的列数
        
        :param table: 表格数据
        :return: 对齐后的表格数据
        """
        if not table:
            return []
        
        # 计算最大列数
        max_columns = max(len(row) for row in table)
        
        # 对齐所有行
        aligned_table = []
        for row in table:
            if len(row) < max_columns:
                # 补充空列
                aligned_row = row + [""] * (max_columns - len(row))
                aligned_table.append(aligned_row)
            else:
                aligned_table.append(row)
        
        return aligned_table
    
    def _merge_narrow_columns(self, table: List[List[str]]) -> List[List[str]]:
        """
        合并过窄的列（只有少数非空单元格的列）
        
        :param table: 表格数据
        :return: 合并后的表格数据
        """
        if not table or len(table[0]) <= 2:
            return table
        
        # 计算每列的非空单元格比例
        total_rows = len(table)
        column_ratios = [sum(1 for row in table if row[col_idx] != "") / total_rows for col_idx in range(len(table[0]))]
        
        # 找到需要合并的列（非空比例小于10%）
        columns_to_merge = [i for i, ratio in enumerate(column_ratios) if ratio < 0.1]
        
        if not columns_to_merge:
            return table
        
        # 合并列
        merged_table = []
        for row in table:
            merged_row = []
            i = 0
            while i < len(row):
                if i in columns_to_merge:
                    # 合并当前列和下一列
                    merged_cell = row[i] + " " + row[i+1] if i+1 < len(row) else row[i]
                    merged_row.append(merged_cell.strip())
                    i += 2
                else:
                    merged_row.append(row[i])
                    i += 1
            merged_table.append(merged_row)
        
        return merged_table
    
    def advanced_clean_account_name(self, account_name: str) -> str:
        """
        高级清洗科目名称
        
        :param account_name: 原始科目名称
        :return: 清洗后的科目名称
        """
        if not account_name:
            return ""
        
        cleaned_name = account_name
        
        # 特殊处理中文括号：如果整个字符串都在中文括号内，提取括号内的内容
        chinese_bracket_pattern = re.compile(r'^【([^】]*)】$')
        match = chinese_bracket_pattern.match(cleaned_name)
        if match:
            cleaned_name = match.group(1)
        
        # 应用其他清洗规则
        for pattern, replacement in self.account_cleaning_rules:
            cleaned_name = pattern.sub(replacement, cleaned_name)
        
        # 去除多余空格
        cleaned_name = self.extra_spaces_pattern.sub(' ', cleaned_name)
        
        # 去除前后空格
        cleaned_name = cleaned_name.strip()
        
        # 统一为标题格式（首字母大写，其余小写）
        # cleaned_name = cleaned_name.title()
        # 保留原始大小写，避免影响标准化
        
        return cleaned_name
    
    def strict_clean_numeric(self, value_str: str) -> float:
        """
        严格清洗数值
        
        :param value_str: 原始数值字符串
        :return: 清洗后的浮点数
        """
        if not value_str or not value_str.strip():
            return 0.0
        
        cleaned_str = value_str.strip()
        
        # 处理百分比
        percent_match = self.percent_pattern.match(cleaned_str)
        if percent_match:
            try:
                return float(percent_match.group(1).replace(',', '')) / 100
            except ValueError:
                pass
        
        # 处理货币符号
        currency_match = self.currency_pattern.match(cleaned_str)
        if currency_match:
            cleaned_str = currency_match.group(1)
        
        # 处理括号负数（例如：(123.45) 表示 -123.45）
        if cleaned_str.startswith('(') and cleaned_str.endswith(')'):
            cleaned_str = '-' + cleaned_str[1:-1]
        
        # 去除千分位逗号
        cleaned_str = cleaned_str.replace(',', '')
        
        # 处理中文数字格式
        # 注意：需要先处理大单位，再处理小单位
        cleaned_str = cleaned_str.replace('亿', '00000000')
        cleaned_str = cleaned_str.replace('万', '0000')
        
        # 处理单位（元/千元/万元）
        unit_pattern = re.compile(r'^(.*?)(元|千元|万元)$')
        unit_match = unit_pattern.match(cleaned_str)
        if unit_match:
            num_part = unit_match.group(1)
            unit = unit_match.group(2)
            try:
                num_value = float(num_part)
                # 根据单位转换数值
                if unit == '千元':
                    return num_value * 1000
                elif unit == '万元':
                    return num_value * 10000
                return num_value
            except ValueError:
                pass
        
        # 去除多余空格
        cleaned_str = cleaned_str.replace(' ', '')
        
        try:
            return float(cleaned_str)
        except ValueError:
            # 处理特殊情况，如范围值、近似值等
            # 尝试提取第一个数字
            num_match = re.search(r'([\d\.,]+)', cleaned_str)
            if num_match:
                try:
                    return float(num_match.group(1).replace(',', ''))
                except ValueError:
                    pass
            return 0.0
    
    def validate_numeric_value(self, value: float, context: Dict[str, Any] = None) -> Tuple[bool, float]:
        """
        验证数值的合理性
        
        :param value: 数值
        :param context: 上下文信息（如科目类型、报表类型等）
        :return: (是否有效, 验证后的数值)
        """
        context = context or {}
        
        # 基本范围检查
        if abs(value) > 1e12:  # 大于1万亿的数值可能是错误的
            logger.warning(f"数值超出合理范围: {value}")
            return False, 0.0
        
        # 根据上下文进行更具体的检查
        account_type = context.get("account_type")
        if account_type == "asset" and value < 0:
            logger.warning(f"资产类科目出现负值: {value}")
            return False, abs(value)  # 转为绝对值
        
        return True, value
    
    def check_balance_sheet_balance(self, balance_sheet: Dict[str, List[float]], periods: List[str]) -> Dict[str, Any]:
        """
        检查资产负债表是否平衡
        
        :param balance_sheet: 资产负债表数据
        :param periods: 期间列表
        :return: 校验结果，包含是否平衡、误差信息等
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        if not balance_sheet or not periods:
            return result
        
        for period_idx, period in enumerate(periods):
            # 计算资产总计
            total_assets = balance_sheet.get("资产总计", [0.0] * len(periods))[period_idx]
            
            # 计算负债和所有者权益总计
            total_liabilities = balance_sheet.get("负债合计", [0.0] * len(periods))[period_idx]
            total_equity = balance_sheet.get("所有者权益合计", [0.0] * len(periods))[period_idx]
            total_liabilities_equity = total_liabilities + total_equity
            
            # 计算误差
            error = abs(total_assets - total_liabilities_equity)
            
            # 计算相对误差（百分比）
            if total_assets != 0:
                relative_error = error / total_assets * 100
            else:
                relative_error = 0
            
            # 检查平衡（允许一定的误差，根据数值大小动态调整）
            # 对于大数值，允许更大的绝对误差，但相对误差应小于0.1%
            if relative_error > 0.1 or (relative_error > 0 and total_assets < 1000000 and error > 100):
                error_msg = f"资产负债表在期间 {period} 不平衡: 资产总计={total_assets:.2f}, 负债和所有者权益总计={total_liabilities_equity:.2f}, 误差={error:.2f}, 相对误差={relative_error:.4f}%"
                logger.warning(error_msg)
                result["errors"].append(error_msg)
                result["is_valid"] = False
            else:
                logger.info(f"资产负债表在期间 {period} 平衡: 资产总计={total_assets:.2f}, 负债和所有者权益总计={total_liabilities_equity:.2f}, 相对误差={relative_error:.4f}%")
        
        return result
    
    def check_income_statement_logic(self, income_statement: Dict[str, List[float]], periods: List[str]) -> Dict[str, Any]:
        """
        检查利润表逻辑关系
        
        :param income_statement: 利润表数据
        :param periods: 期间列表
        :return: 校验结果，包含是否有效、逻辑关系检查结果等
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        if not income_statement or not periods:
            return result
        
        for period_idx, period in enumerate(periods):
            # 1. 检查营业收入 - 营业成本 - 税金及附加 - 销售费用 - 管理费用 - 研发费用 - 财务费用 = 营业利润
            revenue = income_statement.get("营业收入", [0.0] * len(periods))[period_idx]
            cost = income_statement.get("营业成本", [0.0] * len(periods))[period_idx]
            taxes = income_statement.get("税金及附加", [0.0] * len(periods))[period_idx]
            sales_expense = income_statement.get("销售费用", [0.0] * len(periods))[period_idx]
            admin_expense = income_statement.get("管理费用", [0.0] * len(periods))[period_idx]
            rnd_expense = income_statement.get("研发费用", [0.0] * len(periods))[period_idx]
            finance_expense = income_statement.get("财务费用", [0.0] * len(periods))[period_idx]
            operating_profit = income_statement.get("营业利润", [0.0] * len(periods))[period_idx]
            
            expected_operating_profit = revenue - cost - taxes - sales_expense - admin_expense - rnd_expense - finance_expense
            
            if abs(operating_profit - expected_operating_profit) > max(abs(expected_operating_profit) * 0.001, 100):
                warning_msg = f"利润表在期间 {period} 营业利润逻辑异常: 营业收入={revenue:.2f}, 营业成本={cost:.2f}, 计算的营业利润={expected_operating_profit:.2f}, 实际营业利润={operating_profit:.2f}"
                logger.warning(warning_msg)
                result["warnings"].append(warning_msg)
            
            # 2. 检查营业利润 + 营业外收入 - 营业外支出 = 利润总额
            non_operating_income = income_statement.get("营业外收入", [0.0] * len(periods))[period_idx]
            non_operating_expense = income_statement.get("营业外支出", [0.0] * len(periods))[period_idx]
            total_profit = income_statement.get("利润总额", [0.0] * len(periods))[period_idx]
            
            expected_total_profit = operating_profit + non_operating_income - non_operating_expense
            
            if abs(total_profit - expected_total_profit) > max(abs(expected_total_profit) * 0.001, 100):
                warning_msg = f"利润表在期间 {period} 利润总额逻辑异常: 营业利润={operating_profit:.2f}, 营业外收入={non_operating_income:.2f}, 营业外支出={non_operating_expense:.2f}, 计算的利润总额={expected_total_profit:.2f}, 实际利润总额={total_profit:.2f}"
                logger.warning(warning_msg)
                result["warnings"].append(warning_msg)
            
            # 3. 检查利润总额 - 所得税费用 = 净利润
            income_tax = income_statement.get("所得税费用", [0.0] * len(periods))[period_idx]
            net_profit = income_statement.get("净利润", [0.0] * len(periods))[period_idx]
            
            expected_net_profit = total_profit - income_tax
            
            if abs(net_profit - expected_net_profit) > max(abs(expected_net_profit) * 0.001, 100):
                error_msg = f"利润表在期间 {period} 净利润逻辑异常: 利润总额={total_profit:.2f}, 所得税费用={income_tax:.2f}, 计算的净利润={expected_net_profit:.2f}, 实际净利润={net_profit:.2f}"
                logger.error(error_msg)
                result["errors"].append(error_msg)
                result["is_valid"] = False
            else:
                logger.info(f"利润表在期间 {period} 净利润逻辑正确: 利润总额={total_profit:.2f}, 所得税费用={income_tax:.2f}, 净利润={net_profit:.2f}")
        
        return result
    
    def check_cash_flow_consistency(self, cash_flow: Dict[str, List[float]], periods: List[str]) -> Dict[str, Any]:
        """
        检查现金流量表一致性
        
        :param cash_flow: 现金流量表数据
        :param periods: 期间列表
        :return: 校验结果，包含是否一致、不一致的期间等
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        if not cash_flow or not periods:
            return result
        
        for period_idx, period in enumerate(periods):
            # 检查经营活动现金流量净额 + 投资活动现金流量净额 + 筹资活动现金流量净额 = 现金及现金等价物净增加额
            operating_cash = cash_flow.get("经营活动现金流量净额", [0.0] * len(periods))[period_idx]
            investing_cash = cash_flow.get("投资活动现金流量净额", [0.0] * len(periods))[period_idx]
            financing_cash = cash_flow.get("筹资活动现金流量净额", [0.0] * len(periods))[period_idx]
            net_cash_increase = cash_flow.get("现金及现金等价物净增加额", [0.0] * len(periods))[period_idx]
            
            expected_net_cash = operating_cash + investing_cash + financing_cash
            error = abs(expected_net_cash - net_cash_increase)
            
            if error > 1e-6:
                error_msg = f"现金流量表在期间 {period} 不一致: 经营活动={operating_cash:.2f}, 投资活动={investing_cash:.2f}, 筹资活动={financing_cash:.2f}, 计算的现金净增加额={expected_net_cash:.2f}, 实际现金净增加额={net_cash_increase:.2f}, 误差={error:.2f}"
                logger.error(error_msg)
                result["errors"].append(error_msg)
                result["is_valid"] = False
            else:
                logger.info(f"现金流量表在期间 {period} 一致: 经营活动={operating_cash:.2f}, 投资活动={investing_cash:.2f}, 筹资活动={financing_cash:.2f}, 现金净增加额={net_cash_increase:.2f}")
        
        return result
    
    def check_cross_statement_consistency(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查跨表数据一致性
        
        :param financial_data: 完整的财务数据
        :return: 校验结果，包含是否一致、跨表关系检查结果等
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        balance_sheet = financial_data.get("balance_sheet", {})
        income_statement = financial_data.get("income_statement", {})
        cash_flow = financial_data.get("cash_flow_statement", {})
        periods = financial_data.get("reporting_periods", [])
        
        if not periods:
            return result
        
        # 检查利润表净利润与资产负债表未分配利润的关系（简化版，检查变动趋势）
        if len(periods) >= 2:
            net_profits = [income_statement.get("净利润", [0.0] * len(periods))[i] for i in range(len(periods))]
            retained_earnings = [balance_sheet.get("未分配利润", [0.0] * len(periods))[i] for i in range(len(periods))]
            
            for i in range(1, len(periods)):
                retained_earnings_change = retained_earnings[i] - retained_earnings[i-1]
                # 净利润应该大致等于未分配利润的变动（考虑分红等因素）
                if abs(retained_earnings_change - net_profits[i]) > abs(net_profits[i]) * 0.5:
                    warning_msg = f"跨表一致性警告：期间 {periods[i]} 未分配利润变动({retained_earnings_change:.2f})与净利润({net_profits[i]:.2f})差异较大"
                    logger.warning(warning_msg)
                    result["warnings"].append(warning_msg)
        
        # 检查资产负债表货币资金与现金流量表现金及现金等价物的关系
        for period_idx, period in enumerate(periods):
            cash_equivalents = cash_flow.get("期末现金及现金等价物余额", [0.0] * len(periods))[period_idx]
            monetary_funds = balance_sheet.get("货币资金", [0.0] * len(periods))[period_idx]
            
            if abs(cash_equivalents - monetary_funds) > max(abs(monetary_funds) * 0.1, 1000):
                warning_msg = f"跨表一致性警告：期间 {period} 现金流量表现金及现金等价物余额({cash_equivalents:.2f})与资产负债表货币资金({monetary_funds:.2f})差异较大"
                logger.warning(warning_msg)
                result["warnings"].append(warning_msg)
        
        return result
    
    def check_unit_consistency(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        检查单位/币种一致性
        
        :param financial_data: 完整的财务数据
        :return: 校验结果，包含单位/币种一致性检查结果
        """
        result = {
            "is_valid": True,
            "errors": [],
            "warnings": []
        }
        
        # 这里简化处理，实际应该从财务数据中提取单位信息
        # 检查同一报表内单位是否一致
        # 检查不同报表间单位是否一致
        
        # 示例：检查资产负债表各科目数值范围是否合理（间接检查单位一致性）
        balance_sheet = financial_data.get("balance_sheet", {})
        if balance_sheet:
            # 检查资产负债表各科目数值范围
            for account, values in balance_sheet.items():
                for period_idx, value in enumerate(values):
                    if abs(value) > 1e15:  # 数值过大，可能是单位错误
                        warning_msg = f"单位一致性警告：资产负债表科目 {account} 数值({value:.2f})过大，可能存在单位错误"
                        logger.warning(warning_msg)
                        result["warnings"].append(warning_msg)
        
        return result
    
    def clean_financial_data(self, financial_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        对完整的财务数据进行清洗和验证
        
        :param financial_data: 原始财务数据
        :return: 清洗后的财务数据，包含校验结果
        """
        cleaned_data = financial_data.copy()
        
        # 初始化校验结果
        validation_results = {
            "balance_sheet": {},
            "income_statement": {},
            "cash_flow_statement": {},
            "cross_statement": {},
            "unit_consistency": {}
        }
        
        balance_sheet = cleaned_data.get("balance_sheet", {})
        income_statement = cleaned_data.get("income_statement", {})
        cash_flow = cleaned_data.get("cash_flow_statement", {})
        periods = cleaned_data.get("reporting_periods", [])
        
        # 检查资产负债表平衡
        validation_results["balance_sheet"] = self.check_balance_sheet_balance(balance_sheet, periods)
        
        # 检查利润表逻辑
        validation_results["income_statement"] = self.check_income_statement_logic(income_statement, periods)
        
        # 检查现金流量表一致性
        validation_results["cash_flow_statement"] = self.check_cash_flow_consistency(cash_flow, periods)
        
        # 检查跨表一致性
        validation_results["cross_statement"] = self.check_cross_statement_consistency(cleaned_data)
        
        # 检查单位/币种一致性
        validation_results["unit_consistency"] = self.check_unit_consistency(cleaned_data)
        
        # 计算整体校验结果
        all_is_valid = all([
            validation_results["balance_sheet"]["is_valid"],
            validation_results["income_statement"]["is_valid"],
            validation_results["cash_flow_statement"]["is_valid"],
            validation_results["cross_statement"]["is_valid"],
            validation_results["unit_consistency"]["is_valid"]
        ])
        
        validation_results["overall"] = {
            "is_valid": all_is_valid,
            "total_errors": sum([
                len(validation_results["balance_sheet"]["errors"]),
                len(validation_results["income_statement"]["errors"]),
                len(validation_results["cash_flow_statement"]["errors"]),
                len(validation_results["cross_statement"]["errors"]),
                len(validation_results["unit_consistency"]["errors"])
            ]),
            "total_warnings": sum([
                len(validation_results["balance_sheet"]["warnings"]),
                len(validation_results["income_statement"]["warnings"]),
                len(validation_results["cash_flow_statement"]["warnings"]),
                len(validation_results["cross_statement"]["warnings"]),
                len(validation_results["unit_consistency"]["warnings"])
            ])
        }
        
        # 添加校验结果到返回数据
        cleaned_data["validation_results"] = validation_results
        
        # 记录校验结果日志
        logger.info(f"财务数据校验完成，整体结果: {'有效' if all_is_valid else '无效'}")
        logger.info(f"总计错误数: {validation_results['overall']['total_errors']}, 警告数: {validation_results['overall']['total_warnings']}")
        
        # 如果有错误，记录详细信息
        if validation_results['overall']['total_errors'] > 0:
            logger.error("校验错误详情:")
            for stmt_type, result in validation_results.items():
                if stmt_type == "overall":
                    continue
                for error in result["errors"]:
                    logger.error(f"{stmt_type}: {error}")
        
        return cleaned_data


# 便捷函数
def deep_clean_tables(tables: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    深度清洗表格数据的便捷函数
    
    :param tables: 原始表格列表
    :return: 深度清洗后的表格列表
    """
    cleaner = DataCleaner()
    return cleaner.deep_clean_tables(tables)


def advanced_clean_account_name(account_name: str) -> str:
    """
    高级清洗科目名称的便捷函数
    
    :param account_name: 原始科目名称
    :return: 清洗后的科目名称
    """
    cleaner = DataCleaner()
    return cleaner.advanced_clean_account_name(account_name)


def strict_clean_numeric(value_str: str) -> float:
    """
    严格清洗数值的便捷函数
    
    :param value_str: 原始数值字符串
    :return: 清洗后的浮点数
    """
    cleaner = DataCleaner()
    return cleaner.strict_clean_numeric(value_str)


def clean_financial_data(financial_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    清洗完整财务数据的便捷函数
    
    :param financial_data: 原始财务数据
    :return: 清洗后的财务数据
    """
    cleaner = DataCleaner()
    return cleaner.clean_financial_data(financial_data)
