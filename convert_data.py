"""
数据转换脚本
将JSON格式的示例数据转换为Excel格式
"""

import json
import pandas as pd


def json_to_excel(json_file_path, output_dir):
    """
    将JSON数据转换为Excel文件
    """
    # 读取JSON数据
    with open(json_file_path, 'r', encoding='utf-8') as file:
        data = json.load(file)
    
    # 创建输出目录
    import os
    os.makedirs(output_dir, exist_ok=True)
    
    # 转换并保存财务数据
    if 'financial_data' in data:
        financial_df = pd.DataFrame(data['financial_data'])
        financial_df.to_excel(f'{output_dir}/financials.xlsx', index=False)
        print("财务数据已保存至:", f'{output_dir}/financials.xlsx')
    
    # 转换并保存业务数据
    if 'business_data' in data:
        business_df = pd.DataFrame(data['business_data'])
        business_df.to_excel(f'{output_dir}/business_info.xlsx', index=False)
        print("业务数据已保存至:", f'{output_dir}/business_info.xlsx')


if __name__ == "__main__":
    json_to_excel('sample_data.json', 'data')