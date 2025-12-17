#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试财务报表解析器
"""

import os
import logging
from src.utils.pdf_parser.financial_report_parser import parse_audit_report_for_financials

# 设置日志级别
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# 获取第一个PDF文件路径
def get_sample_pdf_path():
    """获取示例PDF文件路径"""
    temp_uploads_dir = "temp_uploads"
    if os.path.exists(temp_uploads_dir):
        pdf_files = [f for f in os.listdir(temp_uploads_dir) if f.endswith('.pdf')]
        if pdf_files:
            return os.path.join(temp_uploads_dir, pdf_files[0])
    return None

# 测试解析器
def test_parser():
    """测试财务报表解析器"""
    logger.info("开始测试财务报表解析器")
    
    pdf_path = get_sample_pdf_path()
    if not pdf_path:
        logger.error("未找到示例PDF文件")
        return
    
    logger.info(f"使用示例PDF文件: {pdf_path}")
    
    try:
        # 调用解析器
        result = parse_audit_report_for_financials(pdf_path)
        
        # 打印结果
        logger.info("解析完成，结果摘要:")
        logger.info(f"公司名称: {result.get('company_name', '未知公司')}")
        logger.info(f"报告期间: {result.get('reporting_periods', [])}")
        logger.info(f"资产负债表科目数: {len(result.get('balance_sheet', {}))}")
        logger.info(f"利润表科目数: {len(result.get('income_statement', {}))}")
        logger.info(f"现金流量表科目数: {len(result.get('cash_flow_statement', {}))}")
        
        # 打印部分详细数据
        if result.get('balance_sheet', {}):
            logger.info("\n资产负债表部分数据:")
            for account, values in list(result['balance_sheet'].items())[:5]:  # 只显示前5个科目
                logger.info(f"  {account}: {values}")
        
        if result.get('income_statement', {}):
            logger.info("\n利润表部分数据:")
            for account, values in list(result['income_statement'].items())[:5]:  # 只显示前5个科目
                logger.info(f"  {account}: {values}")
        
        logger.info("\n测试完成")
        return result
    except Exception as e:
        logger.error(f"解析失败: {str(e)}", exc_info=True)
        return None

if __name__ == "__main__":
    test_parser()
