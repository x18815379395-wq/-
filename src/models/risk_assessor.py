"""
风险评估模块
负责评估租赁公司的各类风险
"""

import pandas as pd
import logging
from typing import Dict, Any


class RiskAssessor:
    def __init__(self, config: Dict[str, Any]):
        """
        初始化风险评估器
        :param config: 配置信息
        """
        self.config = config
        self.logger = logging.getLogger(__name__)

    def assess_credit_risk(self, business_data: pd.DataFrame) -> Dict[str, Any]:
        """
        评估信用风险
        :param business_data: 业务数据
        :return: 信用风险评估结果
        """
        credit_risk = {}
        
        try:
            # 评估客户集中度风险
            if 'customer_concentration' in business_data.columns:
                concentration = business_data['customer_concentration'].iloc[0]
                if concentration > 0.5:
                    credit_risk['customer_concentration_risk'] = '高'
                elif concentration > 0.3:
                    credit_risk['customer_concentration_risk'] = '中'
                else:
                    credit_risk['customer_concentration_risk'] = '低'
            
            # 评估不良资产率
            if 'non_performing_assets_ratio' in business_data.columns:
                npa_ratio = business_data['non_performing_assets_ratio'].iloc[0]
                if npa_ratio > 0.05:
                    credit_risk['npa_risk'] = '高'
                elif npa_ratio > 0.03:
                    credit_risk['npa_risk'] = '中'
                else:
                    credit_risk['npa_risk'] = '低'
            
            # 评估逾期率风险
            if 'overdue_ratio' in business_data.columns:
                overdue_ratio = business_data['overdue_ratio'].iloc[0]
                if overdue_ratio > 0.08:
                    credit_risk['overdue_risk'] = '高'
                elif overdue_ratio > 0.04:
                    credit_risk['overdue_risk'] = '中'
                else:
                    credit_risk['overdue_risk'] = '低'
            
            # 评估担保风险
            if 'guarantee_ratio' in business_data.columns:
                guarantee_ratio = business_data['guarantee_ratio'].iloc[0]
                if guarantee_ratio > 0.6:
                    credit_risk['guarantee_risk'] = '高'
                elif guarantee_ratio > 0.3:
                    credit_risk['guarantee_risk'] = '中'
                else:
                    credit_risk['guarantee_risk'] = '低'
            
            self.logger.info("信用风险评估完成")
            return credit_risk
            
        except Exception as e:
            self.logger.error(f"信用风险评估时出现错误: {e}")
            raise

    def assess_market_risk(self, business_data: pd.DataFrame) -> Dict[str, Any]:
        """
        评估市场风险
        :param business_data: 业务数据
        :return: 市场风险评估结果
        """
        market_risk = {}
        
        try:
            # 评估利率风险敞口
            if 'interest_rate_exposure' in business_data.columns:
                ir_exposure = business_data['interest_rate_exposure'].iloc[0]
                if ir_exposure > 0.5:
                    market_risk['interest_rate_risk'] = '高'
                elif ir_exposure > 0.3:
                    market_risk['interest_rate_risk'] = '中'
                else:
                    market_risk['interest_rate_risk'] = '低'
            
            # 评估行业集中度风险
            if 'industry_concentration' in business_data.columns:
                industry_concentration = business_data['industry_concentration'].iloc[0]
                if industry_concentration > 0.6:
                    market_risk['industry_concentration_risk'] = '高'
                elif industry_concentration > 0.4:
                    market_risk['industry_concentration_risk'] = '中'
                else:
                    market_risk['industry_concentration_risk'] = '低'
            
            # 评估汇率风险
            if 'foreign_exchange_exposure' in business_data.columns:
                fx_exposure = business_data['foreign_exchange_exposure'].iloc[0]
                if fx_exposure > 0.4:
                    market_risk['exchange_rate_risk'] = '高'
                elif fx_exposure > 0.2:
                    market_risk['exchange_rate_risk'] = '中'
                else:
                    market_risk['exchange_rate_risk'] = '低'
            
            # 评估流动性风险
            if 'liquidity_ratio' in business_data.columns:
                liquidity_ratio = business_data['liquidity_ratio'].iloc[0]
                if liquidity_ratio < 0.2:
                    market_risk['liquidity_risk'] = '高'
                elif liquidity_ratio < 0.4:
                    market_risk['liquidity_risk'] = '中'
                else:
                    market_risk['liquidity_risk'] = '低'
            
            self.logger.info("市场风险评估完成")
            return market_risk
            
        except Exception as e:
            self.logger.error(f"市场风险评估时出现错误: {e}")
            raise

    def assess_operational_risk(self, business_data: pd.DataFrame) -> Dict[str, Any]:
        """
        评估操作风险
        :param business_data: 业务数据
        :return: 操作风险评估结果
        """
        operational_risk = {}
        
        try:
            # 评估合规风险
            if 'compliance_score' in business_data.columns:
                compliance_score = business_data['compliance_score'].iloc[0]
                if compliance_score < 0.6:
                    operational_risk['compliance_risk'] = '高'
                elif compliance_score < 0.8:
                    operational_risk['compliance_risk'] = '中'
                else:
                    operational_risk['compliance_risk'] = '低'
            
            # 评估系统稳定性
            if 'system_stability_score' in business_data.columns:
                stability_score = business_data['system_stability_score'].iloc[0]
                if stability_score < 0.6:
                    operational_risk['system_risk'] = '高'
                elif stability_score < 0.8:
                    operational_risk['system_risk'] = '中'
                else:
                    operational_risk['system_risk'] = '低'
            
            # 评估人为风险
            if 'human_error_rate' in business_data.columns:
                error_rate = business_data['human_error_rate'].iloc[0]
                if error_rate > 0.05:
                    operational_risk['human_risk'] = '高'
                elif error_rate > 0.02:
                    operational_risk['human_risk'] = '中'
                else:
                    operational_risk['human_risk'] = '低'
            
            # 评估流程风险
            if 'process_efficiency_score' in business_data.columns:
                process_score = business_data['process_efficiency_score'].iloc[0]
                if process_score < 0.6:
                    operational_risk['process_risk'] = '高'
                elif process_score < 0.8:
                    operational_risk['process_risk'] = '中'
                else:
                    operational_risk['process_risk'] = '低'
            
            self.logger.info("操作风险评估完成")
            return operational_risk
            
        except Exception as e:
            self.logger.error(f"操作风险评估时出现错误: {e}")
            raise

    def calculate_overall_risk_score(self, credit_risk: Dict[str, str], 
                                   market_risk: Dict[str, str], 
                                   operational_risk: Dict[str, str]) -> Dict[str, Any]:
        """
        计算总体风险评分
        :param credit_risk: 信用风险评估
        :param market_risk: 市场风险评估
        :param operational_risk: 操作风险评估
        :return: 总体风险评估结果
        """
        # 将风险等级转换为数值（高=1.0, 中=0.6, 低=0.3，更合理的风险权重）
        risk_mapping = {'高': 1.0, '中': 0.6, '低': 0.3}
        
        # 计算各类风险的平均分
        credit_scores = [risk_mapping[risk] for risk in credit_risk.values()]
        market_scores = [risk_mapping[risk] for risk in market_risk.values()]
        operational_scores = [risk_mapping[risk] for risk in operational_risk.values()]
        
        avg_credit_risk = sum(credit_scores) / len(credit_scores) if credit_scores else 0.3
        avg_market_risk = sum(market_scores) / len(market_scores) if market_scores else 0.3
        avg_operational_risk = sum(operational_scores) / len(operational_scores) if operational_scores else 0.3
        
        # 风险权重配置（可以根据业务重点调整）
        risk_weights = {
            'credit_risk': 0.4,    # 信用风险权重最高
            'market_risk': 0.3,     # 市场风险权重次之
            'operational_risk': 0.3 # 操作风险权重次之
        }
        
        # 计算加权平均风险评分
        overall_risk_score = (
            avg_credit_risk * risk_weights['credit_risk'] +
            avg_market_risk * risk_weights['market_risk'] +
            avg_operational_risk * risk_weights['operational_risk']
        )
        
        # 确定总体风险等级，使用更精细的阈值
        thresholds = self.config['analysis']['risk_assessment']
        if overall_risk_score <= thresholds['low_risk_threshold'] * 0.8:
            overall_risk_level = '低风险'
        elif overall_risk_score <= thresholds['low_risk_threshold']:
            overall_risk_level = '低-中风险'
        elif overall_risk_score <= thresholds['medium_risk_threshold']:
            overall_risk_level = '中风险'
        elif overall_risk_score <= thresholds['medium_risk_threshold'] * 1.2:
            overall_risk_level = '中-高风险'
        else:
            overall_risk_level = '高风险'
        
        # 计算各风险类别得分，用于更详细的风险分析
        risk_category_scores = {
            'credit_risk_score': avg_credit_risk,
            'market_risk_score': avg_market_risk,
            'operational_risk_score': avg_operational_risk
        }
        
        return {
            'overall_risk_score': overall_risk_score,
            'overall_risk_level': overall_risk_level,
            'risk_category_scores': risk_category_scores,
            'detailed_risks': {
                'credit_risk': credit_risk,
                'market_risk': market_risk,
                'operational_risk': operational_risk
            }
        }

    def generate_risk_insights(self, risk_assessment: Dict[str, Any]) -> str:
        """
        生成风险洞察
        :param risk_assessment: 风险评估结果
        :return: 风险洞察文本
        """
        insights = ["# 风险洞察分析", ""]
        
        # 总体风险评估
        insights.append("## 1. 总体风险评估")
        overall_level = risk_assessment['overall_risk_level']
        overall_score = risk_assessment['overall_risk_score']
        insights.append(f"- 总体风险等级: {overall_level}")
        insights.append(f"- 总体风险评分: {overall_score:.2f} (满分1.0)")
        
        # 风险等级说明
        risk_level_desc = {
            '低风险': '公司风险状况良好，各项风险指标处于安全范围内，基本无风险隐患。',
            '低-中风险': '公司风险状况基本可控，但部分风险指标接近预警线，需要关注。',
            '中风险': '公司存在一定风险，部分风险指标已经超过预警线，需要采取措施进行风险管控。',
            '中-高风险': '公司面临较大风险，多项风险指标已经超过安全阈值，需要立即采取有效措施。',
            '高风险': '公司风险状况严重，多项风险指标处于危险水平，面临重大风险隐患。'
        }
        insights.append(f"- 风险状况描述: {risk_level_desc.get(overall_level, '公司风险状况需要进一步评估。')}")
        insights.append("")
        
        # 风险类别分析
        insights.append("## 2. 风险类别分析")
        
        # 风险类别得分
        risk_category_scores = risk_assessment.get('risk_category_scores', {})
        insights.append("### 风险类别得分")
        for risk_type, score in risk_category_scores.items():
            risk_type_name = risk_type.replace('_score', '')
            insights.append(f"- {risk_type_name}: {score:.2f}")
        insights.append("")
        
        # 详细风险分析
        detailed_risks = risk_assessment['detailed_risks']
        
        # 信用风险分析
        insights.append("### 信用风险分析")
        credit_risks = detailed_risks.get('credit_risk', {})
        if credit_risks:
            # 信用风险概述
            high_credit_risks = [rt for rt, level in credit_risks.items() if level == '高']
            medium_credit_risks = [rt for rt, level in credit_risks.items() if level == '中']
            if high_credit_risks:
                insights.append(f"- 信用风险状况: 存在{len(high_credit_risks)}个高风险项，{len(medium_credit_risks)}个中风险项，信用风险需要重点关注。")
            elif medium_credit_risks:
                insights.append(f"- 信用风险状况: 存在{len(medium_credit_risks)}个中风险项，信用风险基本可控。")
            else:
                insights.append(f"- 信用风险状况: 所有信用风险项均为低风险，信用风险控制良好。")
            
            # 详细信用风险项
            insights.append("- 详细风险项:")
            for risk_type, level in credit_risks.items():
                # 风险名称转换为中文
                risk_name_map = {
                    'customer_concentration_risk': '客户集中度风险',
                    'npa_risk': '不良资产率风险',
                    'overdue_risk': '逾期率风险',
                    'guarantee_risk': '担保风险',
                    'credit_risk': '信用风险'
                }
                risk_name = risk_name_map.get(risk_type, risk_type)
                insights.append(f"  - {risk_name}: {level}")
                
                # 风险说明
                if level == '高':
                    if risk_type == 'customer_concentration_risk':
                        insights.append(f"    - 风险说明: 客户集中度较高，存在对少数客户过度依赖的风险，若主要客户流失将对公司业务造成重大影响。")
                    elif risk_type == 'npa_risk':
                        insights.append(f"    - 风险说明: 不良资产率较高，资产质量下降，可能导致资产损失和盈利能力下降。")
        else:
            insights.append("- 信用风险状况: 无信用风险数据，无法进行详细分析。")
        insights.append("")
        
        # 市场风险分析
        insights.append("### 市场风险分析")
        market_risks = detailed_risks.get('market_risk', {})
        if market_risks:
            # 市场风险概述
            high_market_risks = [rt for rt, level in market_risks.items() if level == '高']
            medium_market_risks = [rt for rt, level in market_risks.items() if level == '中']
            if high_market_risks:
                insights.append(f"- 市场风险状况: 存在{len(high_market_risks)}个高风险项，{len(medium_market_risks)}个中风险项，市场风险需要重点关注。")
            elif medium_market_risks:
                insights.append(f"- 市场风险状况: 存在{len(medium_market_risks)}个中风险项，市场风险基本可控。")
            else:
                insights.append(f"- 市场风险状况: 所有市场风险项均为低风险，市场风险控制良好。")
            
            # 详细市场风险项
            insights.append("- 详细风险项:")
            for risk_type, level in market_risks.items():
                # 风险名称转换为中文
                risk_name_map = {
                    'interest_rate_risk': '利率风险',
                    'industry_concentration_risk': '行业集中度风险',
                    'exchange_rate_risk': '汇率风险',
                    'liquidity_risk': '流动性风险',
                    'market_risk': '市场风险'
                }
                risk_name = risk_name_map.get(risk_type, risk_type)
                insights.append(f"  - {risk_name}: {level}")
                
                # 风险说明
                if level == '高':
                    if risk_type == 'interest_rate_risk':
                        insights.append(f"    - 风险说明: 利率风险敞口较大，市场利率波动可能对公司财务状况造成重大影响。")
                    elif risk_type == 'industry_concentration_risk':
                        insights.append(f"    - 风险说明: 行业集中度较高，存在对特定行业过度依赖的风险，若该行业出现下行将对公司业务造成重大影响。")
        else:
            insights.append("- 市场风险状况: 无市场风险数据，无法进行详细分析。")
        insights.append("")
        
        # 操作风险分析
        insights.append("### 操作风险分析")
        operational_risks = detailed_risks.get('operational_risk', {})
        if operational_risks:
            # 操作风险概述
            high_operational_risks = [rt for rt, level in operational_risks.items() if level == '高']
            medium_operational_risks = [rt for rt, level in operational_risks.items() if level == '中']
            if high_operational_risks:
                insights.append(f"- 操作风险状况: 存在{len(high_operational_risks)}个高风险项，{len(medium_operational_risks)}个中风险项，操作风险需要重点关注。")
            elif medium_operational_risks:
                insights.append(f"- 操作风险状况: 存在{len(medium_operational_risks)}个中风险项，操作风险基本可控。")
            else:
                insights.append(f"- 操作风险状况: 所有操作风险项均为低风险，操作风险控制良好。")
            
            # 详细操作风险项
            insights.append("- 详细风险项:")
            for risk_type, level in operational_risks.items():
                # 风险名称转换为中文
                risk_name_map = {
                    'compliance_risk': '合规风险',
                    'system_risk': '系统风险',
                    'human_risk': '人为风险',
                    'process_risk': '流程风险',
                    'operational_risk': '操作风险'
                }
                risk_name = risk_name_map.get(risk_type, risk_type)
                insights.append(f"  - {risk_name}: {level}")
                
                # 风险说明
                if level == '高':
                    if risk_type == 'compliance_risk':
                        insights.append(f"    - 风险说明: 合规评分较低，存在合规隐患，可能面临监管处罚或法律风险。")
                    elif risk_type == 'system_risk':
                        insights.append(f"    - 风险说明: 系统稳定性较差，可能导致业务中断或数据安全问题。")
        else:
            insights.append("- 操作风险状况: 无操作风险数据，无法进行详细分析。")
        insights.append("")
        
        # 风险排序与重点关注
        insights.append("## 3. 风险排序与重点关注")
        
        # 识别需要重点关注的风险
        all_risks = []
        for risk_category, risks in detailed_risks.items():
            for risk_type, level in risks.items():
                all_risks.append((risk_type, level, risk_category))
        
        # 按风险等级排序
        risk_level_order = {'高': 3, '中': 2, '低': 1}
        all_risks.sort(key=lambda x: (-risk_level_order.get(x[1], 0), x[0]))
        
        # 重点关注风险列表
        high_priority_risks = [risk for risk in all_risks if risk[1] == '高']
        medium_priority_risks = [risk for risk in all_risks if risk[1] == '中']
        
        if high_priority_risks:
            insights.append("### 高优先级风险（需要立即处理）")
            for i, (risk_type, level, category) in enumerate(high_priority_risks, 1):
                risk_name_map = {
                'customer_concentration_risk': '客户集中度风险',
                'npa_risk': '不良资产率风险',
                'overdue_risk': '逾期率风险',
                'guarantee_risk': '担保风险',
                'interest_rate_risk': '利率风险',
                'industry_concentration_risk': '行业集中度风险',
                'exchange_rate_risk': '汇率风险',
                'liquidity_risk': '流动性风险',
                'compliance_risk': '合规风险',
                'system_risk': '系统风险',
                'human_risk': '人为风险',
                'process_risk': '流程风险'
            }
                risk_name = risk_name_map.get(risk_type, risk_type)
                category_name = category.replace('_risk', '')
                insights.append(f"{i}. {risk_name} ({category_name}): {level}")
        
        if medium_priority_risks:
            insights.append("\n### 中优先级风险（需要关注）")
            for i, (risk_type, level, category) in enumerate(medium_priority_risks, 1):
                risk_name_map = {
                'customer_concentration_risk': '客户集中度风险',
                'npa_risk': '不良资产率风险',
                'overdue_risk': '逾期率风险',
                'guarantee_risk': '担保风险',
                'interest_rate_risk': '利率风险',
                'industry_concentration_risk': '行业集中度风险',
                'exchange_rate_risk': '汇率风险',
                'liquidity_risk': '流动性风险',
                'compliance_risk': '合规风险',
                'system_risk': '系统风险',
                'human_risk': '人为风险',
                'process_risk': '流程风险'
            }
                risk_name = risk_name_map.get(risk_type, risk_type)
                category_name = category.replace('_risk', '')
                insights.append(f"{i}. {risk_name} ({category_name}): {level}")
        insights.append("")
        
        # 风险缓解建议
        insights.append("## 4. 风险缓解建议")
        
        # 按风险类别提供建议
        insights.append("### 信用风险缓解建议")
        credit_risks = detailed_risks.get('credit_risk', {})
        if any(level == '高' for level in credit_risks.values()):
            insights.append("1. **客户集中度风险管控**: 制定客户多元化战略，拓展新客户群体，降低对单一客户的依赖度；对大客户进行定期风险评估，建立大客户风险预警机制。")
            insights.append("2. **不良资产处置**: 建立完善的不良资产管理机制，加大不良资产处置力度；优化客户信用评估体系，提高风险识别能力。")
            insights.append("3. **信用风险监控**: 建立实时信用风险监控系统，对客户信用状况进行动态跟踪；定期进行信用风险压力测试。")
        elif any(level == '中' for level in credit_risks.values()):
            insights.append("1. **客户结构优化**: 逐步优化客户结构，降低对高风险客户的依赖；加强客户关系管理，提高客户黏性。")
            insights.append("2. **风险预警机制**: 完善信用风险预警机制，对接近预警线的客户进行重点监控。")
        else:
            insights.append("1. **风险防控机制保持**: 继续保持现有的信用风险防控机制，定期进行风险评估和压力测试。")
        
        insights.append("\n### 市场风险缓解建议")
        market_risks = detailed_risks.get('market_risk', {})
        if any(level == '高' for level in market_risks.values()):
            insights.append("1. **利率风险对冲**: 利用金融衍生品等工具对冲利率风险；优化资产负债结构，降低利率敏感性。")
            insights.append("2. **行业多元化**: 制定行业多元化战略，拓展新的业务领域，降低对特定行业的依赖。")
            insights.append("3. **市场风险监测**: 建立市场风险监测系统，实时跟踪市场变化；定期进行市场风险分析和压力测试。")
        elif any(level == '中' for level in market_risks.values()):
            insights.append("1. **市场风险预警**: 完善市场风险预警机制，对市场变化进行及时预警；优化产品结构，提高抗市场风险能力。")
            insights.append("2. **行业研究**: 加强对重点行业的研究，提高市场预判能力；建立行业风险评估体系。")
        else:
            insights.append("1. **市场风险防控机制保持**: 继续保持现有的市场风险防控机制，定期进行市场风险评估。")
        
        insights.append("\n### 操作风险缓解建议")
        operational_risks = detailed_risks.get('operational_risk', {})
        if any(level == '高' for level in operational_risks.values()):
            insights.append("1. **合规体系建设**: 加强合规管理体系建设，完善合规管理制度；定期进行合规培训和检查。")
            insights.append("2. **系统升级与安全**: 加大系统投入，优化系统架构，提高系统稳定性和安全性；建立系统应急预案和灾难恢复机制。")
            insights.append("3. **操作流程优化**: 完善操作流程，减少操作风险点；加强员工培训，提高员工风险意识和操作技能。")
        elif any(level == '中' for level in operational_risks.values()):
            insights.append("1. **内部控制优化**: 完善内部控制机制，加强内部审计和监督；定期进行操作风险评估。")
            insights.append("2. **系统优化**: 逐步优化系统功能，提高系统运行效率和安全性；加强系统运行监控。")
        else:
            insights.append("1. **操作风险防控机制保持**: 继续保持现有的操作风险防控机制，定期进行操作风险评估和检查。")
        
        # 整体风险管理建议
        insights.append("\n### 整体风险管理建议")
        if overall_level in ['高风险', '中-高风险']:
            insights.append("1. **风险治理架构优化**: 完善风险治理架构，明确风险管理职责；建立专门的风险管理委员会，加强风险统筹管理。")
            insights.append("2. **风险预警系统建设**: 建立全面的风险预警系统，实现对各类风险的实时监控和预警；制定风险应急预案，提高风险应对能力。")
            insights.append("3. **风险文化建设**: 加强风险文化建设，提高全员风险意识；定期进行风险管理培训和演练。")
            insights.append("4. **风险评估常态化**: 建立常态化的风险评估机制，定期进行全面风险评估；及时更新风险偏好和风险容忍度。")
        elif overall_level in ['中风险', '低-中风险']:
            insights.append("1. **风险管控机制完善**: 完善现有风险管控机制，加强对重点风险的管控；建立风险评估常态化机制。")
            insights.append("2. **风险监控加强**: 加强风险监控力度，特别是对接近预警线的风险指标；定期进行风险压力测试。")
            insights.append("3. **风险培训与意识提升**: 加强员工风险培训，提高全员风险意识；建立风险案例库，进行风险警示教育。")
        else:
            insights.append("1. **风险防控机制保持**: 继续保持现有的风险防控机制，定期进行风险评估和检查。")
            insights.append("2. **风险预警机制完善**: 完善风险预警机制，提高风险预警的准确性和及时性。")
            insights.append("3. **行业最佳实践学习**: 学习行业最佳风险管理实践，持续优化风险管理体系。")
        
        # 风险展望
        insights.append("\n## 5. 风险展望与结论")
        
        # 基于当前风险状况预测未来
        if overall_level in ['高风险', '中-高风险']:
            insights.append("- **风险展望**: 公司面临的风险压力较大，若不采取有效措施，风险状况可能进一步恶化。建议立即启动全面风险管理改进计划，重点关注高优先级风险的处置。")
        elif overall_level == '中风险':
            insights.append("- **风险展望**: 公司风险状况处于可控范围内，但需要持续关注风险变化趋势。建议加强风险监控，完善风险管控机制，防止风险进一步升级。")
        else:
            insights.append("- **风险展望**: 公司风险状况良好，风险压力较小。建议继续保持现有的风险管理水平，定期进行风险评估和检查，持续优化风险管理体系。")
        
        # 综合结论
        insights.append("- **综合结论**: 公司风险状况整体处于{overall_level}水平，{len(high_priority_risks)}个高优先级风险，{len(medium_priority_risks)}个中优先级风险，需要采取针对性措施进行风险管控。")
        insights.append("- **管理建议**: 建议公司根据风险评估结果，制定详细的风险管理改进计划，明确责任人和时间节点，确保各项风险管控措施得到有效落实。")
        
        return "\n".join(insights)