#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
租赁公司尽调报告自动生成系统
启动脚本 - 支持命令行和Web应用模式
"""

import os
import sys
import argparse
from src.data.data_processor import DataProcessor
from src.reports.report_generator import ReportGenerator
from src.utils.config_loader import ConfigLoader
import logging


def run_command_line():
    """运行命令行版本"""
    print("启动租赁公司尽调报告自动生成系统 (命令行模式)...")

    try:
        # 加载配置
        config = ConfigLoader.load_config('config.yaml')

        # 初始化日志
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        logger = logging.getLogger(__name__)

        # 检查数据文件是否存在
        financial_path = config['data_sources']['financial_statements']
        business_path = config['data_sources']['business_info']

        if not os.path.exists(financial_path):
            logger.warning(f"财务数据文件不存在: {financial_path}")
            # 创建示例数据文件
            create_sample_data()

        if not os.path.exists(business_path):
            logger.warning(f"业务数据文件不存在: {business_path}")
            # 创建示例数据文件
            create_sample_data()

        # 数据处理
        logger.info("开始数据处理...")
        data_processor = DataProcessor(config)
        processed_data = data_processor.process_all_data()

        # 生成报告
        logger.info("开始生成报告...")
        report_generator = ReportGenerator(config)
        report_generator.generate_report(processed_data)

        logger.info("尽调报告生成完成")
        print("尽调报告生成完成！请查看output目录。")

    except FileNotFoundError as e:
        print(f"文件未找到: {e}")
        print("请确保数据文件存在，或运行 convert_data.py 生成示例数据")
    except Exception as e:
        print(f"执行过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


def run_web_app():
    """运行Web应用版本"""
    try:
        from web_app import app
        print("正在启动Web应用...")
        print("请在浏览器中访问 http://localhost:5000")
        app.run(debug=True, host='0.0.0.0', port=5000)
    except ImportError as e:
        print(f"无法启动Web应用，请确保已安装Flask: {e}")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(description='租赁公司尽调报告自动生成系统')
    parser.add_argument('--mode', choices=['cli', 'web'], default='cli',
                        help='运行模式: cli (命令行) 或 web (Web应用)')

    args = parser.parse_args()

    if args.mode == 'cli':
        print("运行命令行版本...")
        run_command_line()
    elif args.mode == 'web':
        print("运行Web应用版本...")
        run_web_app()


def create_sample_data():
    """
    创建示例数据文件
    """
    import pandas as pd
    
    # 确保data目录存在
    os.makedirs('data', exist_ok=True)
    
    # 创建示例财务数据
    financial_data = pd.DataFrame({
        'year': [2021, 2022, 2023],
        'total_assets': [800000000, 900000000, 1000000000],
        'total_liabilities': [500000000, 550000000, 600000000],
        'current_assets': [300000000, 350000000, 400000000],
        'current_liabilities': [200000000, 220000000, 250000000],
        'net_assets': [300000000, 350000000, 400000000],
        'net_profit': [50000000, 65000000, 80000000],
        'revenue': [250000000, 275000000, 300000000],
        'ebit': [90000000, 105000000, 120000000],
        'interest_expense': [15000000, 18000000, 20000000]
    })
    
    # 创建示例业务数据
    business_data = pd.DataFrame({
        'customer_concentration': [0.45, 0.42, 0.40],
        'non_performing_assets_ratio': [0.03, 0.025, 0.02],
        'interest_rate_exposure': [0.25, 0.22, 0.20],
        'industry_concentration': [0.55, 0.52, 0.50],
        'compliance_score': [0.80, 0.83, 0.85],
        'system_stability_score': [0.85, 0.88, 0.90]
    })
    
    # 保存为Excel文件
    financial_data.to_excel('data/financials.xlsx', index=False)
    business_data.to_excel('data/business_info.xlsx', index=False)
    
    print("已创建示例数据文件: data/financials.xlsx 和 data/business_info.xlsx")


if __name__ == "__main__":
    main()