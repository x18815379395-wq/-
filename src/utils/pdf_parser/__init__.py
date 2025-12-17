"""
PDF解析模块
负责从PDF中提取结构化数据，支持财务报表和通用文档解析
"""

from .financial_report_parser import parse_audit_report_for_financials
from .table_extractor import extract_tables_from_pdf
from .account_standardizer import standardize_account_name
from .period_detector import detect_and_standardize_periods
from .unified_pdf_parser import UnifiedPDFParser, get_pdf_parser
from .cpu_pdf_parser import CPUPDFParser
from .light_pdf_parser import LightPDFParser

# 尝试导入PaddlePDFParser，导入失败时不会导致整个应用崩溃
try:
    from .paddle_pdf_parser import PaddlePDFParser
    PADDLE_AVAILABLE = True
except ImportError as e:
    import logging
    logger = logging.getLogger(__name__)
    logger.warning(f"PaddlePDFParser导入失败: {str(e)}")
    PADDLE_AVAILABLE = False
    PaddlePDFParser = None

__all__ = [
    # 财务报表解析相关
    'parse_audit_report_for_financials',
    'extract_tables_from_pdf',
    'standardize_account_name',
    'detect_and_standardize_periods',
    # 通用PDF解析相关
    'UnifiedPDFParser',
    'get_pdf_parser',
    'CPUPDFParser',
    'LightPDFParser'
]

# 只有在PaddlePDFParser导入成功时才添加到__all__中
if PADDLE_AVAILABLE and PaddlePDFParser is not None:
    __all__.append('PaddlePDFParser')