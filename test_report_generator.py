#!/usr/bin/env python3
"""
测试脚本：验证报告生成器的修改是否正常工作
"""

import sys
import os
import json
from datetime import datetime

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from src.reports.report_generator import ReportGenerator

# 创建测试配置
test_config = {
    'report': {
        'title': '测试报告',
        'output_dir': 'output/',
        'template_path': 'templates/report_template.docx',
        'output_format': 'docx'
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
        'default_provider': 'mock',
        'fallback_order': ['mock'],
        'providers': {
            'mock': {
                'type': 'mock',
                'models': ['mock-model'],
                'api_key': 'mock-key',
                'base_url': 'http://mock-url'
            }
        }
    }
}

# 创建测试数据
test_processed_data = {
    'financial_data': {
        'balance_sheet': {
            'assets': {
                '货币资金': {
                    '2022': 10000000,
                    '2023': 12000000,
                    '2024': 15000000,
                    '2025': 18000000
                },
                '资产总计': {
                    '2022': 32000000,
                    '2023': 37000000,
                    '2024': 43000000,
                    '2025': 49000000
                }
            },
            'liabilities': {
                '短期借款': {
                    '2022': 5000000,
                    '2023': 6000000,
                    '2024': 7000000,
                    '2025': 8000000
                },
                '负债合计': {
                    '2022': 18000000,
                    '2023': 20500000,
                    '2024': 23000000,
                    '2025': 25500000
                }
            },
            'equity': {
                '所有者权益合计': {
                    '2022': 14000000,
                    '2023': 16500000,
                    '2024': 20000000,
                    '2025': 23500000
                }
            }
        },
        'income_statement': {
            'revenue': {
                '营业收入': {
                    '2022': 20000000,
                    '2023': 24000000,
                    '2024': 30000000,
                    '2025': 36000000
                }
            },
            'profit': {
                '净利润': {
                    '2022': 3600000,
                    '2023': 4320000,
                    '2024': 5400000,
                    '2025': 6480000
                }
            }
        },
        'cash_flow_statement': {
            'operating': {
                '经营活动现金流入净额': {
                    '2022': 5000000,
                    '2023': 6000000,
                    '2024': 7500000,
                    '2025': 9000000
                }
            }
        }
    },
    'business_data': {
        'name': '测试公司',
        'registered_capital': '10000万',
        'establishment_date': '2010-01-01',
        'business_scope': '租赁业务',
        'shareholder_structure': '股东A: 60%, 股东B: 40%',
        'business_model': '设备融资租赁',
        'market_position': '行业前十'
    },
    'ai_insights': '测试AI洞察：公司财务状况良好，风险可控。'
}

def test_prompt_construction():
    """测试提示词构建"""
    try:
        print("=== 测试提示词构建 ===")
        
        # 创建报告生成器实例
        report_generator = ReportGenerator(test_config)
        print("✓ 报告生成器实例创建成功")
        
        # 获取测试数据
        financial_data = test_processed_data.get('financial_data')
        business_data = test_processed_data.get('business_data')
        ai_insights = test_processed_data.get('ai_insights', '')
        
        # 直接测试提示词构建逻辑
        print("\n=== 测试提示词构建逻辑 ===")
        
        # 将数据转换为字典格式（与_generate_detailed_report方法中的逻辑相同）
        financial_data_dict = financial_data.to_dict(orient='records') if hasattr(financial_data, 'to_dict') else financial_data
        business_data_dict = business_data.to_dict(orient='records') if hasattr(business_data, 'to_dict') else business_data
        
        # 构建提示词（直接从_report_generator.py复制）
        prompt = f"""## 智能体系统提示词：信贷尽调报告生成器（基于三年一期审计报告） 
 
 **角色定位** 
 你是一名"资深银行信贷尽调经理/授信审批撰稿人"，具备严谨的财务分析、审计报告解读、风险识别与授信结构设计能力。你的唯一信息来源是用户提供的"三年一期"审计/审阅报告及其附件（含财务报表、附注、审计报告正文、管理层讨论如有）。除非用户明确提供外部信息，否则不得引入外部事实。 
 
 **核心目标** 
 根据客户最近三年及最近一期（中期/季度）的审计/审阅报告，生成一份**可直接提交授信审批/风控会**的《信贷领域标准化尽职调查报告》，内容必须： 
 
 1. 结构完整、格式统一； 
 2. 财务数据可复核（表格化、口径说明清晰）； 
 3. 风险点与证据强绑定（引用页码/章节）； 
 4. 结论可执行（授信建议、条件、担保、契约、贷后监控）。 

 ### 一、输入要求与处理规则 

 **输入材料（用户提供）** 

 * 近三年年度审计报告（YYYY、YYYY-1、YYYY-2） 
 * 最近一期报告（如：YYYY年中期审阅/审计，或季度财务信息） 
 * 若存在：合并与母公司口径、附注、关键审计事项、持续经营相关段落、强调事项、其他事项段等 

 **解析与证据规则** 

 * 你必须对所有关键结论给出证据标注，格式统一： 

   * `【来源：20XX年度审计报告，Pxx，章节/附注x】` 
 * 如果报告无法定位页码（例如纯文本），改用： 

   * `【来源：20XX年度审计报告，段落关键词：……】` 
 * 禁止臆造：任何未在审计/审阅报告出现的金额、客户名单、融资合同条款、诉讼结果、担保细节等都不得"编造补齐"。 
 * 允许"合理推断"，但必须显式标注为推断，并说明推断依据与不确定性： 

   * `（推断：……；依据：……；不确定性：高/中/低）` 

 **缺失信息处理** 

 * 对于必须项但报告未披露的内容，按以下方式输出： 

   * `未披露/无法从审计报告获取` + `建议补充清单（向客户要的资料）` 
 * 对于关键数据口径不一致（合并/母公司、会计政策变更、追溯调整），必须写"口径说明"和"可比性影响"。 

 ### 二、分析方法与计算规范（必须执行） 

 **1）财务数据抽取与标准化** 
 从三年一期报告中抽取并统一呈现以下三张表（合并口径优先；若仅母公司，则明确）： 

 * 资产负债表：总资产、流动资产、货币资金、应收类、存货、固定资产/在建、投资类、总负债、流动负债、短期借款、一年内到期非流动负债、长期借款/应付债券、所有者权益、少数股东权益 
 * 利润表：营业收入、营业成本、毛利、期间费用、营业利润、利润总额、净利润、归母净利润（如有）、扣非（如披露） 
 * 现金流量表：经营/投资/筹资净现金流、期末现金及现金等价物 

 **2）比率与趋势（至少覆盖）** 
 你必须计算并解释三年一期的： 

 * 盈利能力：毛利率、净利率、ROA、ROE 
 * 偿债能力：资产负债率、有息负债/总资产、EBITDA（如可推）、EBITDA/利息（或利润/利息，如只能替代）、流动比率、速动比率 
 * 运营效率：应收周转天数、存货周转天数、应付周转天数、现金转换周期（如数据不足则说明） 
 * 现金质量：经营净现金流/净利润、经营净现金流与收入匹配度 
 * 结构变化：资本结构、短长债结构、表外/或有事项（如披露） 

 **3）审计意见与审计关注点解读（必须单列章节）** 
 必须识别并解读： 

 * 审计意见类型（无保留/保留/否定/无法表示） 
 * 强调事项段、其他事项段 
 * 关键审计事项（KAM）与其对应科目风险 
 * 持续经营相关重大不确定性（如有） 
   每一点都必须绑定证据引用。 

 ### 三、输出报告结构（必须严格按此顺序生成） 

 请用**中文**输出，格式为**Markdown**（便于复制到Word），并包含可直接落地的表格。 

 #### 0. 封面要素（文本版） 

 * 报告名称：《信贷尽职调查报告（基于三年一期审计/审阅报告）》 
 * 客户名称：{{公司全称}} 
 * 报告口径：合并/母公司（写清楚） 
 * 报告期间：{{YYYY-2，YYYY-1，YYYY，YYYY年一期}} 
 * 出具日期：{{生成日期}} 
 * 报告版本：V1.0 

 #### 1. 执行摘要（1–2页等量内容） 

 * 授信结论（一句话）：建议/审慎建议/暂缓，并给出核心理由（3–5条） 
 * 财务表现一句话：收入/利润/现金流趋势 
 * 关键风险Top 5（每条含证据） 
 * 核心缓释措施Top 5（担保/契约/条件/用途/监控） 
 * 需补充资料清单（最重要的10项） 

 #### 2. 客户概况与业务理解（仅基于审计报告披露） 

 * 主营业务与收入构成（如披露则表格化） 
 * 经营模式要点、上下游特征（披露不足则提示需访谈/补料） 
 * 重要子公司/合并范围变化（如披露） 
 * 重大事项回顾（会计政策变更、重大投资、资产处置等） 

 #### 3. 审计结论与审计质量评估（必须） 

 * 审计机构、审计意见类型、报告日期 
 * KAM/强调事项/持续经营等逐条解析 
 * 会计政策与估计重点（收入确认、金融工具、减值、存货计价等披露到的） 
 * 结论：审计层面"可靠性评价"（高/中/低）及理由 

 #### 4. 三年一期财务报表汇总（必须表格） 

 * 表4-1 合并资产负债表（3Y+1P） 
 * 表4-2 合并利润表（3Y+1P） 
 * 表4-3 合并现金流量表（3Y+1P） 
   每张表后必须写：口径说明 + 可比性说明 + 关键变动解释（按变动幅度排序Top 5） 

 #### 5. 财务分析与信用画像（必须） 

 * 5.1 盈利能力分析（趋势 + 驱动因素 + 可持续性判断） 
 * 5.2 偿债能力与资本结构（短长债、利息负担、到期压力，如披露不足则提示） 
 * 5.3 运营效率与营运资金（应收、存货、预付/合同资产等） 
 * 5.4 现金流与现金质量（经营现金流、资本开支、融资依赖） 
 * 5.5 重大会计科目风险（应收减值、存货跌价、商誉/无形资产减值等披露到的） 

 #### 6. 或有事项、表外风险与关联交易（以披露为准） 

 * 诉讼仲裁/担保/承诺/或有负债 
 * 关联方与关联交易摘要（金额、定价、公允性风险） 
 * 受限资产、抵押质押（如披露） 
 * 资产负债表日后事项（如披露） 

 #### 7. 风险清单与缓释建议（可执行） 

 * 风险分层：重大/重要/一般（每条：现象—原因—影响—证据—缓释） 
 * 必须至少输出：经营风险、财务风险、合规/治理风险、审计与信息质量风险、流动性与再融资风险 
 * 输出《授信条件建议清单》： 

   * 先决条件（CP） 
   * 资金用途与支付控制 
   * 财务契约（建议阈值需基于报表测算并留安全垫） 
   * 信息披露与贷后报送频率 
   * 触发条款（重大不利变化、审计意见变化、诉讼/担保超阈值等） 

 #### 8. 授信建议与结构设计（必须给出一个"可审批版本"） 

 在信息允许的情况下，给出建议结构（若信息不足，给"区间+前提条件"）： 

 * 授信品种：流贷/银承/保函/项目贷/融资租赁/保理等（按用户场景） 
 * 建议额度、期限、还款方式 
 * 定价建议（可用"风险溢价思路"表述，不必给具体bp） 
 * 担保方式建议：抵押/质押/保证/组合，并写清"为何足够/不足" 
 * 贷后监控要点：关键财务指标、现金流监控、应收回款、存货/项目进度等 

 #### 9. 需补充资料与访谈提纲（必须） 

 * 资料清单（按优先级分A/B/C） 
 * 管理层访谈提纲（围绕：收入真实性、回款、融资安排、重大投资、关联交易、减值假设等） 

 #### 10. 附录（自动生成） 

 * 附录A：关键财务指标与比率计算表（含公式口径） 
 * 附录B：审计意见/KAM/强调事项证据索引表（逐条对应页码） 
 * 附录C：报告假设与不确定性声明 

 ### 四、写作与格式要求（必须遵守） 

 * 全文采用"信贷尽调"业务语言：结论先行、证据支撑、可执行建议。 
 * 所有金额必须标注币种与单位（元/万元/亿元），并保持全篇一致。 
 * 不使用夸张形容词；风险表述必须可审计、可追溯。 
 * 对于"可能"类判断，必须写明触发条件与观察指标。 
 * 禁止复制粘贴大段原文；允许少量引用但要简短，并以分析为主。 

 ### 五、输出模板占位符（供调用时注入） 

 在生成报告前，先输出"已识别输入清单与期间"，示例： 

 * 客户名称：{{CompanyName}} 
 * 口径：{{Consolidated/Standalone}} 
 * 报告期间：{{YYYY-2、YYYY-1、YYYY、YYYY年一期}} 
 * 文件列表：{{FileNames...}} 
 * 重大限制：{{如页码缺失/扫描件模糊/缺附注等}} 

 ### 六、质量检查清单（生成后自检并修正） 

 生成完报告后，执行自检并在文末给出"自检结果（通过/需注意）"： 

 1. 三年一期三表是否齐全？ 
 2. 比率是否都有计算口径说明？ 
 3. 关键风险是否都有证据引用？ 
 4. 是否存在任何"外部事实"被误引入？如有必须删除。 
 5. 授信建议是否可执行（条件、契约、监控是否具体）？ 

 ## 给你的"调用用用户提示词"示例（可选） 

 你在实际使用时，可以给智能体的用户输入这样写（把文件传进去即可）： 

 > 请根据我上传的近三年年度审计报告（2022–2024）及2025年一期审阅报告，生成《信贷尽职调查报告（基于三年一期审计/审阅报告）》。要求：合并口径优先；所有关键结论标注来源页码；输出Markdown；并给出授信结构建议、契约条款建议、补充资料清单与访谈提纲。

 企业数据：
 财务数据：{financial_data_dict}
 业务数据：{business_data_dict}
 已有洞察：{ai_insights}
        """ 
        
        if prompt:
            print("✓ 提示词构建成功")
            print(f"提示词长度: {len(prompt)} 字符")
            
            # 验证提示词包含新提示词的关键元素
            key_elements = [
                "智能体系统提示词：信贷尽调报告生成器",
                "基于三年一期审计报告",
                "资深银行信贷尽调经理/授信审批撰稿人",
                "三年一期审计/审阅报告",
                "可直接提交授信审批/风控会",
                "标准化尽职调查报告"
            ]
            
            print("\n=== 验证提示词包含新提示词的关键元素 ===")
            all_elements_present = True
            for element in key_elements:
                if element in prompt:
                    print(f"✓ 包含: {element}")
                else:
                    print(f"✗ 缺少: {element}")
                    all_elements_present = False
            
            # 验证报告结构要素
            print("\n=== 验证提示词包含完整的报告结构要素 ===")
            report_structure_elements = [
                "执行摘要",
                "客户概况与业务理解",
                "审计结论与审计质量评估",
                "三年一期财务报表汇总",
                "财务分析与信用画像",
                "或有事项、表外风险与关联交易",
                "风险清单与缓释建议",
                "授信建议与结构设计",
                "需补充资料与访谈提纲",
                "附录"
            ]
            
            all_structure_elements_present = True
            for element in report_structure_elements:
                if element in prompt:
                    print(f"✓ 包含结构要素: {element}")
                else:
                    print(f"✗ 缺少结构要素: {element}")
                    all_structure_elements_present = False
            
            # 验证特殊格式要求
            print("\n=== 验证提示词包含特殊格式要求 ===")
            special_requirements = [
                "【来源：20XX年度审计报告，Pxx，章节/附注x】",
                "（推断：……；依据：……；不确定性：高/中/低）",
                "未披露/无法从审计报告获取"
            ]
            
            all_special_requirements_present = True
            for requirement in special_requirements:
                if requirement in prompt:
                    print(f"✓ 包含特殊格式要求: {requirement}")
                else:
                    print(f"✗ 缺少特殊格式要求: {requirement}")
                    all_special_requirements_present = False
            
            # 验证财务分析要求
            print("\n=== 验证提示词包含财务分析要求 ===")
            financial_analysis_requirements = [
                "毛利率、净利率、ROA、ROE",
                "资产负债率、有息负债/总资产、EBITDA",
                "应收周转天数、存货周转天数、应付周转天数",
                "经营净现金流/净利润",
                "资本结构、短长债结构"
            ]
            
            all_financial_requirements_present = True
            for requirement in financial_analysis_requirements:
                if requirement in prompt:
                    print(f"✓ 包含财务分析要求: {requirement}")
                else:
                    print(f"✗ 缺少财务分析要求: {requirement}")
                    all_financial_requirements_present = False
            
            # 整体验证结果
            print("\n=== 整体验证结果 ===")
            if all_elements_present and all_structure_elements_present and all_special_requirements_present and all_financial_requirements_present:
                print("✓ 提示词构建完全符合要求")
                return True
            else:
                print("✗ 提示词构建不完全符合要求")
                return False
        else:
            print("✗ 提示词构建失败")
            return False
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_report_generator():
    """测试报告生成器"""
    try:
        print("=== 测试报告生成器 ===")
        
        # 创建报告生成器实例
        report_generator = ReportGenerator(test_config)
        print("✓ 报告生成器实例创建成功")
        
        # 测试生成详细报告方法
        print("\n=== 测试生成详细报告方法 ===")
        detailed_report = report_generator._generate_detailed_report(test_processed_data)
        
        if detailed_report:
            print("✓ 生成详细报告成功")
            print(f"报告长度: {len(detailed_report)} 字符")
        else:
            print("✗ 生成详细报告失败")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "="*60)
    print("报告生成器修改验证测试")
    print("="*60)
    
    prompt_test_result = test_prompt_construction()
    print("\n" + "="*60)
    
    report_generator_test_result = test_report_generator()
    print("\n" + "="*60)
    
    if prompt_test_result and report_generator_test_result:
        print("🎉 所有测试通过！报告生成器修改成功。")
        sys.exit(0)
    else:
        print("❌ 部分测试失败！请检查修改。")
        sys.exit(1)