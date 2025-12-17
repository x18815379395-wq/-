"""
财务可视化模块
负责生成财务数据的各种图表
"""

import os
import logging
from typing import Dict, Any, List
import matplotlib
matplotlib.use('Agg')  # Set non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
from datetime import datetime


class FinancialVisualizer:
    """
    财务可视化器
    负责生成各种财务图表
    """
    def __init__(self, config: Dict[str, Any]):
        """
        初始化财务可视化器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.logger.info("财务可视化器初始化完成")
        
        # 设置matplotlib中文显示
        plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans']  # 用来正常显示中文标签
        plt.rcParams['axes.unicode_minus'] = False  # 用来正常显示负号
        
        # 设置图表样式
        sns.set_style("whitegrid")
        sns.set_palette("husl")
        
        # 图表输出目录
        self.output_dir = config.get('visualization_output_dir', 'output/charts')
        os.makedirs(self.output_dir, exist_ok=True)
    
    def generate_revenue_profit_trend(self, financial_data: pd.DataFrame, output_file: str = None) -> str:
        """
        生成收入和利润趋势图
        :param financial_data: 财务数据
        :param output_file: 输出文件路径
        :return: 生成的图表文件路径
        """
        try:
            if 'revenue' not in financial_data.columns:
                self.logger.error("财务数据中缺少revenue列")
                return ""
            
            # 确定利润列
            profit_col = 'net_income' if 'net_income' in financial_data.columns else 'net_profit' if 'net_profit' in financial_data.columns else None
            if profit_col is None:
                self.logger.error("财务数据中缺少净利润列")
                return ""
            
            # 创建图表
            fig, ax1 = plt.subplots(figsize=(12, 6))
            
            # 绘制收入趋势
            ax1.plot(financial_data.index, financial_data['revenue'], label='营业收入', marker='o', color='blue', linewidth=2)
            ax1.set_xlabel('年份')
            ax1.set_ylabel('营业收入', color='blue')
            ax1.tick_params(axis='y', labelcolor='blue')
            
            # 创建第二个y轴用于利润
            ax2 = ax1.twinx()
            ax2.plot(financial_data.index, financial_data[profit_col], label='净利润', marker='s', color='red', linewidth=2)
            ax2.set_ylabel('净利润', color='red')
            ax2.tick_params(axis='y', labelcolor='red')
            
            # 设置图表标题
            plt.title('营业收入与净利润趋势图', fontsize=14, fontweight='bold')
            
            # 添加图例
            lines1, labels1 = ax1.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax1.legend(lines1 + lines2, labels1 + labels2, loc='best')
            
            # 自动调整布局
            plt.tight_layout()
            
            # 保存图表
            if not output_file:
                output_file = os.path.join(self.output_dir, f'revenue_profit_trend_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            self.logger.info(f"收入和利润趋势图生成成功: {output_file}")
            return output_file
        except Exception as e:
            self.logger.error(f"生成收入和利润趋势图失败: {e}")
            return ""
    
    def generate_financial_ratios_comparison(self, ratios: Dict[str, float], industry_benchmarks: Dict[str, float] = None, output_file: str = None) -> str:
        """
        生成财务比率对比图
        :param ratios: 公司财务比率
        :param industry_benchmarks: 行业基准比率
        :param output_file: 输出文件路径
        :return: 生成的图表文件路径
        """
        try:
            if not ratios:
                self.logger.error("财务比率数据为空")
                return ""
            
            # 选择需要显示的关键比率
            key_ratios = {
                'debt_to_asset_ratio': '资产负债率',
                'current_ratio': '流动比率',
                'roe': '净资产收益率',
                'net_profit_margin': '净利润率',
                'asset_turnover': '资产周转率',
                'revenue_growth_rate': '收入增长率'
            }
            
            # 过滤有效比率
            filtered_ratios = {key_ratios.get(k, k): v for k, v in ratios.items() if k in key_ratios}
            
            if not filtered_ratios:
                self.logger.error("没有找到有效的关键比率数据")
                return ""
            
            # 创建图表
            fig, ax = plt.subplots(figsize=(14, 8))
            
            # 设置图表数据
            ratio_names = list(filtered_ratios.keys())
            company_values = list(filtered_ratios.values())
            
            # 行业基准数据
            if industry_benchmarks:
                industry_values = [industry_benchmarks.get(k, 0) for k in key_ratios if k in filtered_ratios]
                
                # 创建柱状图
                bar_width = 0.35
                x = range(len(ratio_names))
                ax.bar([i - bar_width/2 for i in x], company_values, width=bar_width, label='公司', color='#4285F4')
                ax.bar([i + bar_width/2 for i in x], industry_values, width=bar_width, label='行业基准', color='#EA4335')
            else:
                # 创建柱状图
                ax.bar(ratio_names, company_values, color='#4285F4')
            
            # 设置图表标题和标签
            plt.title('关键财务比率对比分析', fontsize=14, fontweight='bold')
            plt.xlabel('财务比率')
            plt.ylabel('比率值')
            
            # 添加数据标签
            for i, v in enumerate(company_values):
                ax.text(i if not industry_benchmarks else i - bar_width/2, v + max(company_values)*0.02, f'{v:.2%}' if '率' in ratio_names[i] or 'margin' in ratio_names[i].lower() else f'{v:.2f}', 
                       ha='center', va='bottom', fontweight='bold')
            
            if industry_benchmarks:
                for i, v in enumerate(industry_values):
                    ax.text(i + bar_width/2, v + max(company_values + industry_values)*0.02, f'{v:.2%}' if '率' in ratio_names[i] or 'margin' in ratio_names[i].lower() else f'{v:.2f}', 
                           ha='center', va='bottom', fontweight='bold')
            
            # 旋转x轴标签
            plt.xticks(rotation=45)
            
            # 添加图例
            if industry_benchmarks:
                plt.legend()
            
            # 自动调整布局
            plt.tight_layout()
            
            # 保存图表
            if not output_file:
                output_file = os.path.join(self.output_dir, f'financial_ratios_comparison_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            self.logger.info(f"财务比率对比图生成成功: {output_file}")
            return output_file
        except Exception as e:
            self.logger.error(f"生成财务比率对比图失败: {e}")
            return ""
    
    def generate_balance_sheet_pie(self, financial_data: pd.DataFrame, output_file: str = None) -> str:
        """
        生成资产负债表饼图
        :param financial_data: 财务数据
        :param output_file: 输出文件路径
        :return: 生成的图表文件路径
        """
        try:
            # 获取最新年份的数据
            latest_data = financial_data.iloc[-1] if len(financial_data) > 0 else None
            if latest_data is None:
                self.logger.error("财务数据为空")
                return ""
            
            # 创建子图
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
            
            # 1. 资产结构饼图
            asset_categories = {
                '流动资产': latest_data.get('current_assets', 0),
                '非流动资产': latest_data.get('total_assets', 0) - latest_data.get('current_assets', 0)
            }
            
            # 过滤掉值为0的类别
            asset_categories = {k: v for k, v in asset_categories.items() if v > 0}
            
            if asset_categories:
                ax1.pie(asset_categories.values(), labels=asset_categories.keys(), autopct='%1.1f%%', startangle=90, colors=['#4285F4', '#34A853'])
                ax1.set_title('资产结构', fontsize=12, fontweight='bold')
            
            # 2. 负债结构饼图
            liability_categories = {
                '流动负债': latest_data.get('current_liabilities', 0),
                '非流动负债': latest_data.get('total_liabilities', 0) - latest_data.get('current_liabilities', 0),
                '所有者权益': latest_data.get('total_equity', 0)
            }
            
            # 过滤掉值为0的类别
            liability_categories = {k: v for k, v in liability_categories.items() if v > 0}
            
            if liability_categories:
                ax2.pie(liability_categories.values(), labels=liability_categories.keys(), autopct='%1.1f%%', startangle=90, colors=['#EA4335', '#FBBC05', '#34A853'])
                ax2.set_title('负债与所有者权益结构', fontsize=12, fontweight='bold')
            
            # 设置总标题
            fig.suptitle('资产负债结构分析', fontsize=14, fontweight='bold')
            
            # 自动调整布局
            plt.tight_layout()
            
            # 保存图表
            if not output_file:
                output_file = os.path.join(self.output_dir, f'balance_sheet_pie_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            self.logger.info(f"资产负债表饼图生成成功: {output_file}")
            return output_file
        except Exception as e:
            self.logger.error(f"生成资产负债表饼图失败: {e}")
            return ""
    
    def generate_dupont_analysis_chart(self, ratios: Dict[str, float], output_file: str = None) -> str:
        """
        生成杜邦分析图表
        :param ratios: 财务比率
        :param output_file: 输出文件路径
        :return: 生成的图表文件路径
        """
        try:
            # 检查关键比率是否存在
            required_ratios = ['net_profit_margin', 'asset_turnover', 'debt_to_equity_ratio']
            for ratio in required_ratios:
                if ratio not in ratios:
                    self.logger.error(f"缺少杜邦分析所需的关键比率: {ratio}")
                    return ""
            
            # 计算杜邦分析的三个组成部分
            net_profit_margin = ratios['net_profit_margin']
            asset_turnover = ratios['asset_turnover']
            equity_multiplier = ratios['debt_to_equity_ratio'] + 1
            roe = net_profit_margin * asset_turnover * equity_multiplier
            
            # 创建图表
            fig, ax = plt.subplots(figsize=(12, 6))
            
            # 绘制杜邦分析的三个组成部分
            components = ['净利润率', '资产周转率', '权益乘数', '净资产收益率(ROE)']
            values = [net_profit_margin, asset_turnover, equity_multiplier, roe]
            colors = ['#4285F4', '#34A853', '#FBBC05', '#EA4335']
            
            # 创建柱状图
            bars = ax.bar(components, values, color=colors)
            
            # 添加连接线表示乘法关系
            for i in range(len(values)-1):
                ax.annotate('', xy=(i+0.5, values[i]), xytext=(i+0.5, values[i+1]),
                           arrowprops=dict(arrowstyle='<->', color='gray', linestyle='--'))
                if i < len(values)-2:
                    ax.text(i+0.5, max(values)*0.8, '×', ha='center', va='center', fontsize=16, fontweight='bold', color='gray')
            
            # 设置图表标题和标签
            plt.title('杜邦分析图', fontsize=14, fontweight='bold')
            plt.ylabel('比率值')
            
            # 添加数据标签
            for bar, value, component in zip(bars, values, components):
                height = bar.get_height()
                if '率' in component or 'margin' in component.lower():
                    label = f'{value:.2%}'
                else:
                    label = f'{value:.2f}'
                ax.text(bar.get_x() + bar.get_width()/2., height + max(values)*0.02,
                       label, ha='center', va='bottom', fontweight='bold')
            
            # 显示ROE的计算公式
            formula_text = f"ROE = 净利润率 × 资产周转率 × 权益乘数 = {net_profit_margin:.2%} × {asset_turnover:.2f} × {equity_multiplier:.2f} = {roe:.2%}"
            plt.figtext(0.5, -0.05, formula_text, ha="center", fontsize=12, bbox={"facecolor":"white", "alpha":0.8, "pad":5})
            
            # 自动调整布局
            plt.tight_layout()
            
            # 保存图表
            if not output_file:
                output_file = os.path.join(self.output_dir, f'dupont_analysis_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            self.logger.info(f"杜邦分析图表生成成功: {output_file}")
            return output_file
        except Exception as e:
            self.logger.error(f"生成杜邦分析图表失败: {e}")
            return ""
    
    def generate_cash_flow_ratios(self, ratios: Dict[str, float], output_file: str = None) -> str:
        """
        生成现金流比率图表
        :param ratios: 财务比率
        :param output_file: 输出文件路径
        :return: 生成的图表文件路径
        """
        try:
            # 选择现金流相关的比率
            cash_flow_ratios = {
                'free_cash_flow_ratio': '自由现金流比率',
                'interest_coverage_ratio': '利息保障倍数',
                'cash_ratio': '现金比率',
                'debt_service_coverage_ratio': '债务保障倍数'
            }
            
            # 过滤有效比率
            filtered_ratios = {cash_flow_ratios.get(k, k): v for k, v in ratios.items() if k in cash_flow_ratios}
            
            if not filtered_ratios:
                self.logger.error("没有找到有效的现金流比率数据")
                return ""
            
            # 创建图表
            fig, ax = plt.subplots(figsize=(12, 6))
            
            # 创建水平条形图
            ratio_names = list(filtered_ratios.keys())
            values = list(filtered_ratios.values())
            y_pos = range(len(ratio_names))
            
            ax.barh(y_pos, values, align='center', color=['#4285F4', '#34A853', '#FBBC05', '#EA4335'])
            ax.set_yticks(y_pos)
            ax.set_yticklabels(ratio_names)
            ax.invert_yaxis()  # 从上到下显示
            ax.set_xlabel('比率值')
            ax.set_title('现金流与偿债能力分析', fontsize=14, fontweight='bold')
            
            # 添加数据标签
            for i, v in enumerate(values):
                if '率' in ratio_names[i] or 'margin' in ratio_names[i].lower():
                    label = f'{v:.2%}'
                else:
                    label = f'{v:.2f}'
                ax.text(v + max(values)*0.02, i, label, ha='left', va='center', fontweight='bold')
            
            # 自动调整布局
            plt.tight_layout()
            
            # 保存图表
            if not output_file:
                output_file = os.path.join(self.output_dir, f'cash_flow_ratios_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png')
            plt.savefig(output_file, dpi=300, bbox_inches='tight')
            plt.close()
            
            self.logger.info(f"现金流比率图表生成成功: {output_file}")
            return output_file
        except Exception as e:
            self.logger.error(f"生成现金流比率图表失败: {e}")
            return ""
    
    def generate_all_charts(self, financial_data: pd.DataFrame, ratios: Dict[str, float], industry_benchmarks: Dict[str, float] = None) -> List[str]:
        """
        生成所有可用的财务图表
        :param financial_data: 财务数据
        :param ratios: 财务比率
        :param industry_benchmarks: 行业基准比率
        :return: 生成的图表文件路径列表
        """
        charts = []
        
        # 生成收入和利润趋势图
        chart_path = self.generate_revenue_profit_trend(financial_data)
        if chart_path:
            charts.append(chart_path)
        
        # 生成财务比率对比图
        chart_path = self.generate_financial_ratios_comparison(ratios, industry_benchmarks)
        if chart_path:
            charts.append(chart_path)
        
        # 生成资产负债表饼图
        chart_path = self.generate_balance_sheet_pie(financial_data)
        if chart_path:
            charts.append(chart_path)
        
        # 生成杜邦分析图表
        chart_path = self.generate_dupont_analysis_chart(ratios)
        if chart_path:
            charts.append(chart_path)
        
        # 生成现金流比率图表
        chart_path = self.generate_cash_flow_ratios(ratios)
        if chart_path:
            charts.append(chart_path)
        
        self.logger.info(f"共生成{len(charts)}个财务图表")
        return charts
