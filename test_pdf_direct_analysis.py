#!/usr/bin/env python3
"""
测试脚本：验证PDF直接提交给大模型分析功能
"""

import sys
import os
import logging
from src.data.data_processor import DataProcessor

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_pdf_direct_analysis():
    """
    测试PDF直接提交给大模型分析功能
    """
    try:
        # 创建测试配置
        test_config = {
            'data_sources': {
                'audit_reports': [],
                'financial_statements': '',
                'business_info': '',
                'risk_indicators': ''
            },
            'report': {
                'template_path': 'templates/report_template.docx',
                'output_format': 'docx',
                'output_dir': 'output/',
                'title': '租赁公司尽职调查报告'
            },
            'analysis': {
                'financial_ratios': {
                    'debt_to_equity_threshold': 0.5,
                    'current_ratio_threshold': 1.0,
                    'roe_threshold': 0.1
                },
                'risk_assessment': {
                    'low_risk_threshold': 0.3,
                    'medium_risk_threshold': 0.7
                }
            },
            'company_fields': [
                'name', 'registered_capital', 'establishment_date', 'business_scope', 'shareholder_structure'
            ],
            'llm': {
                'default_provider': 'openai',
                'fallback_order': ['openai', 'openrouter', 'grok'],
                'providers': {
                    'openai': {
                        'type': 'openai',
                        'api_key': '',
                        'models': ['gpt-4o', 'gpt-4o-mini']
                    }
                }
            }
        }
        
        # 初始化数据处理器
        processor = DataProcessor(test_config)
        logger.info("数据处理器初始化成功")
        
        # 创建测试PDF文件路径列表（使用现有的PDF文件）
        # 查找temp_uploads目录中的第一个PDF文件
        temp_uploads_dir = 'temp_uploads'
        pdf_files = [os.path.join(temp_uploads_dir, f) for f in os.listdir(temp_uploads_dir) 
                    if f.endswith('.pdf')]
        
        if not pdf_files:
            logger.error("未找到测试PDF文件")
            return False
        
        test_pdf = pdf_files[0]
        logger.info(f"使用测试PDF文件: {test_pdf}")
        
        # 测试_process_audit_reports方法
        audit_data = processor._process_audit_reports(None, [test_pdf])
        logger.info(f"_process_audit_reports方法执行成功")
        logger.info(f"提取的PDF文本长度: {len(audit_data['pdf_text'])}字符")
        
        # 验证PDF文本提取
        if not audit_data['pdf_text'] or len(audit_data['pdf_text'].strip()) < 100:
            logger.error("PDF文本提取失败或提取的文本过短")
            return False
        
        # 测试generate_ai_insights方法
        ai_insights = processor.generate_ai_insights(audit_data['financial_df'], audit_data['business_df'], audit_data['pdf_text'])
        logger.info(f"generate_ai_insights方法执行成功")
        logger.info(f"生成的AI洞察长度: {len(ai_insights)}字符")
        
        # 验证AI洞察生成
        if not ai_insights or len(ai_insights.strip()) < 100:
            logger.error("AI洞察生成失败或生成的内容过短")
            return False
        
        logger.info("所有测试通过！PDF直接提交给大模型分析功能正常工作")
        return True
        
    except Exception as e:
        logger.error(f"测试失败: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    success = test_pdf_direct_analysis()
    sys.exit(0 if success else 1)