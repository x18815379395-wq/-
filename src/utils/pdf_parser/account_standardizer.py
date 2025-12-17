"""
科目名称标准化模块
负责将不同名称的同一科目映射到标准名称
"""

import re
from fuzzywuzzy import fuzz
from typing import Dict

# 标准科目映射表
# 键为标准科目名称，值为可能的变体列表
STANDARD_ACCOUNTS: Dict[str, list] = {
    # 资产负债表 - 资产
    "货币资金": ["货币资金", "现金及现金等价物", "现金和银行存款", "现金及银行存款"],
    "应收账款": ["应收账款", "应收帐款", "应收账款净额", "应收帐款净额"],
    "预付款项": ["预付款项", "预付帐款", "预付账款", "预付货款"],
    "存货": ["存货", "存货净额", "库存商品", "原材料"],
    "固定资产": ["固定资产", "固定资产净值", "固定资产净额", "房屋及建筑物"],
    "无形资产": ["无形资产", "无形资产净额", "专利权", "商标权"],
    "长期股权投资": ["长期股权投资", "长期投资", "股权投资"],
    "资产总计": ["资产总计", "资产合计", "总资产"],
    
    # 资产负债表 - 负债
    "短期借款": ["短期借款", "流动负债合计", "短期贷款"],
    "应付账款": ["应付账款", "应付帐款", "应付货款"],
    "预收款项": ["预收款项", "预收帐款", "预收账款"],
    "应付职工薪酬": ["应付职工薪酬", "应付工资", "应付福利费"],
    "应交税费": ["应交税费", "应交税金", "税金及附加"],
    "长期借款": ["长期借款", "长期负债", "长期贷款"],
    "负债总计": ["负债总计", "负债合计", "总负债"],
    
    # 资产负债表 - 所有者权益
    "实收资本": ["实收资本", "注册资本", "股本"],
    "资本公积": ["资本公积", "资本公积金"],
    "盈余公积": ["盈余公积", "盈余公积金"],
    "未分配利润": ["未分配利润", "留存收益"],
    "所有者权益合计": ["所有者权益合计", "股东权益合计", "净资产"],
    
    # 利润表
    "营业收入": ["营业收入", "营业总收入", "主营业务收入", "销售收入"],
    "营业成本": ["营业成本", "主营业务成本", "销售成本"],
    "销售费用": ["销售费用", "营业费用", "市场费用"],
    "管理费用": ["管理费用", "行政费用"],
    "财务费用": ["财务费用", "利息支出", "手续费"],
    "营业利润": ["营业利润", "主营业务利润"],
    "利润总额": ["利润总额", "税前利润"],
    "净利润": ["净利润", "税后利润", "归属于母公司所有者的净利润", "归属于母公司股东的净利润"],
    
    # 现金流量表
    "经营活动现金流入净额": ["经营活动现金流入净额", "经营活动产生的现金流量净额", "经营现金流净额"],
    "投资活动现金流入净额": ["投资活动现金流入净额", "投资活动产生的现金流量净额", "投资现金流净额"],
    "筹资活动现金流入净额": ["筹资活动现金流入净额", "筹资活动产生的现金流量净额", "筹资现金流净额"],
    "现金及现金等价物净增加额": ["现金及现金等价物净增加额", "现金净增加额", "现金等价物净增加额"],
    "期末现金及现金等价物余额": ["期末现金及现金等价物余额", "期末现金余额", "现金及现金等价物年末余额"]
}

class AccountStandardizer:
    """科目名称标准化器"""
    
    def __init__(self):
        """初始化科目名称标准化器"""
        pass
    
    def standardize_account_name(self, raw_name: str) -> str:
        """
        标准化科目名称
        
        :param raw_name: 原始科目名称
        :return: 标准化后的科目名称
        """
        if not raw_name or not raw_name.strip():
            return raw_name
        
        # 清理原始名称
        cleaned_name = self._clean_account_name(raw_name)
        
        # 首先尝试精确匹配
        for std_account, variants in STANDARD_ACCOUNTS.items():
            if cleaned_name in variants:
                return std_account
            # 也检查变体是否包含清理后的名称
            if any(cleaned_name in variant for variant in variants):
                return std_account
        
        # 如果精确匹配失败，尝试模糊匹配
        best_match = cleaned_name
        highest_score = 0
        
        for std_account, variants in STANDARD_ACCOUNTS.items():
            for variant in variants:
                # 计算模糊匹配得分
                score = fuzz.ratio(cleaned_name, variant)
                if score > highest_score and score >= 80:  # 设定阈值80分
                    highest_score = score
                    best_match = std_account
        
        return best_match
    
    def _clean_account_name(self, name: str) -> str:
        """
        清理科目名称，去除特殊字符和多余信息
        
        :param name: 原始科目名称
        :return: 清理后的科目名称
        """
        if not name:
            return ""
        
        # 去除括号及其内容
        cleaned = re.sub(r"[（）\(\)\[\]]", "", name)
        
        # 去除多余空格和换行符
        cleaned = " ".join(cleaned.strip().split())
        
        # 去除单位和其他多余信息
        cleaned = re.sub(r"[元万元亿元]\b", "", cleaned)
        
        # 去除"净额"、"合计"等后缀（如果不是标准名称的一部分）
        if cleaned.endswith("净额") and cleaned != "净额":
            cleaned = cleaned[:-2]
        if cleaned.endswith("合计") and cleaned != "合计":
            cleaned = cleaned[:-2]
        if cleaned.endswith("总计") and cleaned != "总计":
            cleaned = cleaned[:-2]
        
        # 转换为小写，便于匹配
        cleaned = cleaned.lower()
        
        return cleaned


def standardize_account_name(raw_name: str) -> str:
    """
    标准化科目名称的便捷函数
    
    :param raw_name: 原始科目名称
    :return: 标准化后的科目名称
    """
    standardizer = AccountStandardizer()
    return standardizer.standardize_account_name(raw_name)