"""
财务分析模块
负责分析租赁公司的财务数据和计算关键财务指标
"""

import pandas as pd
import logging
from typing import Dict, Any


class FinancialAnalyzer:
    def __init__(self, config: Dict[str, Any]):
        """
        初始化财务分析器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

    def calculate_financial_ratios(self, financial_data: pd.DataFrame) -> Dict[str, float]:
        """
        计算财务比率
        :param financial_data: 财务数据
        :return: 财务比率字典
        """
        ratios = {}
        
        try:
            # 获取最新年份的数据（假设数据按年份排序，最新年份在最后一行）
            latest_data = financial_data.iloc[-1] if len(financial_data) > 0 else None
            if latest_data is None:
                return ratios
            
            # 资产负债率 = 总负债 / 总资产
            if 'total_assets' in financial_data.columns and 'total_liabilities' in financial_data.columns:
                if latest_data['total_assets'] != 0:
                    ratios['debt_to_asset_ratio'] = latest_data['total_liabilities'] / latest_data['total_assets']
                else:
                    ratios['debt_to_asset_ratio'] = 0

            # 债务股权比率 = 总负债 / 总权益
            if 'total_equity' in financial_data.columns and 'total_liabilities' in financial_data.columns:
                if latest_data['total_equity'] != 0:
                    ratios['debt_to_equity_ratio'] = latest_data['total_liabilities'] / latest_data['total_equity']
                elif ratios.get('debt_to_asset_ratio') is not None:
                    # 使用资产负债率作为债务股权比率的后备
                    debt_to_asset_ratio = ratios['debt_to_asset_ratio']
                    if debt_to_asset_ratio < 1:
                        ratios['debt_to_equity_ratio'] = debt_to_asset_ratio / (1 - debt_to_asset_ratio)
                    else:
                        ratios['debt_to_equity_ratio'] = debt_to_asset_ratio
                else:
                    ratios['debt_to_equity_ratio'] = 0
            elif ratios.get('debt_to_asset_ratio') is not None:
                # 使用资产负债率计算债务股权比率
                debt_to_asset_ratio = ratios['debt_to_asset_ratio']
                if debt_to_asset_ratio < 1:
                    ratios['debt_to_equity_ratio'] = debt_to_asset_ratio / (1 - debt_to_asset_ratio)
                else:
                    ratios['debt_to_equity_ratio'] = debt_to_asset_ratio
            else:
                ratios['debt_to_equity_ratio'] = 0
            
            # 流动比率 = 流动资产 / 流动负债
            if 'current_assets' in financial_data.columns and 'current_liabilities' in financial_data.columns:
                if latest_data['current_liabilities'] != 0:
                    ratios['current_ratio'] = latest_data['current_assets'] / latest_data['current_liabilities']
                else:
                    ratios['current_ratio'] = 0
            
            # 速动比率 = (流动资产 - 存货) / 流动负债
            if 'current_assets' in financial_data.columns and 'current_liabilities' in financial_data.columns:
                if 'inventory' in financial_data.columns:
                    quick_assets = latest_data['current_assets'] - latest_data['inventory']
                else:
                    # 如果没有存货数据，使用流动资产作为速动资产
                    quick_assets = latest_data['current_assets']
                
                if latest_data['current_liabilities'] != 0:
                    ratios['quick_ratio'] = quick_assets / latest_data['current_liabilities']
                else:
                    ratios['quick_ratio'] = 0
            
            # 现金比率 = (货币资金 + 短期投资) / 流动负债
            if 'current_liabilities' in financial_data.columns:
                cash_equivalents = 0
                if 'cash' in financial_data.columns:
                    cash_equivalents += latest_data['cash']
                if 'short_term_investments' in financial_data.columns:
                    cash_equivalents += latest_data['short_term_investments']
                
                if latest_data['current_liabilities'] != 0:
                    ratios['cash_ratio'] = cash_equivalents / latest_data['current_liabilities']
                else:
                    ratios['cash_ratio'] = 0
            
            # 利息保障倍数 = EBIT / 利息费用
            if 'ebit' in financial_data.columns and 'interest_expense' in financial_data.columns:
                if latest_data['interest_expense'] != 0:
                    ratios['interest_coverage_ratio'] = latest_data['ebit'] / latest_data['interest_expense']
                elif latest_data['ebit'] > 0:
                    # 如果没有利息费用但有EBIT，利息保障倍数为高值
                    ratios['interest_coverage_ratio'] = 10.0
                else:
                    ratios['interest_coverage_ratio'] = 0
            # 使用EBITDA作为后备
            elif 'ebitda' in financial_data.columns and 'interest_expense' in financial_data.columns:
                if latest_data['interest_expense'] != 0:
                    ratios['interest_coverage_ratio'] = latest_data['ebitda'] / latest_data['interest_expense']
                elif latest_data['ebitda'] > 0:
                    ratios['interest_coverage_ratio'] = 10.0
                else:
                    ratios['interest_coverage_ratio'] = 0
            else:
                ratios['interest_coverage_ratio'] = 0
            
            # 债务保障倍数 = EBITDA / 总债务
            if 'ebitda' in financial_data.columns and 'total_debt' in financial_data.columns:
                if latest_data['total_debt'] != 0:
                    ratios['debt_service_coverage_ratio'] = latest_data['ebitda'] / latest_data['total_debt']
                elif latest_data['ebitda'] > 0:
                    ratios['debt_service_coverage_ratio'] = 10.0
                else:
                    ratios['debt_service_coverage_ratio'] = 0
            
            # 净资产收益率 = 净利润 / 净资产
            if 'net_income' in financial_data.columns:
                if 'total_equity' in financial_data.columns:
                    if latest_data['total_equity'] != 0:
                        ratios['roe'] = latest_data['net_income'] / latest_data['total_equity']
                    else:
                        ratios['roe'] = 0
                elif 'net_assets' in financial_data.columns:
                    if latest_data['net_assets'] != 0:
                        ratios['roe'] = latest_data['net_income'] / latest_data['net_assets']
                    else:
                        ratios['roe'] = 0
                else:
                    ratios['roe'] = 0
            elif 'net_profit' in financial_data.columns:
                if 'total_equity' in financial_data.columns:
                    if latest_data['total_equity'] != 0:
                        ratios['roe'] = latest_data['net_profit'] / latest_data['total_equity']
                    else:
                        ratios['roe'] = 0
                elif 'net_assets' in financial_data.columns:
                    if latest_data['net_assets'] != 0:
                        ratios['roe'] = latest_data['net_profit'] / latest_data['net_assets']
                    else:
                        ratios['roe'] = 0
                else:
                    ratios['roe'] = 0
            else:
                ratios['roe'] = 0
            
            # 总资产收益率 = 净利润 / 总资产
            if 'net_income' in financial_data.columns and 'total_assets' in financial_data.columns:
                if latest_data['total_assets'] != 0:
                    ratios['roa'] = latest_data['net_income'] / latest_data['total_assets']
                else:
                    ratios['roa'] = 0
            elif 'net_profit' in financial_data.columns and 'total_assets' in financial_data.columns:
                if latest_data['total_assets'] != 0:
                    ratios['roa'] = latest_data['net_profit'] / latest_data['total_assets']
                else:
                    ratios['roa'] = 0
            else:
                ratios['roa'] = 0
            
            # 资本回报率(ROIC) = EBIT * (1 - 税率) / (股东权益 + 有息负债)
            if 'ebit' in financial_data.columns and 'total_equity' in financial_data.columns:
                ebit = latest_data['ebit']
                total_invested_capital = latest_data['total_equity']
                if 'interest_bearing_debt' in financial_data.columns:
                    total_invested_capital += latest_data['interest_bearing_debt']
                elif 'total_debt' in financial_data.columns:
                    total_invested_capital += latest_data['total_debt']
                
                # 计算税率 (假设税率 = 所得税费用 / 税前利润)
                tax_rate = 0
                if 'income_tax' in financial_data.columns and 'ebit' in financial_data.columns and latest_data['ebit'] != 0:
                    tax_rate = latest_data['income_tax'] / latest_data['ebit'] if latest_data['income_tax'] > 0 else 0
                
                if total_invested_capital != 0:
                    ratios['roic'] = ebit * (1 - tax_rate) / total_invested_capital
                else:
                    ratios['roic'] = 0
            
            # 净利润率 = 净利润 / 营业收入
            if 'revenue' in financial_data.columns:
                if 'net_income' in financial_data.columns:
                    if latest_data['revenue'] != 0:
                        ratios['net_profit_margin'] = latest_data['net_income'] / latest_data['revenue']
                    else:
                        ratios['net_profit_margin'] = 0
                elif 'net_profit' in financial_data.columns:
                    if latest_data['revenue'] != 0:
                        ratios['net_profit_margin'] = latest_data['net_profit'] / latest_data['revenue']
                    else:
                        ratios['net_profit_margin'] = 0
                else:
                    ratios['net_profit_margin'] = 0
            
            # 毛利率 = (营业收入 - 营业成本) / 营业收入
            if 'revenue' in financial_data.columns and 'cost_of_revenue' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['gross_profit_margin'] = (latest_data['revenue'] - latest_data['cost_of_revenue']) / latest_data['revenue']
                else:
                    ratios['gross_profit_margin'] = 0
            
            # 营业利润率 = 营业利润 / 营业收入
            if 'revenue' in financial_data.columns and 'operating_profit' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['operating_profit_margin'] = latest_data['operating_profit'] / latest_data['revenue']
                else:
                    ratios['operating_profit_margin'] = 0
            
            # 总资产周转率 = 营业收入 / 平均总资产
            if 'revenue' in financial_data.columns and 'total_assets' in financial_data.columns:
                if len(financial_data) >= 2:
                    # 使用两年的平均值
                    avg_total_assets = (financial_data['total_assets'].iloc[-1] + financial_data['total_assets'].iloc[-2]) / 2
                else:
                    avg_total_assets = latest_data['total_assets']
                
                if avg_total_assets != 0:
                    ratios['asset_turnover'] = latest_data['revenue'] / avg_total_assets
                else:
                    ratios['asset_turnover'] = 0
            
            # 应收账款周转率 = 营业收入 / 平均应收账款
            if 'revenue' in financial_data.columns and 'accounts_receivable' in financial_data.columns:
                if len(financial_data) >= 2:
                    avg_receivables = (financial_data['accounts_receivable'].iloc[-1] + financial_data['accounts_receivable'].iloc[-2]) / 2
                else:
                    avg_receivables = latest_data['accounts_receivable']
                
                if avg_receivables != 0:
                    ratios['accounts_receivable_turnover'] = latest_data['revenue'] / avg_receivables
                    # 应收账款周转天数
                    ratios['days_sales_outstanding'] = 365 / ratios['accounts_receivable_turnover']
                else:
                    ratios['accounts_receivable_turnover'] = 0
                    ratios['days_sales_outstanding'] = 0
            
            # 存货周转率 = 营业成本 / 平均存货
            if 'cost_of_revenue' in financial_data.columns and 'inventory' in financial_data.columns:
                if len(financial_data) >= 2:
                    avg_inventory = (financial_data['inventory'].iloc[-1] + financial_data['inventory'].iloc[-2]) / 2
                else:
                    avg_inventory = latest_data['inventory']
                
                if avg_inventory != 0:
                    ratios['inventory_turnover'] = latest_data['cost_of_revenue'] / avg_inventory
                    # 存货周转天数
                    ratios['days_inventory_outstanding'] = 365 / ratios['inventory_turnover']
                else:
                    ratios['inventory_turnover'] = 0
                    ratios['days_inventory_outstanding'] = 0
            
            # 营业周期 = 应收账款周转天数 + 存货周转天数
            if 'days_sales_outstanding' in ratios and 'days_inventory_outstanding' in ratios:
                ratios['operating_cycle'] = ratios['days_sales_outstanding'] + ratios['days_inventory_outstanding']
            
            # 应付账款周转率 = 营业成本 / 平均应付账款
            if 'cost_of_revenue' in financial_data.columns and 'accounts_payable' in financial_data.columns:
                if len(financial_data) >= 2:
                    avg_payables = (financial_data['accounts_payable'].iloc[-1] + financial_data['accounts_payable'].iloc[-2]) / 2
                else:
                    avg_payables = latest_data['accounts_payable']
                
                if avg_payables != 0:
                    ratios['accounts_payable_turnover'] = latest_data['cost_of_revenue'] / avg_payables
                    # 应付账款周转天数
                    ratios['days_payable_outstanding'] = 365 / ratios['accounts_payable_turnover']
                else:
                    ratios['accounts_payable_turnover'] = 0
                    ratios['days_payable_outstanding'] = 0
            
            # 现金循环周期 = 营业周期 - 应付账款周转天数
            if 'operating_cycle' in ratios and 'days_payable_outstanding' in ratios:
                ratios['cash_conversion_cycle'] = ratios['operating_cycle'] - ratios['days_payable_outstanding']
            
            # 自由现金流比率 = 自由现金流 / 营业收入
            if 'free_cash_flow' in financial_data.columns and 'revenue' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['free_cash_flow_ratio'] = latest_data['free_cash_flow'] / latest_data['revenue']
                else:
                    ratios['free_cash_flow_ratio'] = 0
            
            # 自由现金流
            if 'free_cash_flow' in financial_data.columns:
                ratios['free_cash_flow'] = latest_data['free_cash_flow']
            elif all(col in financial_data.columns for col in ['cash_flow_from_operations', 'capital_expenditure']):
                # 如果没有直接提供自由现金流，使用经营活动现金流 - 资本支出计算
                ratios['free_cash_flow'] = latest_data['cash_flow_from_operations'] - latest_data['capital_expenditure']
            
            # 经营活动现金流与净利润比率
            if 'cash_flow_from_operations' in financial_data.columns:
                net_income = latest_data.get('net_income', latest_data.get('net_profit', 0))
                if net_income != 0:
                    ratios['operating_cash_flow_to_net_income_ratio'] = latest_data['cash_flow_from_operations'] / net_income
                else:
                    ratios['operating_cash_flow_to_net_income_ratio'] = 0
            
            # 资本支出比率 = 资本支出 / 营业收入
            if 'capital_expenditure' in financial_data.columns and 'revenue' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['capital_expenditure_ratio'] = latest_data['capital_expenditure'] / latest_data['revenue']
                else:
                    ratios['capital_expenditure_ratio'] = 0
            
            # 有息负债率 = 有息负债 / 总资产
            if 'interest_bearing_debt' in financial_data.columns and 'total_assets' in financial_data.columns:
                if latest_data['total_assets'] != 0:
                    ratios['interest_bearing_debt_ratio'] = latest_data['interest_bearing_debt'] / latest_data['total_assets']
                else:
                    ratios['interest_bearing_debt_ratio'] = 0
            
            # 净负债率 = (有息负债 - 货币资金) / 所有者权益
            if 'interest_bearing_debt' in financial_data.columns and 'cash' in financial_data.columns and 'total_equity' in financial_data.columns:
                net_debt = latest_data['interest_bearing_debt'] - latest_data['cash']
                if latest_data['total_equity'] != 0:
                    ratios['net_debt_ratio'] = max(0, net_debt) / latest_data['total_equity']  # 净负债率不能为负
                else:
                    ratios['net_debt_ratio'] = 0
            
            # EBITDA利息覆盖率
            if 'ebitda' in financial_data.columns and 'interest_expense' in financial_data.columns:
                if latest_data['interest_expense'] != 0:
                    ratios['ebitda_interest_coverage'] = latest_data['ebitda'] / latest_data['interest_expense']
                elif latest_data['ebitda'] > 0:
                    ratios['ebitda_interest_coverage'] = 10.0
                else:
                    ratios['ebitda_interest_coverage'] = 0
            
            # 固定资产周转率 = 营业收入 / 平均固定资产
            if 'revenue' in financial_data.columns and 'fixed_assets' in financial_data.columns:
                if len(financial_data) >= 2:
                    avg_fixed_assets = (financial_data['fixed_assets'].iloc[-1] + financial_data['fixed_assets'].iloc[-2]) / 2
                else:
                    avg_fixed_assets = latest_data['fixed_assets']
                
                if avg_fixed_assets != 0:
                    ratios['fixed_asset_turnover'] = latest_data['revenue'] / avg_fixed_assets
                else:
                    ratios['fixed_asset_turnover'] = 0
            
            # 总资产周转天数
            if 'asset_turnover' in ratios and ratios['asset_turnover'] != 0:
                ratios['asset_turnover_days'] = 365 / ratios['asset_turnover']
            
            # 成本费用利润率 = 利润总额 / 成本费用总额
            if 'total_profit' in financial_data.columns and 'cost_of_revenue' in financial_data.columns:
                # 成本费用总额 = 营业成本 + 期间费用
                cost_expense_total = latest_data['cost_of_revenue']
                for expense_col in ['operating_expenses', 'selling_expenses', 'administrative_expenses', 'research_development_expenses', 'financial_expenses']:
                    if expense_col in financial_data.columns:
                        cost_expense_total += latest_data[expense_col]
                
                if cost_expense_total != 0:
                    ratios['cost_expense_profit_margin'] = latest_data['total_profit'] / cost_expense_total
                else:
                    ratios['cost_expense_profit_margin'] = 0
            
            # 息税前利润率（EBIT Margin）
            if 'ebit' in financial_data.columns and 'revenue' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['ebit_margin'] = latest_data['ebit'] / latest_data['revenue']
                else:
                    ratios['ebit_margin'] = 0
            
            # 核心利润率 = (营业收入 - 营业成本 - 期间费用) / 营业收入
            if 'revenue' in financial_data.columns and 'cost_of_revenue' in financial_data.columns:
                # 计算期间费用
                period_expenses = 0
                for expense_col in ['selling_expenses', 'administrative_expenses', 'research_development_expenses', 'financial_expenses']:
                    if expense_col in financial_data.columns:
                        period_expenses += latest_data[expense_col]
                
                core_profit = latest_data['revenue'] - latest_data['cost_of_revenue'] - period_expenses
                if latest_data['revenue'] != 0:
                    ratios['core_profit_margin'] = core_profit / latest_data['revenue']
                else:
                    ratios['core_profit_margin'] = 0
            
            # 每股收益（EPS）
            if 'net_income' in financial_data.columns and 'total_shares' in financial_data.columns:
                if latest_data['total_shares'] != 0:
                    ratios['eps'] = latest_data['net_income'] / latest_data['total_shares']
                else:
                    ratios['eps'] = 0
            
            # 每股净资产（BVPS）
            if 'total_equity' in financial_data.columns and 'total_shares' in financial_data.columns:
                if latest_data['total_shares'] != 0:
                    ratios['bvps'] = latest_data['total_equity'] / latest_data['total_shares']
                else:
                    ratios['bvps'] = 0
            
            # 营业外收支占比
            if 'revenue' in financial_data.columns and latest_data['revenue'] != 0:
                non_operating_income = latest_data.get('non_operating_income', 0)
                non_operating_expense = latest_data.get('non_operating_expense', 0)
                non_operating_balance = non_operating_income - non_operating_expense
                ratios['non_operating_balance_ratio'] = abs(non_operating_balance) / latest_data['revenue']
            
            # 研发投入占比
            if 'research_development_expenses' in financial_data.columns and 'revenue' in financial_data.columns:
                if latest_data['revenue'] != 0:
                    ratios['rd_expense_ratio'] = latest_data['research_development_expenses'] / latest_data['revenue']
                else:
                    ratios['rd_expense_ratio'] = 0
            
            # 员工人均营收
            if 'revenue' in financial_data.columns and 'employee_count' in financial_data.columns:
                if latest_data['employee_count'] != 0:
                    ratios['revenue_per_employee'] = latest_data['revenue'] / latest_data['employee_count']
                else:
                    ratios['revenue_per_employee'] = 0
            
            # 员工人均利润
            if 'employee_count' in financial_data.columns:
                net_income = latest_data.get('net_income', latest_data.get('net_profit', 0))
                if latest_data['employee_count'] != 0:
                    ratios['profit_per_employee'] = net_income / latest_data['employee_count']
                else:
                    ratios['profit_per_employee'] = 0
            
            # 营业收入增长率
            if 'revenue' in financial_data.columns and len(financial_data) >= 2:
                prev_revenue = financial_data['revenue'].iloc[-2]
                if prev_revenue != 0:
                    ratios['revenue_growth_rate'] = (latest_data['revenue'] - prev_revenue) / prev_revenue
                else:
                    ratios['revenue_growth_rate'] = 0
            
            # 净利润增长率
            if ('net_income' in financial_data.columns or 'net_profit' in financial_data.columns) and len(financial_data) >= 2:
                if 'net_income' in financial_data.columns:
                    current_profit = latest_data['net_income']
                    prev_profit = financial_data['net_income'].iloc[-2]
                else:
                    current_profit = latest_data['net_profit']
                    prev_profit = financial_data['net_profit'].iloc[-2]
                
                if prev_profit != 0:
                    ratios['profit_growth_rate'] = (current_profit - prev_profit) / prev_profit
                else:
                    ratios['profit_growth_rate'] = 0
            
            # 总资产增长率
            if 'total_assets' in financial_data.columns and len(financial_data) >= 2:
                prev_assets = financial_data['total_assets'].iloc[-2]
                if prev_assets != 0:
                    ratios['total_assets_growth_rate'] = (latest_data['total_assets'] - prev_assets) / prev_assets
                else:
                    ratios['total_assets_growth_rate'] = 0
            
            # 净利润现金含量 = 经营活动现金流 / 净利润
            if 'cash_flow_from_operations' in financial_data.columns:
                net_income = latest_data.get('net_income', latest_data.get('net_profit', 1))  # 避免除以0
                ratios['net_income_cash_content'] = latest_data['cash_flow_from_operations'] / max(abs(net_income), 1)
            
            # 可持续增长率 = ROE * (1 - 股利支付率)
            if 'roe' in ratios and 'dividend_payout_ratio' in financial_data.columns:
                dividend_payout = latest_data['dividend_payout_ratio']
                ratios['sustainable_growth_rate'] = ratios['roe'] * (1 - dividend_payout)
            elif 'roe' in ratios:
                # 假设股利支付率为0.2
                ratios['sustainable_growth_rate'] = ratios['roe'] * 0.8
            
            self.logger.info("财务比率计算完成")
            return ratios
            
        except Exception as e:
            self.logger.error(f"计算财务比率时出现错误: {e}")
            raise

    def assess_financial_health(self, ratios: Dict[str, float]) -> Dict[str, str]:
        """
        评估财务健康状况
        :param ratios: 财务比率字典
        :return: 财务健康状况评估结果
        """
        assessment = {}

        # 从配置中获取阈值
        thresholds = self.config['analysis']['financial_ratios']

        # 1. 偿债能力评估
        # 债务股权比率评估
        debt_to_equity = ratios.get('debt_to_equity_ratio', 0)
        if debt_to_equity <= thresholds.get('debt_to_equity_threshold', 0.5):
            assessment['debt_to_equity_health'] = '良好'
        elif debt_to_equity <= thresholds.get('debt_to_equity_threshold', 0.5) * 1.5:
            assessment['debt_to_equity_health'] = '一般'
        else:
            assessment['debt_to_equity_health'] = '较差'

        # 资产负债率评估
        debt_to_asset = ratios.get('debt_to_asset_ratio', 0)
        if debt_to_asset <= 0.5:  # 行业标准：资产负债率低于50%为良好
            assessment['debt_to_asset_health'] = '良好'
        elif debt_to_asset <= 0.7:
            assessment['debt_to_asset_health'] = '一般'
        else:
            assessment['debt_to_asset_health'] = '较差'
        
        # 流动比率评估
        current_ratio = ratios.get('current_ratio', 0)
        if current_ratio >= thresholds.get('current_ratio_threshold', 1.0):
            assessment['current_ratio_health'] = '良好'
        elif current_ratio >= thresholds.get('current_ratio_threshold', 1.0) * 0.7:
            assessment['current_ratio_health'] = '一般'
        else:
            assessment['current_ratio_health'] = '较差'
        
        # 速动比率评估
        quick_ratio = ratios.get('quick_ratio', 0)
        if quick_ratio >= 0.8:  # 行业标准：速动比率高于0.8为良好
            assessment['quick_ratio_health'] = '良好'
        elif quick_ratio >= 0.5:
            assessment['quick_ratio_health'] = '一般'
        else:
            assessment['quick_ratio_health'] = '较差'
        
        # 现金比率评估
        cash_ratio = ratios.get('cash_ratio', 0)
        if cash_ratio >= 0.2:  # 现金比率高于20%为良好
            assessment['cash_ratio_health'] = '良好'
        elif cash_ratio >= 0.1:
            assessment['cash_ratio_health'] = '一般'
        else:
            assessment['cash_ratio_health'] = '较差'
        
        # 利息保障倍数评估
        interest_coverage = ratios.get('interest_coverage_ratio', 0)
        if interest_coverage >= 3.0:  # 行业标准：利息保障倍数高于3为良好
            assessment['interest_coverage_health'] = '良好'
        elif interest_coverage >= 1.5:
            assessment['interest_coverage_health'] = '一般'
        else:
            assessment['interest_coverage_health'] = '较差'
        
        # 债务保障倍数评估
        debt_service_coverage = ratios.get('debt_service_coverage_ratio', 0)
        if debt_service_coverage >= 2.0:  # 债务保障倍数高于2为良好
            assessment['debt_service_coverage_health'] = '良好'
        elif debt_service_coverage >= 1.2:
            assessment['debt_service_coverage_health'] = '一般'
        else:
            assessment['debt_service_coverage_health'] = '较差'
        
        # 2. 盈利能力评估
        # 净资产收益率评估
        roe = ratios.get('roe', 0)
        if roe >= thresholds.get('roe_threshold', 0.1):
            assessment['roe_health'] = '良好'
        elif roe >= thresholds.get('roe_threshold', 0.1) * 0.5:
            assessment['roe_health'] = '一般'
        elif roe >= 0:
            assessment['roe_health'] = '较差'
        else:
            assessment['roe_health'] = '极差'
        
        # 总资产收益率评估
        roa = ratios.get('roa', 0)
        if roa >= 0.05:  # 行业标准：总资产收益率高于5%为良好
            assessment['roa_health'] = '良好'
        elif roa >= 0.02:
            assessment['roa_health'] = '一般'
        elif roa >= 0:
            assessment['roa_health'] = '较差'
        else:
            assessment['roa_health'] = '极差'
        
        # 资本回报率(ROIC)评估
        roic = ratios.get('roic', 0)
        if roic >= 0.12:  # ROIC高于12%为良好
            assessment['roic_health'] = '良好'
        elif roic >= 0.08:
            assessment['roic_health'] = '一般'
        elif roic >= 0:
            assessment['roic_health'] = '较差'
        else:
            assessment['roic_health'] = '极差'
        
        # 毛利率评估
        gross_profit_margin = ratios.get('gross_profit_margin', 0)
        if gross_profit_margin >= 0.3:  # 行业标准：毛利率高于30%为良好
            assessment['gross_profit_margin_health'] = '良好'
        elif gross_profit_margin >= 0.15:
            assessment['gross_profit_margin_health'] = '一般'
        else:
            assessment['gross_profit_margin_health'] = '较差'
        
        # 营业利润率评估
        operating_profit_margin = ratios.get('operating_profit_margin', 0)
        if operating_profit_margin >= 0.2:
            assessment['operating_profit_margin_health'] = '良好'
        elif operating_profit_margin >= 0.1:
            assessment['operating_profit_margin_health'] = '一般'
        elif operating_profit_margin >= 0:
            assessment['operating_profit_margin_health'] = '较差'
        else:
            assessment['operating_profit_margin_health'] = '极差'
        
        # 净利润率评估
        net_profit_margin = ratios.get('net_profit_margin', 0)
        if net_profit_margin >= 0.15:  # 行业标准：净利润率高于15%为良好
            assessment['net_profit_margin_health'] = '良好'
        elif net_profit_margin >= 0.05:
            assessment['net_profit_margin_health'] = '一般'
        elif net_profit_margin >= 0:
            assessment['net_profit_margin_health'] = '较差'
        else:
            assessment['net_profit_margin_health'] = '极差'
        
        # 3. 运营效率评估
        # 总资产周转率评估
        asset_turnover = ratios.get('asset_turnover', 0)
        if asset_turnover >= 1.2:
            assessment['asset_turnover_health'] = '良好'
        elif asset_turnover >= 0.8:
            assessment['asset_turnover_health'] = '一般'
        else:
            assessment['asset_turnover_health'] = '较差'
        
        # 应收账款周转率评估
        accounts_receivable_turnover = ratios.get('accounts_receivable_turnover', 0)
        if accounts_receivable_turnover >= 8:
            assessment['accounts_receivable_turnover_health'] = '良好'
        elif accounts_receivable_turnover >= 5:
            assessment['accounts_receivable_turnover_health'] = '一般'
        else:
            assessment['accounts_receivable_turnover_health'] = '较差'
        
        # 存货周转率评估
        inventory_turnover = ratios.get('inventory_turnover', 0)
        if inventory_turnover >= 12:
            assessment['inventory_turnover_health'] = '良好'
        elif inventory_turnover >= 6:
            assessment['inventory_turnover_health'] = '一般'
        else:
            assessment['inventory_turnover_health'] = '较差'
        
        # 现金循环周期评估
        cash_conversion_cycle = ratios.get('cash_conversion_cycle', 0)
        if cash_conversion_cycle <= 30:  # 现金循环周期低于30天为良好
            assessment['cash_conversion_cycle_health'] = '良好'
        elif cash_conversion_cycle <= 90:
            assessment['cash_conversion_cycle_health'] = '一般'
        else:
            assessment['cash_conversion_cycle_health'] = '较差'
        
        # 4. 发展能力评估
        # 营业收入增长率评估
        revenue_growth = ratios.get('revenue_growth_rate', 0)
        if revenue_growth >= 0.15:
            assessment['revenue_growth_health'] = '良好'
        elif revenue_growth >= 0.05:
            assessment['revenue_growth_health'] = '一般'
        else:
            assessment['revenue_growth_health'] = '较差'
        
        # 净利润增长率评估
        profit_growth = ratios.get('profit_growth_rate', 0)
        if profit_growth >= 0.15:
            assessment['profit_growth_health'] = '良好'
        elif profit_growth >= 0.05:
            assessment['profit_growth_health'] = '一般'
        else:
            assessment['profit_growth_health'] = '较差'
        
        # 总资产增长率评估
        total_assets_growth = ratios.get('total_assets_growth_rate', 0)
        if total_assets_growth >= 0.1:
            assessment['total_assets_growth_health'] = '良好'
        elif total_assets_growth >= 0:
            assessment['total_assets_growth_health'] = '一般'
        else:
            assessment['total_assets_growth_health'] = '较差'
        
        # 5. 现金流量评估
        # 自由现金流比率评估
        free_cash_flow_ratio = ratios.get('free_cash_flow_ratio', 0)
        if free_cash_flow_ratio >= 0.1:
            assessment['free_cash_flow_ratio_health'] = '良好'
        elif free_cash_flow_ratio >= 0.02:
            assessment['free_cash_flow_ratio_health'] = '一般'
        elif free_cash_flow_ratio >= 0:
            assessment['free_cash_flow_ratio_health'] = '较差'
        else:
            assessment['free_cash_flow_ratio_health'] = '极差'
        
        # 6. 可持续发展能力评估
        # 可持续增长率评估
        sustainable_growth_rate = ratios.get('sustainable_growth_rate', 0)
        if sustainable_growth_rate >= 0.12:
            assessment['sustainable_growth_rate_health'] = '良好'
        elif sustainable_growth_rate >= 0.06:
            assessment['sustainable_growth_rate_health'] = '一般'
        else:
            assessment['sustainable_growth_rate_health'] = '较差'
        
        self.logger.info("财务健康状况评估完成")
        return assessment

    def generate_financial_insights(self, financial_data: pd.DataFrame, ratios: Dict[str, float]) -> str:
        """
        生成财务洞察，按照提示词要求分为多个维度
        :param financial_data: 财务数据
        :param ratios: 财务比率
        :return: 财务洞察文本
        """
        insights = ["# 财务洞察分析", ""]
        
        # 1. 总体财务状况概览
        insights.append("## 1. 总体财务状况概览")
        
        # 评估整体财务健康状况
        debt_to_asset = ratios.get('debt_to_asset_ratio', 0)
        roe = ratios.get('roe', 0)
        current_ratio = ratios.get('current_ratio', 0)
        revenue_growth = ratios.get('revenue_growth_rate', 0)
        
        overall_status = ""
        if debt_to_asset < 0.5 and roe > 0.15 and current_ratio > 1.5 and revenue_growth > 0.1:
            overall_status = "优秀，财务结构稳健，盈利能力强，短期偿债能力充足，收入增长迅速"
        elif debt_to_asset < 0.6 and roe > 0.08 and current_ratio > 1.2 and revenue_growth > 0.05:
            overall_status = "良好，财务状况健康，盈利能力较强，短期偿债能力充足"
        elif debt_to_asset < 0.7 and roe > 0.03 and current_ratio > 0.8:
            overall_status = "一般，财务状况基本健康，但存在一定优化空间"
        else:
            overall_status = "较差，财务状况存在明显问题，需要重点关注和改进"
        
        insights.append(f"公司整体财务状况{overall_status}。")
        insights.append("")
        
        # 2. 盈利能力分析
        insights.append("## 2. 盈利能力分析")
        
        # 核心盈利能力指标
        gross_profit_margin = ratios.get('gross_profit_margin', 0)
        net_profit_margin = ratios.get('net_profit_margin', 0)
        roa = ratios.get('roa', 0)
        roic = ratios.get('roic', 0)
        
        insights.append("### 2.1 核心盈利指标")
        insights.append(f"- 毛利率: {gross_profit_margin:.2%}，体现产品或服务的基本盈利空间")
        insights.append(f"- 净利率: {net_profit_margin:.2%}，反映企业整体盈利水平")
        insights.append(f"- 总资产收益率(ROA): {roa:.2%}，衡量资产的整体盈利效率")
        insights.append(f"- 资本回报率(ROIC): {roic:.2%}，评估投入资本的回报水平")
        insights.append("")
        
        # 盈利质量分析
        operating_profit_margin = ratios.get('operating_profit_margin', 0)
        ebit_margin = ratios.get('ebit_margin', 0)
        cost_expense_profit_margin = ratios.get('cost_expense_profit_margin', 0)
        
        insights.append("### 2.2 盈利质量分析")
        insights.append(f"- 营业利润率: {operating_profit_margin:.2%}，反映核心业务盈利能力")
        insights.append(f"- EBIT利润率: {ebit_margin:.2%}，剔除利息和税收影响的盈利水平")
        insights.append(f"- 成本费用利润率: {cost_expense_profit_margin:.2%}，体现成本控制效率")
        
        # 盈利趋势分析
        if 'revenue' in financial_data.columns and len(financial_data) >= 3:
            revenue_growth_avg = financial_data['revenue'].pct_change().mean()
            profit_growth_avg = financial_data.get('net_income', financial_data.get('net_profit')).pct_change().mean()
            insights.append("")
            insights.append("### 2.3 盈利趋势分析")
            insights.append(f"- 营业收入平均增长率: {revenue_growth_avg:.2%}，反映市场扩张速度")
            insights.append(f"- 净利润平均增长率: {profit_growth_avg:.2%}，体现盈利增长潜力")
            
            if profit_growth_avg > revenue_growth_avg:
                insights.append("- 利润增长快于收入增长，说明成本控制有效或产品结构优化")
            elif profit_growth_avg < revenue_growth_avg:
                insights.append("- 利润增长慢于收入增长，需关注成本控制和盈利质量")
        insights.append("")
        
        # 3. 偿债能力分析
        insights.append("## 3. 偿债能力分析")
        
        # 短期偿债能力
        current_ratio = ratios.get('current_ratio', 0)
        quick_ratio = ratios.get('quick_ratio', 0)
        cash_ratio = ratios.get('cash_ratio', 0)
        
        insights.append("### 3.1 短期偿债能力")
        insights.append(f"- 流动比率: {current_ratio:.2f}，衡量短期资产对短期负债的覆盖能力")
        insights.append(f"- 速动比率: {quick_ratio:.2f}，剔除存货影响的短期偿债能力")
        insights.append(f"- 现金比率: {cash_ratio:.2%}，反映最直接的短期偿债能力")
        
        # 长期偿债能力
        debt_to_asset = ratios.get('debt_to_asset_ratio', 0)
        debt_to_equity = ratios.get('debt_to_equity_ratio', 0)
        interest_coverage = ratios.get('interest_coverage_ratio', 0)
        ebitda_interest_coverage = ratios.get('ebitda_interest_coverage', 0)
        
        insights.append("")
        insights.append("### 3.2 长期偿债能力")
        insights.append(f"- 资产负债率: {debt_to_asset:.2%}，反映总资产中负债的占比")
        insights.append(f"- 债务股权比率: {debt_to_equity:.2f}，衡量负债与股东权益的比例")
        insights.append(f"- 利息保障倍数: {interest_coverage:.2f}倍，反映利润对利息的覆盖能力")
        insights.append(f"- EBITDA利息覆盖率: {ebitda_interest_coverage:.2f}倍，体现现金流对利息的保障能力")
        
        # 财务杠杆分析
        equity_multiplier = debt_to_equity + 1 if debt_to_equity > 0 else 1
        insights.append("")
        insights.append("### 3.3 财务杠杆分析")
        insights.append(f"- 权益乘数: {equity_multiplier:.2f}，反映财务杠杆水平")
        if equity_multiplier > 2.5:
            insights.append("- 财务杠杆水平较高，可能带来较高财务风险")
        elif equity_multiplier < 1.5:
            insights.append("- 财务杠杆水平较低，资本结构较为保守")
        else:
            insights.append("- 财务杠杆水平适中，风险与收益平衡")
        insights.append("")
        
        # 4. 运营效率分析
        insights.append("## 4. 运营效率分析")
        
        # 资产周转效率
        asset_turnover = ratios.get('asset_turnover', 0)
        fixed_asset_turnover = ratios.get('fixed_asset_turnover', 0)
        asset_turnover_days = ratios.get('asset_turnover_days', 0)
        
        insights.append("### 4.1 资产周转效率")
        insights.append(f"- 总资产周转率: {asset_turnover:.2f}次/年，衡量总资产的运营效率")
        insights.append(f"- 总资产周转天数: {asset_turnover_days:.1f}天，反映资产周转速度")
        insights.append(f"- 固定资产周转率: {fixed_asset_turnover:.2f}次/年，评估固定资产利用效率")
        
        # 营运资金管理
        days_sales_outstanding = ratios.get('days_sales_outstanding', 0)
        days_inventory_outstanding = ratios.get('days_inventory_outstanding', 0)
        days_payable_outstanding = ratios.get('days_payable_outstanding', 0)
        cash_conversion_cycle = ratios.get('cash_conversion_cycle', 0)
        
        insights.append("")
        insights.append("### 4.2 营运资金管理")
        insights.append(f"- 应收账款周转天数: {days_sales_outstanding:.1f}天，反映应收账款回收速度")
        insights.append(f"- 存货周转天数: {days_inventory_outstanding:.1f}天，衡量存货管理效率")
        insights.append(f"- 应付账款周转天数: {days_payable_outstanding:.1f}天，体现对供应商的议价能力")
        insights.append(f"- 现金转换周期: {cash_conversion_cycle:.1f}天，反映营运资金周转效率")
        
        if cash_conversion_cycle < 0:
            insights.append("- 现金转换周期为负，说明企业利用供应商资金支持运营，资金效率高")
        elif cash_conversion_cycle < 30:
            insights.append("- 现金转换周期较短，营运资金管理效率高")
        elif cash_conversion_cycle > 90:
            insights.append("- 现金转换周期较长，营运资金占用较多，需优化资金管理")
        insights.append("")
        
        # 5. 现金流质量分析
        insights.append("## 5. 现金流质量分析")
        
        # 经营现金流质量
        operating_cash_flow_to_net_income_ratio = ratios.get('operating_cash_flow_to_net_income_ratio', 0)
        net_income_cash_content = ratios.get('net_income_cash_content', 0)
        
        insights.append("### 5.1 经营现金流质量")
        insights.append(f"- 经营现金流与净利润比率: {operating_cash_flow_to_net_income_ratio:.2f}，反映盈利的现金实现程度")
        insights.append(f"- 净利润现金含量: {net_income_cash_content:.2f}，体现净利润的现金质量")
        
        if operating_cash_flow_to_net_income_ratio > 1.2:
            insights.append("- 经营现金流质量优秀，盈利的现金实现程度高")
        elif operating_cash_flow_to_net_income_ratio > 0.8:
            insights.append("- 经营现金流质量良好，盈利的现金实现程度较高")
        elif operating_cash_flow_to_net_income_ratio < 0.5:
            insights.append("- 经营现金流质量较差，盈利的现金实现程度低，需关注盈利真实性")
        
        # 自由现金流分析
        free_cash_flow = ratios.get('free_cash_flow', 0)
        free_cash_flow_ratio = ratios.get('free_cash_flow_ratio', 0)
        
        insights.append("")
        insights.append("### 5.2 自由现金流分析")
        insights.append(f"- 自由现金流: {free_cash_flow:,.2f}万元，反映企业产生可自由支配现金的能力")
        insights.append(f"- 自由现金流比率: {free_cash_flow_ratio:.2%}，体现自由现金流对收入的贡献")
        
        if free_cash_flow > 0:
            insights.append("- 自由现金流为正，企业有能力进行分红、再投资或偿还债务")
        else:
            insights.append("- 自由现金流为负，企业可能需要外部融资支持发展")
        
        # 现金流结构分析
        insights.append("")
        insights.append("### 5.3 现金流结构分析")
        insights.append("- 经营活动现金流: 反映核心业务产生现金的能力")
        insights.append("- 投资活动现金流: 体现企业的投资扩张或资产处置情况")
        insights.append("- 筹资活动现金流: 反映企业的融资和分红情况")
        insights.append("")
        
        # 6. 发展能力分析
        insights.append("## 6. 发展能力分析")
        
        revenue_growth = ratios.get('revenue_growth_rate', 0)
        profit_growth = ratios.get('profit_growth_rate', 0)
        total_assets_growth = ratios.get('total_assets_growth_rate', 0)
        sustainable_growth_rate = ratios.get('sustainable_growth_rate', 0)
        
        insights.append(f"- 营业收入增长率: {revenue_growth:.2%}，反映市场扩张速度")
        insights.append(f"- 净利润增长率: {profit_growth:.2%}，体现盈利增长潜力")
        insights.append(f"- 总资产增长率: {total_assets_growth:.2%}，反映资产规模扩张情况")
        insights.append(f"- 可持续增长率: {sustainable_growth_rate:.2%}，评估企业在现有资本结构下的可持续增长能力")
        
        if revenue_growth > sustainable_growth_rate:
            insights.append("- 实际增长超过可持续增长，可能需要外部融资支持或调整资本结构")
        elif revenue_growth < sustainable_growth_rate:
            insights.append("- 实际增长低于可持续增长，企业有潜力进一步提升增长速度")
        insights.append("")
        
        # 7. 杜邦分析
        insights.append("## 7. 杜邦分析")
        if ratios.get('roe') is not None and ratios.get('net_profit_margin') is not None and ratios.get('asset_turnover') is not None:
            equity_multiplier = debt_to_equity + 1
            insights.append(f"- 净资产收益率(ROE) = 净利润率 × 资产周转率 × 权益乘数")
            insights.append(f"- 即: {ratios.get('roe', 0):.2%} = {ratios.get('net_profit_margin', 0):.2%} × {ratios.get('asset_turnover', 0):.2f} × {equity_multiplier:.2f}")
            
            # 分析ROE的主要驱动因素
            if ratios.get('net_profit_margin', 0) > 0.15:
                insights.append("- ROE主要驱动因素: 较高的净利润率，体现产品或服务的高盈利性")
            elif ratios.get('asset_turnover', 0) > 1.5:
                insights.append("- ROE主要驱动因素: 较高的资产周转速度，体现高效的资产管理")
            elif equity_multiplier > 2.5:
                insights.append("- ROE主要驱动因素: 较高的财务杠杆，体现资本结构的杠杆效应")
            else:
                insights.append("- ROE驱动因素均衡，净利润率、资产周转率和权益乘数协同作用")
        insights.append("")
        
        # 8. 行业对比分析
        insights.append("## 8. 行业对比分析")
        insights.append("### 8.1 关键指标行业对比")
        
        # 假设行业平均水平（实际项目中应使用真实行业数据）
        industry_averages = {
            'gross_profit_margin': 0.35,
            'net_profit_margin': 0.08,
            'roa': 0.05,
            'roic': 0.09,
            'debt_to_asset_ratio': 0.65,
            'current_ratio': 1.5,
            'asset_turnover': 0.7,
            'revenue_growth_rate': 0.07
        }
        
        for key, industry_avg in industry_averages.items():
            if key in ratios:
                company_val = ratios[key]
                if isinstance(company_val, (int, float)):
                    if key.endswith('_rate') or key.endswith('_margin') or key == 'debt_to_asset_ratio':
                        company_val = company_val * 100
                        industry_avg = industry_avg * 100
                        unit = '%'
                    elif key == 'current_ratio' or key == 'asset_turnover':
                        unit = '倍'
                    else:
                        unit = ''
                    
                    comparison = "高于" if company_val > industry_avg else "低于"
                    difference = abs(company_val - industry_avg)
                    insights.append(f"- {key.replace('_', ' ').title()}: {company_val:.1f}{unit} {comparison}行业平均{industry_avg:.1f}{unit} ({difference:.1f}{unit})")
        insights.append("")
        
        # 9. 风险提示与改进建议
        insights.append("## 9. 风险提示与改进建议")
        
        # 识别主要风险点
        risks = []
        
        # 债务风险
        if ratios.get('debt_to_asset_ratio', 0) > 0.7:
            risks.append(f"1. **债务风险**: 资产负债率过高({ratios.get('debt_to_asset_ratio', 0):.2%})，建议优化资本结构，降低债务水平，提高财务稳健性。")
        
        # 盈利能力风险
        if ratios.get('net_profit_margin', 0) < 0.05:
            risks.append(f"2. **盈利能力风险**: 净利润率较低({ratios.get('net_profit_margin', 0):.2%})，建议优化成本结构，提高产品或服务附加值，加强费用控制。")
        
        # 短期偿债风险
        if ratios.get('current_ratio', 0) < 1:
            risks.append(f"3. **短期偿债风险**: 流动比率不足({ratios.get('current_ratio', 0):.2f})，建议加强应收账款管理，优化存货结构，提高流动资产变现能力，合理安排债务到期结构。")
        
        # 收入增长风险
        if ratios.get('revenue_growth_rate', 0) < 0:
            risks.append(f"4. **收入增长风险**: 收入出现负增长({ratios.get('revenue_growth_rate', 0):.2%})，建议拓展新市场，开发新产品或服务，寻找新的增长点，优化客户结构。")
        
        # 资产运营效率风险
        if ratios.get('asset_turnover', 0) < 0.5:
            risks.append(f"5. **资产运营效率风险**: 资产周转率较低({ratios.get('asset_turnover', 0):.2f})，建议优化资产结构，处置低效资产，提高资产利用效率，加强资产管理。")
        
        # 现金流风险
        if ratios.get('operating_cash_flow_to_net_income_ratio', 0) < 0.5:
            risks.append(f"6. **现金流风险**: 经营现金流与净利润比率较低({ratios.get('operating_cash_flow_to_net_income_ratio', 0):.2f})，建议加强应收账款回收，优化付款周期，提高盈利的现金实现程度。")
        
        # 毛利率风险
        if ratios.get('gross_profit_margin', 0) < 0.25:
            risks.append(f"7. **毛利率风险**: 毛利率较低({ratios.get('gross_profit_margin', 0):.2%})，建议优化产品结构，提高高毛利率产品的销售占比，加强成本控制，提升产品附加值。")
        
        if risks:
            insights.extend(risks)
        else:
            insights.append("1. 公司财务状况整体良好，暂未发现重大风险点。")
        
        # 10. 未来展望与建议
        insights.append("")
        insights.append("## 10. 未来展望与建议")
        
        # 基于历史趋势预测未来
        if 'revenue' in financial_data.columns and len(financial_data) >= 3:
            # 简单线性趋势预测
            revenue_growth_avg = financial_data['revenue'].pct_change().mean()
            if revenue_growth_avg > 0.15:
                insights.append(f"- 收入趋势: 基于过去几年的平均增长率({revenue_growth_avg:.2%})，预计未来收入将继续保持较快增长。")
            elif revenue_growth_avg > 0.05:
                insights.append(f"- 收入趋势: 基于过去几年的平均增长率({revenue_growth_avg:.2%})，预计未来收入将保持稳定增长。")
            else:
                insights.append(f"- 收入趋势: 基于过去几年的平均增长率({revenue_growth_avg:.2%})，预计未来收入增长压力较大，需加强市场拓展。")
        
        # 综合建议
        insights.append("")
        insights.append("### 综合建议")
        insights.append("1. **优化资本结构**: 根据公司发展阶段和行业特点，合理调整负债与权益比例，平衡风险与收益。")
        insights.append("2. **提升盈利能力**: 加强成本控制，优化产品结构，提高高附加值产品的销售占比，增强核心竞争力。")
        insights.append("3. **加强营运资金管理**: 优化应收账款和存货管理，缩短现金转换周期，提高资金使用效率。")
        insights.append("4. **关注现金流质量**: 提高盈利的现金实现程度，增强自由现金流生成能力，确保企业可持续发展。")
        insights.append("5. **制定合理增长策略**: 根据可持续增长率，制定合理的发展规划，避免过度扩张导致的财务风险。")
        insights.append("6. **定期进行财务健康检查**: 建立财务预警机制，定期评估财务状况，及时发现和应对潜在风险。")
        
        # 综合结论
        insights.append("")
        insights.append("## 11. 综合结论")
        
        if debt_to_asset < 0.6 and roe > 0.1 and current_ratio > 1.2 and operating_cash_flow_to_net_income_ratio > 0.8:
            insights.append("- **结论**: 公司财务状况优秀，盈利能力强，偿债能力充足，运营效率高，现金流质量良好，具备较强的可持续发展能力。")
        elif debt_to_asset < 0.7 and roe > 0.05 and current_ratio > 1.0:
            insights.append("- **结论**: 公司财务状况良好，盈利能力较强，偿债能力充足，具备一定的可持续发展能力，但存在一定优化空间。")
        elif debt_to_asset < 0.8 and roe > 0.02:
            insights.append("- **结论**: 公司财务状况基本健康，但存在盈利能力不足、偿债压力较大或现金流质量较差等问题，需要重点关注和改进。")
        else:
            insights.append("- **结论**: 公司财务状况存在明显问题，面临较大的财务风险，需要采取积极措施改善财务状况。")
        
        insights.append("- **建议重点关注**: 定期监控关键财务指标，建立财务预警机制，及时发现和应对潜在风险，确保企业可持续发展。")
        
        return "\n".join(insights)