"""
PDF解析工具模块
负责从PDF文件中提取文本和结构化财务数据
"""

import PyPDF2
import re
from typing import Dict, Any, List
from .pdf_parser.financial_report_parser import parse_audit_report_for_financials

class PDFParser:
    """PDF文件解析器"""
    
    def __init__(self):
        """初始化PDF解析器"""
        pass
    
    def extract_text_from_pdf(self, pdf_path: str) -> str:
        """
        从PDF文件中提取文本内容
        :param pdf_path: PDF文件路径
        :return: 提取的文本内容
        """
        try:
            # 首先尝试使用PyPDF2提取文本
            import PyPDF2
            with open(pdf_path, 'rb') as pdf_file:
                pdf_reader = PyPDF2.PdfReader(pdf_file)
                num_pages = len(pdf_reader.pages)
                
                # 提取PDF内容
                pdf_text = ""
                for page_num in range(num_pages):
                    page = pdf_reader.pages[page_num]
                    page_text = page.extract_text()
                    if page_text:
                        pdf_text += page_text + "\n"
                
                # 检查提取的文本是否有效（至少有一定长度）
                if len(pdf_text.strip()) > 100:
                    return pdf_text
                
                # 如果PyPDF2提取效果不好，尝试使用pdfplumber作为备选
                import logging
                logging.getLogger(__name__).warning(f"PyPDF2提取PDF文本效果不佳，尝试使用pdfplumber: {pdf_path}")
                try:
                    import pdfplumber
                    with pdfplumber.open(pdf_path) as pdf:
                        pdf_text = ""
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                pdf_text += page_text + "\n"
                    
                    return pdf_text
                except Exception as e:
                    import logging
                    logging.getLogger(__name__).error(f"pdfplumber提取PDF文本失败: {str(e)}")
                    # 如果pdfplumber也失败，返回PyPDF2的结果
                    return pdf_text
                    
        except Exception as e:
            # 记录详细错误信息
            import logging
            logging.getLogger(__name__).error(f"提取PDF文本失败: {str(e)}")
            # 尝试使用其他方法或返回空字符串
            return ""
    
    def extract_financial_data(self, pdf_text: str) -> Dict[str, Any]:
        """
        从PDF文本中提取结构化财务数据
        :param pdf_text: PDF文本内容
        :return: 结构化财务数据
        """
        # 这里保持原有方法的兼容性，但实际使用新的解析器
        # 由于新的解析器直接处理PDF文件，而不是文本，我们需要调整
        financial_data = {
            "balance_sheet": {
                "assets": {},
                "liabilities": {},
                "equity": {}
            },
            "income_statement": {
                "revenue": {},
                "costs": {},
                "profit": {}
            },
            "cash_flow_statement": {
                "operating": {},
                "investing": {},
                "financing": {}
            }
        }
        
        return financial_data
    
    def _extract_balance_sheet(self, pdf_text: str) -> Dict[str, Any]:
        """提取资产负债表数据"""
        return {
            "assets": {},
            "liabilities": {},
            "equity": {}
        }
    
    def _extract_income_statement(self, pdf_text: str) -> Dict[str, Any]:
        """提取利润表数据"""
        return {
            "revenue": {},
            "costs": {},
            "profit": {}
        }
    
    def _extract_cash_flow_statement(self, pdf_text: str) -> Dict[str, Any]:
        """提取现金流量表数据"""
        return {
            "operating": {},
            "investing": {},
            "financing": {}
        }
    
    def _extract_numbers_from_text(self, text: str) -> Dict[str, float]:
        """从文本中提取数值"""
        return {
            "2022": 0.0,
            "2023": 0.0,
            "2024": 0.0,
            "2025": 0.0
        }
    
    def parse_pdf_files(self, pdf_paths: List[str]) -> Dict[str, Any]:
        """
        解析多个PDF文件
        :param pdf_paths: PDF文件路径列表
        :return: 解析后的财务数据
        """
        # 使用新的财务报告解析器
        all_financial_data = {
            "balance_sheet": {
                "assets": {},
                "liabilities": {},
                "equity": {}
            },
            "income_statement": {
                "revenue": {},
                "costs": {},
                "profit": {}
            },
            "cash_flow_statement": {
                "operating": {},
                "investing": {},
                "financing": {}
            }
        }
        
        for pdf_path in pdf_paths:
            try:
                # 使用新的解析器解析PDF文件
                parsed_data = parse_audit_report_for_financials(pdf_path)
                
                # 转换新解析器的输出格式以兼容旧的格式
                if parsed_data:
                    # 转换资产负债表
                    for account, values in parsed_data.get("balance_sheet", {}).items():
                        # 简单处理，将所有资产科目放入assets，负债放入liabilities，权益放入equity
                        # 实际应用中需要更复杂的分类逻辑
                        if account in ["货币资金", "应收账款", "存货", "固定资产", "无形资产", "长期股权投资", "资产总计"]:
                            all_financial_data["balance_sheet"]["assets"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["短期借款", "应付账款", "预收款项", "应付职工薪酬", "应交税费", "长期借款", "负债总计"]:
                            all_financial_data["balance_sheet"]["liabilities"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["实收资本", "资本公积", "盈余公积", "未分配利润", "所有者权益合计"]:
                            all_financial_data["balance_sheet"]["equity"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                    
                    # 转换利润表
                    for account, values in parsed_data.get("income_statement", {}).items():
                        if account in ["营业收入", "其他业务收入", "收入合计"]:
                            all_financial_data["income_statement"]["revenue"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["营业成本", "销售费用", "管理费用", "财务费用", "成本合计"]:
                            all_financial_data["income_statement"]["costs"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["营业利润", "利润总额", "净利润"]:
                            all_financial_data["income_statement"]["profit"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                    
                    # 转换现金流量表
                    for account, values in parsed_data.get("cash_flow_statement", {}).items():
                        if account in ["经营活动现金流入净额"]:
                            all_financial_data["cash_flow_statement"]["operating"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["投资活动现金流入净额"]:
                            all_financial_data["cash_flow_statement"]["investing"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
                        elif account in ["筹资活动现金流入净额"]:
                            all_financial_data["cash_flow_statement"]["financing"][account] = {
                                year: values[i] for i, year in enumerate(parsed_data["reporting_periods"])
                            }
            except Exception as e:
                print(f"解析PDF文件 {pdf_path} 失败: {str(e)}")
        
        return all_financial_data
    
    def _merge_financial_data(self, existing_data: Dict[str, Any], new_data: Dict[str, Any]) -> Dict[str, Any]:
        """合并财务数据"""
        # 简单示例：合并资产负债表数据
        for statement_type in existing_data.keys():
            for category in existing_data[statement_type].keys():
                for item in new_data[statement_type][category].keys():
                    if item not in existing_data[statement_type][category]:
                        existing_data[statement_type][category][item] = new_data[statement_type][category][item]
        return existing_data