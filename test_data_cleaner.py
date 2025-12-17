#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试数据清洗模块
"""

import logging
import sys
from src.utils.pdf_parser.data_cleaner import DataCleaner

# 配置日志
logging.basicConfig(level=logging.INFO, 
                    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                    stream=sys.stdout)
logger = logging.getLogger(__name__)

def test_account_cleaning():
    """测试科目名称高级清洗"""
    logger.info("开始测试科目名称高级清洗...")
    
    cleaner = DataCleaner()
    
    # 测试用例
    test_cases = [
        ("货币资金 (万元)", "货币资金"),
        ("应收账款【合并】", "应收账款"),
        ("固定资产-净额", "固定资产-净额"),
        ("短期借款: ", "短期借款"),
        (" - 应付账款", "应付账款"),
        ("长期借款 (期末数)", "长期借款"),
        ("【所有者权益合计】", "所有者权益合计"),
    ]
    
    for input_name, expected in test_cases:
        result = cleaner.advanced_clean_account_name(input_name)
        status = "✓" if result == expected else "✗"
        logger.info(f"{status} 输入: '{input_name}' -> 输出: '{result}' (期望: '{expected}')")
    
    logger.info("科目名称高级清洗测试完成\n")

def test_numeric_cleaning():
    """测试数值严格清洗"""
    logger.info("开始测试数值严格清洗...")
    
    cleaner = DataCleaner()
    
    # 测试用例
    test_cases = [
        ("1,234.56", 1234.56),
        ("  789,012  ", 789012.0),
        ("12.34%", 0.1234),
        ("￥1,000.00", 1000.0),
        ("$5,000.50", 5000.50),
        ("123 万元", 1230000.0),
        ("456亿", 45600000000.0),
        ("无效数值", 0.0),
        ("", 0.0),
        ("  ", 0.0),
    ]
    
    for input_str, expected in test_cases:
        result = cleaner.strict_clean_numeric(input_str)
        status = "✓" if abs(result - expected) < 1e-6 else "✗"
        logger.info(f"{status} 输入: '{input_str}' -> 输出: {result} (期望: {expected})")
    
    logger.info("数值严格清洗测试完成\n")

def test_table_cleaning():
    """测试表格数据深度清洗"""
    logger.info("开始测试表格数据深度清洗...")
    
    cleaner = DataCleaner()
    
    # 测试用例：包含各种表格问题的测试数据
    test_table = [
        ["科目", "2023年", "2022年", ""],  # 包含空列
        ["货币资金", "1,234.56", "789.01", ""],
        ["", "", "", ""],  # 空行
        ["应收账款", "456.78", "321.90", ""],
        ["存货", "789.01", "654.32", ""],
        ["固定资产", "2,345.67", "1,987.65", ""],
        ["科目", "2023年", "2022年", ""],  # 重复行
    ]
    
    # 构造表格信息列表
    tables = [{"table_data": test_table, "page_num": 1, "page_text": "资产负债表", "table_idx": 0, "has_financial_keyword": True}]
    
    logger.info(f"原始表格行数: {len(test_table)}, 列数: {len(test_table[0])}")
    
    # 进行深度清洗
    cleaned_tables = cleaner.deep_clean_tables(tables)
    cleaned_table = cleaned_tables[0]["table_data"]
    
    logger.info(f"清洗后表格行数: {len(cleaned_table)}, 列数: {len(cleaned_table[0])}")
    logger.info(f"清洗结果:")
    for row in cleaned_table:
        logger.info(f"  {row}")
    
    logger.info("表格数据深度清洗测试完成\n")

def test_financial_consistency():
    """测试财务数据一致性检查"""
    logger.info("开始测试财务数据一致性检查...")
    
    cleaner = DataCleaner()
    
    # 测试用例：包含一些一致性问题的财务数据
    test_financial_data = {
        "company_name": "测试公司",
        "reporting_periods": ["2023-12-31", "2022-12-31"],
        "balance_sheet": {
            "资产总计": [1000000.0, 900000.0],
            "负债合计": [600000.0, 500000.0],
            "所有者权益合计": [350000.0, 400000.0],  # 资产负债表不平衡
        },
        "income_statement": {
            "营业收入": [500000.0, 450000.0],
            "营业成本": [300000.0, 270000.0],
            "营业利润": [100000.0, 90000.0],  # 逻辑关系异常
            "净利润": [80000.0, 72000.0],
        },
        "cash_flow_statement": {
            "经营活动现金流量净额": [150000.0, 135000.0],
            "投资活动现金流量净额": [-50000.0, -45000.0],
            "筹资活动现金流量净额": [-20000.0, -18000.0],
            "现金及现金等价物净增加额": [70000.0, 63000.0],  # 一致性问题
        }
    }
    
    # 进行一致性检查
    result = cleaner.clean_financial_data(test_financial_data)
    logger.info("财务数据一致性检查完成\n")

def main():
    """主测试函数"""
    logger.info("=== 数据清洗模块测试 ===")
    
    # 运行各个测试
    test_account_cleaning()
    test_numeric_cleaning()
    test_table_cleaning()
    test_financial_consistency()
    
    logger.info("=== 所有测试完成 ===")

if __name__ == "__main__":
    main()
