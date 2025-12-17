#!/usr/bin/env python3
"""
将sample_data.json转换为Excel文件，用于系统测试
"""

import json
import pandas as pd
import os

def main():
    # 读取sample_data.json
    with open('sample_data.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 创建data目录（如果不存在）
    os.makedirs('data', exist_ok=True)
    
    # 将financial_data转换为Excel文件
    financial_df = pd.DataFrame(data['financial_data'])
    financial_df.to_excel('data/financials.xlsx', index=False)
    print("已创建 financials.xlsx")
    
    # 将business_data转换为Excel文件
    business_df = pd.DataFrame(data['business_data'])
    business_df.to_excel('data/business_info.xlsx', index=False)
    print("已创建 business_info.xlsx")
    
    # 创建风险指标Excel文件（使用business_data作为基础）
    risk_df = pd.DataFrame([{
        "risk_indicator": "客户集中度",
        "value": 0.4,
        "threshold": 0.5,
        "risk_level": "低"
    }, {
        "risk_indicator": "不良资产率",
        "value": 0.02,
        "threshold": 0.05,
        "risk_level": "低"
    }, {
        "risk_indicator": "利率风险敞口",
        "value": 0.2,
        "threshold": 0.3,
        "risk_level": "低"
    }, {
        "risk_indicator": "行业集中度",
        "value": 0.5,
        "threshold": 0.6,
        "risk_level": "低"
    }, {
        "risk_indicator": "合规评分",
        "value": 0.85,
        "threshold": 0.8,
        "risk_level": "低"
    }, {
        "risk_indicator": "系统稳定性评分",
        "value": 0.9,
        "threshold": 0.8,
        "risk_level": "低"
    }])
    risk_df.to_excel('data/risk_indicators.xlsx', index=False)
    print("已创建 risk_indicators.xlsx")
    
    print("所有数据文件创建完成！")

if __name__ == "__main__":
    main()