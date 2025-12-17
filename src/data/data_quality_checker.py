"""
数据质量检查模块
负责检测和报告数据质量问题，包括缺失值、异常值、数据类型问题等
"""

import pandas as pd
import numpy as np
import logging
from typing import Dict, Any, List, Tuple


class DataQualityChecker:
    """数据质量检查器，用于检测和报告数据质量问题"""
    
    def __init__(self, config: Dict[str, Any] = None):
        """
        初始化数据质量检查器
        :param config: 配置信息
        """
        self.config = config or {}
        self.logger = logging.getLogger(__name__)
        self.logger.info("数据质量检查器初始化完成")
    
    def check_data_quality(self, df: pd.DataFrame, data_type: str = "financial") -> Dict[str, Any]:
        """
        检查数据质量
        :param df: 要检查的数据DataFrame
        :param data_type: 数据类型（financial, business, market等）
        :return: 数据质量检查结果
        """
        if df is None or df.empty:
            return {
                "data_type": data_type,
                "status": "failed",
                "message": "输入数据为空",
                "checks": {},
                "suggestions": []
            }
        
        checks = {}
        suggestions = []
        
        # 1. 基本信息检查
        checks["basic_info"] = self._check_basic_info(df)
        
        # 2. 缺失值检查
        missing_values = self._check_missing_values(df)
        checks["missing_values"] = missing_values
        suggestions.extend(missing_values["suggestions"])
        
        # 3. 异常值检查
        outliers = self._check_outliers(df)
        checks["outliers"] = outliers
        suggestions.extend(outliers["suggestions"])
        
        # 4. 数据类型检查
        data_types = self._check_data_types(df)
        checks["data_types"] = data_types
        suggestions.extend(data_types["suggestions"])
        
        # 5. 重复值检查
        duplicates = self._check_duplicates(df)
        checks["duplicates"] = duplicates
        suggestions.extend(duplicates["suggestions"])
        
        # 6. 数据一致性检查
        consistency = self._check_consistency(df, data_type)
        checks["consistency"] = consistency
        suggestions.extend(consistency["suggestions"])
        
        # 7. 完整性检查
        completeness = self._check_completeness(df, data_type)
        checks["completeness"] = completeness
        suggestions.extend(completeness["suggestions"])
        
        # 生成总体状态
        status = self._determine_overall_status(checks)
        
        return {
            "data_type": data_type,
            "status": status,
            "checks": checks,
            "suggestions": suggestions,
            "timestamp": pd.Timestamp.now().isoformat()
        }
    
    def _check_basic_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查基本信息
        :param df: 要检查的数据DataFrame
        :return: 基本信息检查结果
        """
        return {
            "rows": len(df),
            "columns": len(df.columns),
            "columns_list": df.columns.tolist(),
            "memory_usage_mb": df.memory_usage(deep=True).sum() / 1024 / 1024,
            "data_types": df.dtypes.astype(str).to_dict()
        }
    
    def _check_missing_values(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查缺失值
        :param df: 要检查的数据DataFrame
        :return: 缺失值检查结果
        """
        missing_counts = df.isnull().sum()
        missing_percentages = (missing_counts / len(df) * 100).round(2)
        
        missing_columns = missing_percentages[missing_percentages > 0]
        
        critical_columns = missing_percentages[missing_percentages > 50].index.tolist()
        warning_columns = missing_percentages[(missing_percentages > 10) & (missing_percentages <= 50)].index.tolist()
        
        suggestions = []
        if critical_columns:
            suggestions.append(f"严重警告：以下列缺失值超过50%，建议检查数据源或删除这些列：{', '.join(critical_columns)}")
        if warning_columns:
            suggestions.append(f"警告：以下列缺失值超过10%，建议进行缺失值处理：{', '.join(warning_columns)}")
        if not missing_columns.empty:
            suggestions.append(f"注意：共有{len(missing_columns)}列存在缺失值，建议根据业务需求进行适当处理")
        
        return {
            "total_missing_values": missing_counts.sum(),
            "missing_percentage": round(missing_counts.sum() / (df.size) * 100, 2),
            "missing_by_column": dict(missing_percentages[missing_percentages > 0]),
            "critical_columns": critical_columns,
            "warning_columns": warning_columns,
            "suggestions": suggestions
        }
    
    def _check_outliers(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查异常值（使用IQR方法）
        :param df: 要检查的数据DataFrame
        :return: 异常值检查结果
        """
        outliers = {}
        outliers_count = 0
        
        # 只检查数值型列
        numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
        
        for col in numeric_cols:
            # 计算IQR
            Q1 = df[col].quantile(0.25)
            Q3 = df[col].quantile(0.75)
            IQR = Q3 - Q1
            
            # 定义异常值边界
            lower_bound = Q1 - 1.5 * IQR
            upper_bound = Q3 + 1.5 * IQR
            
            # 检测异常值
            col_outliers = df[(df[col] < lower_bound) | (df[col] > upper_bound)][col]
            outliers_count += len(col_outliers)
            
            if len(col_outliers) > 0:
                outliers[col] = {
                    "count": len(col_outliers),
                    "percentage": round(len(col_outliers) / len(df) * 100, 2),
                    "lower_bound": lower_bound,
                    "upper_bound": upper_bound,
                    "sample_outliers": col_outliers.tolist()[:5]  # 只显示前5个异常值
                }
        
        suggestions = []
        if outliers_count > 0:
            outliers_percentage = round(outliers_count / (df.select_dtypes(include=[np.number]).size) * 100, 2)
            if outliers_percentage > 10:
                suggestions.append(f"严重警告：数值列中异常值占比超过{outliers_percentage}%，建议进行异常值处理")
            else:
                suggestions.append(f"注意：检测到{outliers_count}个异常值（占比{outliers_percentage}%），建议根据业务逻辑进行处理")
        
        return {
            "total_outliers": outliers_count,
            "outliers_by_column": outliers,
            "suggestions": suggestions
        }
    
    def _check_data_types(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查数据类型
        :param df: 要检查的数据DataFrame
        :return: 数据类型检查结果
        """
        data_types = df.dtypes.astype(str)
        
        # 检查是否有不合适的数据类型
        issues = []
        for col, dtype in data_types.items():
            # 检查数值型列是否被错误识别为其他类型
            if dtype == "object":
                # 尝试转换为数值类型，检查是否有数值被错误识别为字符串
                try:
                    pd.to_numeric(df[col], errors="raise")
                    issues.append((col, "object", "numeric"))
                except ValueError:
                    pass
            
            # 检查日期列是否被错误识别
            elif dtype in ["int64", "float64"]:
                # 如果列名包含日期相关关键词，检查是否为日期
                date_keywords = ["date", "year", "month", "quarter", "time"]
                if any(keyword in col.lower() for keyword in date_keywords):
                    issues.append((col, dtype, "datetime"))
        
        suggestions = []
        if issues:
            for col, current, suggested in issues:
                suggestions.append(f"列 '{col}' 当前数据类型为 '{current}'，建议转换为 '{suggested}' 类型")
        
        return {
            "data_types_summary": data_types.value_counts().to_dict(),
            "data_types_by_column": dict(data_types),
            "type_issues": issues,
            "suggestions": suggestions
        }
    
    def _check_duplicates(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查重复值
        :param df: 要检查的数据DataFrame
        :return: 重复值检查结果
        """
        duplicate_rows = df.duplicated()
        duplicate_count = duplicate_rows.sum()
        
        # 检查部分列重复
        subset_columns = self._get_key_columns(df)
        partial_duplicates = {}
        
        for subset in subset_columns:
            subset_dups = df.duplicated(subset=subset, keep=False)
            if subset_dups.sum() > 0:
                partial_duplicates[subset] = {
                    "count": subset_dups.sum(),
                    "percentage": round(subset_dups.sum() / len(df) * 100, 2)
                }
        
        suggestions = []
        if duplicate_count > 0:
            suggestions.append(f"检测到{duplicate_count}行完全重复数据，建议删除重复行")
        
        if partial_duplicates:
            suggestions.append(f"检测到部分列重复数据，建议检查业务逻辑或删除重复行")
        
        return {
            "total_duplicates": duplicate_count,
            "duplicate_percentage": round(duplicate_count / len(df) * 100, 2),
            "partial_duplicates": partial_duplicates,
            "suggestions": suggestions
        }
    
    def _check_consistency(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        检查数据一致性
        :param df: 要检查的数据DataFrame
        :param data_type: 数据类型
        :return: 数据一致性检查结果
        """
        consistency_issues = []
        
        if data_type == "financial":
            # 检查资产负债表等式：资产 = 负债 + 所有者权益
            if all(col in df.columns for col in ["total_assets", "total_liabilities", "total_equity"]):
                # 允许1%的误差
                tolerance = 0.01
                for index, row in df.iterrows():
                    assets = row["total_assets"]
                    liabilities_equity = row["total_liabilities"] + row["total_equity"]
                    if abs(assets - liabilities_equity) / max(assets, liabilities_equity, 1) > tolerance:
                        consistency_issues.append({
                            "type": "balance_sheet_equation",
                            "row": index,
                            "message": f"资产负债表等式不成立：资产={assets:.2f}，负债+权益={liabilities_equity:.2f}"
                        })
            
            # 检查利润表一致性：净利润 = 利润总额 - 所得税费用
            if all(col in df.columns for col in ["net_income", "total_profit", "income_tax"]):
                tolerance = 0.01
                for index, row in df.iterrows():
                    calculated_net_income = row["total_profit"] - row["income_tax"]
                    if abs(row["net_income"] - calculated_net_income) / max(abs(row["net_income"]), 1) > tolerance:
                        consistency_issues.append({
                            "type": "income_statement_equation",
                            "row": index,
                            "message": f"利润表等式不成立：净利润={row['net_income']:.2f}，计算值={calculated_net_income:.2f}"
                        })
        
        suggestions = []
        if consistency_issues:
            suggestions.append(f"检测到{len(consistency_issues)}个数据一致性问题，建议检查数据源或业务逻辑")
        
        return {
            "consistency_issues": consistency_issues,
            "suggestions": suggestions
        }
    
    def _check_completeness(self, df: pd.DataFrame, data_type: str) -> Dict[str, Any]:
        """
        检查数据完整性
        :param df: 要检查的数据DataFrame
        :param data_type: 数据类型
        :return: 数据完整性检查结果
        """
        required_columns = self._get_required_columns(data_type)
        missing_required_columns = [col for col in required_columns if col not in df.columns]
        
        suggestions = []
        if missing_required_columns:
            suggestions.append(f"缺失以下必需列：{', '.join(missing_required_columns)}，建议补充完整")
        
        return {
            "required_columns": required_columns,
            "missing_required_columns": missing_required_columns,
            "completeness_score": round((len(df.columns) / max(len(required_columns), 1)) * 100, 2),
            "suggestions": suggestions
        }
    
    def _check_basic_info(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        检查基本信息
        :param df: 要检查的数据DataFrame
        :return: 基本信息
        """
        return {
            "rows": len(df),
            "columns": len(df.columns),
            "memory_usage_mb": round(df.memory_usage(deep=True).sum() / 1024 / 1024, 2),
            "columns_list": df.columns.tolist()
        }
    
    def _determine_overall_status(self, checks: Dict[str, Any]) -> str:
        """
        确定总体状态
        :param checks: 各项检查结果
        :return: 总体状态（excellent, good, warning, failed）
        """
        # 检查是否有严重问题
        if checks["missing_values"]["missing_percentage"] > 50:
            return "failed"
        
        if checks["outliers"]["total_outliers"] > 0.2 * checks["basic_info"]["rows"] * len(checks["basic_info"]["columns_list"]):
            return "warning"
        
        if len(checks["data_types"]["type_issues"]) > len(checks["basic_info"]["columns_list"]) * 0.3:
            return "warning"
        
        if checks["duplicates"]["total_duplicates"] > checks["basic_info"]["rows"] * 0.1:
            return "warning"
        
        if len(checks["consistency"]["consistency_issues"]) > 0:
            return "warning"
        
        if len(checks["completeness"]["missing_required_columns"]) > 0:
            return "warning"
        
        # 检查是否有小问题
        if checks["missing_values"]["missing_percentage"] > 0:
            return "good"
        
        if checks["outliers"]["total_outliers"] > 0:
            return "good"
        
        # 如果没有问题，返回优秀
        return "excellent"
    
    def _get_required_columns(self, data_type: str) -> List[str]:
        """
        获取不同数据类型的必需列
        :param data_type: 数据类型
        :return: 必需列列表
        """
        required_columns = {
            "financial": [
                "year", "total_assets", "total_liabilities", "total_equity",
                "net_income", "revenue", "gross_profit", "operating_profit",
                "ebitda", "cash_flow_from_operations", "capital_expenditure"
            ],
            "business": [
                "customer_concentration", "npa_ratio", "overdue_ratio",
                "industry_concentration", "compliance_score", "system_stability_score"
            ],
            "market": [
                "date", "close_price", "volume", "market_cap"
            ]
        }
        
        return required_columns.get(data_type, [])
    
    def _get_key_columns(self, df: pd.DataFrame) -> List[List[str]]:
        """
        获取可能的关键字段组合，用于检查部分列重复
        :param df: 数据DataFrame
        :return: 关键字段组合列表
        """
        # 常见的关键字段组合
        key_combinations = [
            ["year", "quarter"],
            ["year", "month"],
            ["date"],
            ["company_name", "year"],
            ["ticker", "date"]
        ]
        
        # 只返回存在于DataFrame中的字段组合
        valid_combinations = []
        for combo in key_combinations:
            if all(col in df.columns for col in combo):
                valid_combinations.append(combo)
        
        return valid_combinations
    
    def generate_quality_report(self, quality_results: Dict[str, Any], output_format: str = "text") -> str:
        """
        生成数据质量报告
        :param quality_results: 数据质量检查结果
        :param output_format: 输出格式（text, html, markdown）
        :return: 数据质量报告
        """
        if output_format == "markdown":
            return self._generate_markdown_report(quality_results)
        elif output_format == "html":
            return self._generate_html_report(quality_results)
        else:
            return self._generate_text_report(quality_results)
    
    def _generate_text_report(self, quality_results: Dict[str, Any]) -> str:
        """
        生成文本格式的数据质量报告
        :param quality_results: 数据质量检查结果
        :return: 文本报告
        """
        report = [f"# 数据质量报告 ({quality_results['data_type']})"]
        report.append(f"状态: {quality_results['status'].upper()}")
        report.append(f"生成时间: {quality_results['timestamp']}")
        report.append("")
        
        checks = quality_results["checks"]
        
        # 基本信息
        basic = checks["basic_info"]
        report.append(f"## 1. 基本信息")
        report.append(f"   - 行数: {basic['rows']}")
        report.append(f"   - 列数: {basic['columns']}")
        report.append(f"   - 内存使用: {basic['memory_usage_mb']:.2f} MB")
        report.append("")
        
        # 缺失值
        missing = checks["missing_values"]
        report.append(f"## 2. 缺失值检查")
        report.append(f"   - 总缺失值: {missing['total_missing_values']} ({missing['missing_percentage']:.2f}%)")
        if missing["missing_by_column"]:
            report.append(f"   - 缺失列详情:")
            for col, pct in missing["missing_by_column"].items():
                report.append(f"     - {col}: {pct:.2f}%")
        report.append("")
        
        # 异常值
        outliers = checks["outliers"]
        report.append(f"## 3. 异常值检查")
        report.append(f"   - 总异常值: {outliers['total_outliers']}")
        if outliers["outliers_by_column"]:
            report.append(f"   - 异常列详情:")
            for col, info in outliers["outliers_by_column"].items():
                report.append(f"     - {col}: {info['count']}个 ({info['percentage']:.2f}%)")
        report.append("")
        
        # 数据类型
        data_types = checks["data_types"]
        report.append(f"## 4. 数据类型检查")
        report.append(f"   - 数据类型分布:")
        for dtype, count in data_types["data_types_summary"].items():
            report.append(f"     - {dtype}: {count}列")
        if data_types["type_issues"]:
            report.append(f"   - 类型问题:")
            for col, current, suggested in data_types["type_issues"]:
                report.append(f"     - {col}: {current} → {suggested}")
        report.append("")
        
        # 重复值
        duplicates = checks["duplicates"]
        report.append(f"## 5. 重复值检查")
        report.append(f"   - 总重复行: {duplicates['total_duplicates']} ({duplicates['duplicate_percentage']:.2f}%)")
        report.append("")
        
        # 一致性
        consistency = checks["consistency"]
        report.append(f"## 6. 数据一致性检查")
        if consistency["consistency_issues"]:
            report.append(f"   - 一致性问题: {len(consistency['consistency_issues'])}个")
        else:
            report.append(f"   - 一致性问题: 无")
        report.append("")
        
        # 完整性
        completeness = checks["completeness"]
        report.append(f"## 7. 数据完整性检查")
        report.append(f"   - 完整性评分: {completeness['completeness_score']:.2f}%")
        if completeness["missing_required_columns"]:
            report.append(f"   - 缺失必需列: {', '.join(completeness['missing_required_columns'])}")
        report.append("")
        
        # 建议
        suggestions = quality_results["suggestions"]
        if suggestions:
            report.append(f"## 8. 建议")
            for i, suggestion in enumerate(suggestions, 1):
                report.append(f"   {i}. {suggestion}")
        
        return "\n".join(report)
    
    def _generate_markdown_report(self, quality_results: Dict[str, Any]) -> str:
        """
        生成Markdown格式的数据质量报告
        :param quality_results: 数据质量检查结果
        :return: Markdown报告
        """
        # 基本结构与文本报告类似，但使用Markdown语法
        report = [f"# 数据质量报告 ({quality_results['data_type']})"]
        report.append(f"**状态**: {quality_results['status'].upper()}")
        report.append(f"**生成时间**: {quality_results['timestamp']}")
        report.append("")
        
        checks = quality_results["checks"]
        
        # 基本信息
        basic = checks["basic_info"]
        report.append("## 1. 基本信息")
        report.append("| 项目 | 值 |")
        report.append("|------|-----|")
        report.append(f"| 行数 | {basic['rows']} |")
        report.append(f"| 列数 | {basic['columns']} |")
        report.append(f"| 内存使用 | {basic['memory_usage_mb']:.2f} MB |")
        report.append("")
        
        # 缺失值
        missing = checks["missing_values"]
        report.append("## 2. 缺失值检查")
        report.append(f"**总缺失值**: {missing['total_missing_values']} ({missing['missing_percentage']:.2f}%)")
        if missing["missing_by_column"]:
            report.append("")
            report.append("| 列名 | 缺失百分比 |")
            report.append("|------|------------|")
            for col, pct in missing["missing_by_column"].items():
                report.append(f"| {col} | {pct:.2f}% |")
        report.append("")
        
        # 其余部分类似，使用Markdown表格和格式
        # 这里简化处理，实际实现会更详细
        
        # 建议
        suggestions = quality_results["suggestions"]
        if suggestions:
            report.append("## 8. 建议")
            for i, suggestion in enumerate(suggestions, 1):
                report.append(f"{i}. {suggestion}")
        
        return "\n".join(report)
    
    def _generate_html_report(self, quality_results: Dict[str, Any]) -> str:
        """
        生成HTML格式的数据质量报告
        :param quality_results: 数据质量检查结果
        :return: HTML报告
        """
        # 简单的HTML报告实现
        html = ["<!DOCTYPE html>", "<html>", "<head>", "<title>数据质量报告</title>"]
        html.append("<style>")
        html.append("body { font-family: Arial, sans-serif; margin: 20px; }")
        html.append("h1 { color: #2c3e50; }")
        html.append("h2 { color: #3498db; border-bottom: 1px solid #eee; padding-bottom: 5px; }")
        html.append(".status { padding: 10px; border-radius: 5px; margin: 10px 0; }")
        html.append(".status.excellent { background-color: #d4edda; color: #155724; }")
        html.append(".status.good { background-color: #d1ecf1; color: #0c5460; }")
        html.append(".status.warning { background-color: #fff3cd; color: #856404; }")
        html.append(".status.failed { background-color: #f8d7da; color: #721c24; }")
        html.append("table { border-collapse: collapse; width: 100%; margin: 10px 0; }")
        html.append("th, td { border: 1px solid #ddd; padding: 8px; text-align: left; }")
        html.append("th { background-color: #f2f2f2; }")
        html.append("</style>")
        html.append("</head>")
        html.append("<body>")
        
        # 报告标题
        html.append(f"<h1>数据质量报告 ({quality_results['data_type']})</h1>")
        
        # 状态
        status_class = quality_results['status']
        html.append(f"<div class='status {status_class}'>")
        html.append(f"<strong>状态:</strong> {quality_results['status'].upper()} | ")
        html.append(f"<strong>生成时间:</strong> {quality_results['timestamp']}")
        html.append("</div>")
        
        # 其余部分类似，使用HTML标签
        # 这里简化处理，实际实现会更详细
        
        html.append("</body>")
        html.append("</html>")
        
        return "\n".join(html)
    
    def improve_data_quality(self, df: pd.DataFrame, quality_results: Dict[str, Any]) -> pd.DataFrame:
        """
        根据质量检查结果自动改进数据质量
        :param df: 原始数据DataFrame
        :param quality_results: 数据质量检查结果
        :return: 改进后的数据DataFrame
        """
        improved_df = df.copy()
        
        checks = quality_results["checks"]
        
        # 1. 处理缺失值
        if checks["missing_values"]["missing_percentage"] > 0:
            improved_df = self._handle_missing_values(improved_df)
        
        # 2. 处理重复值
        if checks["duplicates"]["total_duplicates"] > 0:
            improved_df = improved_df.drop_duplicates()
        
        # 3. 处理数据类型问题
        if checks["data_types"]["type_issues"]:
            improved_df = self._fix_data_types(improved_df, checks["data_types"]["type_issues"])
        
        return improved_df
    
    def _handle_missing_values(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        自动处理缺失值
        :param df: 原始数据DataFrame
        :return: 处理后的数据DataFrame
        """
        # 数值型列用中位数填充
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        df[numeric_cols] = df[numeric_cols].fillna(df[numeric_cols].median())
        
        # 日期型列用前向填充
        date_cols = df.select_dtypes(include=["datetime64"]).columns
        df[date_cols] = df[date_cols].fillna(method="ffill").fillna(method="bfill")
        
        # 其他类型列用众数填充
        other_cols = df.select_dtypes(exclude=[np.number, "datetime64"]).columns
        df[other_cols] = df[other_cols].fillna(df[other_cols].mode().iloc[0] if not df[other_cols].mode().empty else "")
        
        return df
    
    def _fix_data_types(self, df: pd.DataFrame, type_issues: List[Tuple[str, str, str]]) -> pd.DataFrame:
        """
        修复数据类型问题
        :param df: 原始数据DataFrame
        :param type_issues: 类型问题列表
        :return: 修复后的数据DataFrame
        """
        for col, current, suggested in type_issues:
            if suggested == "numeric":
                df[col] = pd.to_numeric(df[col], errors="coerce")
            elif suggested == "datetime":
                df[col] = pd.to_datetime(df[col], errors="coerce")
        
        return df