"""
数据处理模块
负责加载、清洗和预处理租赁公司的相关数据
"""

import pandas as pd
import logging
import requests
import os
from typing import Dict, Any, Optional
from src.data.data_quality_checker import DataQualityChecker

# 数据库连接模块
import sqlite3
from sqlalchemy import create_engine, text

# 数据加密模块
from cryptography.fernet import Fernet
import base64
import hashlib


class DataProcessor:
    def __init__(self, config: Dict[str, Any]):
        """
        初始化数据处理器
        :param config: 配置信息
        :raises ValueError: 如果配置无效
        """
        if not config:
            raise ValueError("配置不能为空")
        
        if not isinstance(config, dict):
            raise ValueError("配置必须是字典类型")
        
        self.config = config
        self.logger = logging.getLogger(__name__)
        
        # 初始化数据质量检查器
        self.data_quality_checker = DataQualityChecker(config)
        
        # 初始化加密模块
        self.encryption_key = self._get_or_generate_encryption_key()
        self.cipher_suite = Fernet(self.encryption_key)
        
        # 敏感字段配置
        self.sensitive_fields = config.get('data_protection', {}).get('sensitive_fields', [
            'customer_name', 'id_card', 'phone_number', 'email', 'address',
            'bank_account', 'credit_card', 'salary', 'income',
            'registered_capital', 'shareholder_structure'
        ])
        
        self.logger.info("数据处理器初始化完成")

    def load_financial_data(self, file_path: str) -> pd.DataFrame:
        """
        加载财务数据
        :param file_path: 财务数据文件路径
        :return: 财务数据DataFrame
        :raises ValueError: 如果文件路径无效
        :raises FileNotFoundError: 如果文件不存在
        :raises Exception: 如果文件加载失败
        """
        if not file_path:
            raise ValueError("财务数据文件路径不能为空")
        
        if not isinstance(file_path, str):
            raise ValueError("财务数据文件路径必须是字符串类型")
        
        try:
            df = self._read_file(file_path)
            self.logger.info(f"成功加载财务数据，共{len(df)}行")
            return df
        except FileNotFoundError as e:
            self.logger.error(f"财务数据文件不存在: {e}")
            raise
        except Exception as e:
            self.logger.error(f"加载财务数据失败: {e}")
            raise

    def load_business_data(self, file_path: str) -> pd.DataFrame:
        """
        加载业务数据
        :param file_path: 业务数据文件路径
        :return: 业务数据DataFrame
        :raises ValueError: 如果文件路径无效
        :raises FileNotFoundError: 如果文件不存在
        :raises Exception: 如果文件加载失败
        """
        if not file_path:
            raise ValueError("业务数据文件路径不能为空")
        
        if not isinstance(file_path, str):
            raise ValueError("业务数据文件路径必须是字符串类型")
        
        try:
            df = self._read_file(file_path)
            self.logger.info(f"成功加载业务数据，共{len(df)}行")
            return df
        except FileNotFoundError as e:
            self.logger.error(f"业务数据文件不存在: {e}")
            raise
        except Exception as e:
            self.logger.error(f"加载业务数据失败: {e}")
            raise

    def _read_file(self, file_path: str) -> pd.DataFrame:
        """
        根据文件扩展名读取文件
        :param file_path: 文件路径
        :return: DataFrame
        :raises ValueError: 如果文件路径为空或无效
        :raises FileNotFoundError: 如果文件不存在
        :raises Exception: 如果文件读取失败
        """
        if not file_path:
            raise ValueError("文件路径不能为空")
        
        if not isinstance(file_path, str):
            raise ValueError("文件路径必须是字符串类型")
        
        try:
            if file_path.lower().endswith('.csv'):
                self.logger.info(f"读取CSV文件: {file_path}")
                return pd.read_csv(file_path)
            elif file_path.lower().endswith('.xlsx'):
                self.logger.info(f"读取Excel文件: {file_path}")
                return pd.read_excel(file_path, engine='openpyxl')
            elif file_path.lower().endswith('.xls'):
                self.logger.info(f"读取旧版Excel文件: {file_path}")
                return pd.read_excel(file_path, engine='xlrd')
            elif file_path.lower().endswith('.json'):
                self.logger.info(f"读取JSON文件: {file_path}")
                import json
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                return pd.DataFrame(data)
            elif file_path.lower().endswith('.parquet'):
                self.logger.info(f"读取Parquet文件: {file_path}")
                return pd.read_parquet(file_path)
            else:
                # 检查文件是否存在
                if not os.path.exists(file_path):
                    raise FileNotFoundError(f"文件不存在: {file_path}")
                
                self.logger.warning(f"不支持的文件类型: {file_path}，尝试使用Excel读取")
                try:
                    return pd.read_excel(file_path)
                except Exception as e:
                    self.logger.error(f"使用Excel读取文件 {file_path} 失败: {e}")
                    # 尝试使用其他通用方法读取
                    try:
                        self.logger.info(f"尝试使用CSV读取文件: {file_path}")
                        return pd.read_csv(file_path, delimiter=None, engine='python')
                    except Exception as e2:
                        self.logger.error(f"使用CSV读取文件 {file_path} 失败: {e2}")
                        raise Exception(f"无法读取文件 {file_path}，不支持的文件类型或格式错误") from e2
        except FileNotFoundError:
            self.logger.error(f"文件不存在: {file_path}")
            raise
        except Exception as e:
            self.logger.error(f"读取文件 {file_path} 失败: {e}")
            raise
    
    def connect_to_database(self, db_config: Dict[str, Any]) -> Any:
        """
        连接到数据库
        :param db_config: 数据库配置
        :return: 数据库连接对象
        :raises ValueError: 如果数据库配置无效
        :raises Exception: 如果数据库连接失败
        :raises ImportError: 如果缺少必要的数据库连接器
        """
        if not db_config:
            raise ValueError("数据库配置不能为空")
        
        if not isinstance(db_config, dict):
            raise ValueError("数据库配置必须是字典类型")
        
        db_type = db_config.get('type', 'sqlite')
        
        try:
            if db_type == 'sqlite':
                self.logger.info("连接到SQLite数据库")
                db_path = db_config.get('db_path', ':memory:')
                engine = create_engine(f'sqlite:///{db_path}')
                return engine.connect()
            elif db_type == 'postgresql':
                self.logger.info("连接到PostgreSQL数据库")
                # 动态导入psycopg2
                try:
                    import psycopg2
                except ImportError:
                    self.logger.error("PostgreSQL连接器未安装，请使用pip install psycopg2-binary安装")
                    raise ImportError("PostgreSQL连接器未安装，请使用pip install psycopg2-binary安装") from None
                
                connection_string = f"postgresql://{db_config['user']}:{db_config['password']}@"
                connection_string += f"{db_config['host']}:{db_config['port']}/{db_config['database']}"
                engine = create_engine(connection_string)
                return engine.connect()
            elif db_type == 'mysql':
                self.logger.info("连接到MySQL数据库")
                # 动态导入pymysql
                try:
                    import pymysql
                except ImportError:
                    self.logger.error("MySQL连接器未安装，请使用pip install pymysql安装")
                    raise ImportError("MySQL连接器未安装，请使用pip install pymysql安装") from None
                
                connection_string = f"mysql+pymysql://{db_config['user']}:{db_config['password']}@"
                connection_string += f"{db_config['host']}:{db_config['port']}/{db_config['database']}"
                engine = create_engine(connection_string)
                return engine.connect()
            else:
                raise ValueError(f"不支持的数据库类型: {db_type}")
        except Exception as e:
            self.logger.error(f"数据库连接失败: {e}")
            raise
    
    def load_data_from_database(self, db_config: Dict[str, Any], query: str) -> pd.DataFrame:
        """
        从数据库加载数据
        :param db_config: 数据库配置
        :param query: SQL查询语句
        :return: 数据DataFrame
        :raises ValueError: 如果数据库配置或查询无效
        :raises Exception: 如果数据加载失败
        """
        if not db_config:
            raise ValueError("数据库配置不能为空")
        
        if not query:
            raise ValueError("SQL查询不能为空")
        
        if not isinstance(query, str):
            raise ValueError("SQL查询必须是字符串类型")
        
        conn = None
        try:
            conn = self.connect_to_database(db_config)
            self.logger.info(f"执行SQL查询: {query[:100]}...")
            df = pd.read_sql(query, conn)
            self.logger.info(f"成功从数据库加载数据，共{len(df)}行")
            return df
        except Exception as e:
            self.logger.error(f"从数据库加载数据失败: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def load_data_from_api(self, api_config: Dict[str, Any]) -> pd.DataFrame:
        """
        从API加载数据
        :param api_config: API配置
        :return: 数据DataFrame
        :raises ValueError: 如果API配置无效
        :raises Exception: 如果数据加载失败
        """
        if not api_config:
            raise ValueError("API配置不能为空")
        
        if not isinstance(api_config, dict):
            raise ValueError("API配置必须是字典类型")
        
        url = api_config.get('url')
        if not url:
            raise ValueError("API URL不能为空")
        
        method = api_config.get('method', 'GET').upper()
        headers = api_config.get('headers', {})
        params = api_config.get('params', {})
        data = api_config.get('data', {})
        auth = api_config.get('auth')
        
        try:
            self.logger.info(f"调用API: {url} (方法: {method})")
            
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, auth=auth)
            elif method == 'POST':
                response = requests.post(url, headers=headers, params=params, json=data, auth=auth)
            else:
                raise ValueError(f"不支持的HTTP方法: {method}")
            
            response.raise_for_status()
            
            api_data = response.json()
            
            # 处理API响应，提取数据
            data_path = api_config.get('data_path')
            if data_path:
                # 支持嵌套路径，如 "data.results"
                for key in data_path.split('.'):
                    api_data = api_data[key]
            
            df = pd.DataFrame(api_data)
            self.logger.info(f"成功从API加载数据，共{len(df)}行")
            return df
        except Exception as e:
            self.logger.error(f"从API加载数据失败: {e}")
            raise

    def clean_data(self, df: pd.DataFrame, data_type: str = "financial") -> pd.DataFrame:
        """
        清洗数据
        :param df: 原始数据DataFrame
        :param data_type: 数据类型（用于质量检查）
        :return: 清洗后的数据DataFrame
        :raises ValueError: 如果输入数据无效
        :raises Exception: 如果数据清洗失败
        """
        if df is None:
            raise ValueError("输入数据不能为空")
        
        if not isinstance(df, pd.DataFrame):
            raise ValueError("输入数据必须是DataFrame类型")
        
        try:
            initial_rows = len(df)
            
            # 1. 清洗前的数据质量检查
            pre_cleaning_quality = self.data_quality_checker.check_data_quality(df, data_type)
            self.logger.info(f"清洗前数据质量状态: {pre_cleaning_quality['status']}")
            
            # 生成并记录清洗前的质量报告
            pre_report = self.data_quality_checker.generate_quality_report(pre_cleaning_quality, output_format="text")
            self.logger.debug(f"清洗前数据质量报告:\n{pre_report}")
            
            # 2. 处理缺失值
            df = df.fillna(0)
            
            # 3. 去除重复行
            df = df.drop_duplicates()
            duplicate_rows = initial_rows - len(df)
            
            # 4. 数据类型转换（根据需要）
            converted_cols = 0
            for col in df.select_dtypes(include=['object']).columns:
                try:
                    original_dtype = df[col].dtype
                    df[col] = pd.to_numeric(df[col], errors='ignore')
                    if df[col].dtype != original_dtype:
                        converted_cols += 1
                except Exception as e:
                    self.logger.warning(f"列 {col} 类型转换失败: {e}")
            
            # 5. 清洗后的数据质量检查
            post_cleaning_quality = self.data_quality_checker.check_data_quality(df, data_type)
            self.logger.info(f"清洗后数据质量状态: {post_cleaning_quality['status']}")
            
            # 生成并记录清洗后的质量报告
            post_report = self.data_quality_checker.generate_quality_report(post_cleaning_quality, output_format="text")
            self.logger.debug(f"清洗后数据质量报告:\n{post_report}")
            
            # 6. 如果质量仍不理想，自动改进数据质量
            if post_cleaning_quality['status'] in ['warning', 'failed']:
                self.logger.info("尝试自动改进数据质量...")
                df = self.data_quality_checker.improve_data_quality(df, post_cleaning_quality)
                
                # 检查改进后的质量
                improved_quality = self.data_quality_checker.check_data_quality(df, data_type)
                self.logger.info(f"自动改进后数据质量状态: {improved_quality['status']}")
            
            self.logger.info(f"数据清洗完成: 初始行 {initial_rows}, 移除重复行 {duplicate_rows}, 转换列类型 {converted_cols}, 最终行 {len(df)}")
            return df
        except Exception as e:
            self.logger.error(f"数据清洗失败: {e}")
            raise

    def _load_model_config(self):
        """
        加载大模型配置
        :return: 模型配置字典
        """
        import json
        
        model_config_file = 'model_config.json'
        # 定义默认模型配置
        DEFAULT_MODEL_CONFIG = {
            'model': 'openai',
            'api_key': '',
            'api_base': '',
            'temperature': 0.7,
            'max_tokens': 4096,
            'model_variant': '',
            'top_p': 1.0,
            'frequency_penalty': 0.0
        }
        
        model_config = DEFAULT_MODEL_CONFIG.copy()
        
        if os.path.exists(model_config_file):
            try:
                with open(model_config_file, 'r', encoding='utf-8') as f:
                    model_config.update(json.load(f))
            except Exception as e:
                self.logger.error(f"加载大模型配置失败: {e}")
        
        return model_config
    
    def _generate_prompt(self, financial_data, business_data, pdf_text=None):
        """
        生成大模型提示词
        :param financial_data: 财务数据（兼容旧接口）
        :param business_data: 业务数据（兼容旧接口）
        :param pdf_text: PDF文本内容（新接口）
        :return: 提示词字符串
        """
        # 如果提供了PDF文本，直接使用PDF文本作为分析对象
        if pdf_text:
            return f"""你现在是一位资深财务尽职调查专家，拥有30年财务分析和并购尽职调查经验。请基于提供的企业审计报告PDF文本，进行全面的财务尽职调查分析。

🎯 核心目标
请基于目标公司的审计报告PDF文本，进行全面的财务尽职调查分析，重点包括：关键财务比率计算与趋势解读、整体财务健康状况评估、潜在财务异常或风险信号识别，并提供具有商业洞察力的结论与建议。

📊 1. 财务比率分析
请按以下维度计算并分析目标公司近三年的关键财务比率，对比行业平均水平或主要竞争对手，并解释变动原因及业务含义：
盈利能力：毛利率、净利率、EBITDA利润率、ROE、ROA、ROIC
偿债能力：流动比率、速动比率、利息保障倍数、资产负债率、净负债/EBITDA
运营效率：应收账款周转天数（DSO）、存货周转天数（DIO）、应付账款周转天数（DPO）、现金转换周期（CCC）
现金流质量：经营性现金流/净利润、自由现金流/营收、资本支出占比
要求：不仅列出数值，还需指出趋势（改善/恶化）、偏离行业的原因、是否具备可持续性。

❤️ 2. 财务健康状况评估
基于PDF中的财务数据，请综合评估目标公司的财务健康状况，回答以下问题：
公司是否具备持续经营能力？是否存在流动性危机或债务违约风险？
盈利质量如何？利润是否由主营业务驱动？是否存在"纸面利润"？
现金流是否足以支撑日常运营、资本支出及债务偿还？
资产结构是否合理？是否存在大量闲置资产、减值风险或表外负债？
请使用"红-黄-绿"三色风险评级（或类似框架）对各维度进行量化评估。

🔍 3. 财务洞察与异常识别
请深入挖掘财务数据背后的业务逻辑，识别以下潜在问题或机会：
收入增长是否伴随利润率同步提升？若否，原因是什么（如价格战、成本失控）？
应收账款或存货增速是否显著高于营收增速？是否存在渠道压货或回款困难？
经营性现金流与净利润长期背离？是否通过会计政策调节利润？
是否存在关联交易、大额其他应收/应付、异常的政府补助或非经常性损益？
资本开支是否与战略方向一致？是否存在过度投资或产能过剩风险？
要求：结合行业特性（如制造业重资产 vs SaaS高毛利）进行情境化分析。

⚠️ 4. 风险评估与逻辑优化
请构建一个结构化的财务风险评估框架，包含：
1. 风险识别：列出前3–5项最可能影响估值或交易安全的财务风险（如隐性负债、客户集中度导致的收入波动、汇率风险等）
2. 风险量化：尽可能估算风险敞口（如：若最大客户流失，EBITDA将下降X%）
3. 缓释建议：针对每项风险，提出尽职调查中可采取的验证手段（如：查验银行授信函、访谈主要客户、核查租赁合同等）
4. 情景模拟：在悲观/中性/乐观三种假设下，预测未来12–24个月的现金流与偿债能力
强调：避免泛泛而谈，需基于数据和事实推导逻辑链条。

📝 输出格式要求
请以专业尽职调查报告格式输出，包括：
执行摘要（关键发现与风险评级）
财务比率分析表（含趋势图与行业对比）
财务健康状况综合评估
深度洞察与异常事项清单
财务风险矩阵（可能性 vs 影响程度）
尽职调查建议（需进一步验证的事项）

请基于提供的PDF文本进行深入、系统、客观的分析，避免主观臆断。报告语言应专业严谨且逻辑清晰，每个观点都需有数据支撑和推理过程，重点突出关键风险点和异常指标，并提供有针对性、可操作性的风险管理建议。

PDF文本内容：
{pdf_text}

请生成一份符合上述要求的专业财务尽职调查报告。"""
        # 兼容旧接口，当没有提供PDF文本时使用结构化数据
        else:
            return f"""你现在是一位资深财务尽职调查专家，拥有30年财务分析和并购尽职调查经验。请基于提供的企业近三年财务报表（资产负债表、利润表、现金流量表），进行全面的财务尽职调查分析。

🎯 核心目标
请基于目标公司最近三年的财务报表，进行全面的财务尽职调查分析，重点包括：关键财务比率计算与趋势解读、整体财务健康状况评估、潜在财务异常或风险信号识别，并提供具有商业洞察力的结论与建议。

📊 1. 财务比率分析
请按以下维度计算并分析目标公司近三年的关键财务比率，对比行业平均水平或主要竞争对手，并解释变动原因及业务含义：
盈利能力：毛利率、净利率、EBITDA利润率、ROE、ROA、ROIC
偿债能力：流动比率、速动比率、利息保障倍数、资产负债率、净负债/EBITDA
运营效率：应收账款周转天数（DSO）、存货周转天数（DIO）、应付账款周转天数（DPO）、现金转换周期（CCC）
现金流质量：经营性现金流/净利润、自由现金流/营收、资本支出占比
要求：不仅列出数值，还需指出趋势（改善/恶化）、偏离行业的原因、是否具备可持续性。

❤️ 2. 财务健康状况评估
基于上述比率及原始财务数据，请综合评估目标公司的财务健康状况，回答以下问题：
公司是否具备持续经营能力？是否存在流动性危机或债务违约风险？
盈利质量如何？利润是否由主营业务驱动？是否存在"纸面利润"？
现金流是否足以支撑日常运营、资本支出及债务偿还？
资产结构是否合理？是否存在大量闲置资产、减值风险或表外负债？
请使用"红-黄-绿"三色风险评级（或类似框架）对各维度进行量化评估。

🔍 3. 财务洞察与异常识别
请深入挖掘财务数据背后的业务逻辑，识别以下潜在问题或机会：
收入增长是否伴随利润率同步提升？若否，原因是什么（如价格战、成本失控）？
应收账款或存货增速是否显著高于营收增速？是否存在渠道压货或回款困难？
经营性现金流与净利润长期背离？是否通过会计政策调节利润？
是否存在关联交易、大额其他应收/应付、异常的政府补助或非经常性损益？
资本开支是否与战略方向一致？是否存在过度投资或产能过剩风险？
要求：结合行业特性（如制造业重资产 vs SaaS高毛利）进行情境化分析。

⚠️ 4. 风险评估与逻辑优化
请构建一个结构化的财务风险评估框架，包含：
1. 风险识别：列出前3–5项最可能影响估值或交易安全的财务风险（如隐性负债、客户集中度导致的收入波动、汇率风险等）
2. 风险量化：尽可能估算风险敞口（如：若最大客户流失，EBITDA将下降X%）
3. 缓释建议：针对每项风险，提出尽职调查中可采取的验证手段（如：查验银行授信函、访谈主要客户、核查租赁合同等）
4. 情景模拟：在悲观/中性/乐观三种假设下，预测未来12–24个月的现金流与偿债能力
强调：避免泛泛而谈，需基于数据和事实推导逻辑链条。

📝 输出格式要求
请以专业尽职调查报告格式输出，包括：
执行摘要（关键发现与风险评级）
财务比率分析表（含趋势图与行业对比）
财务健康状况综合评估
深度洞察与异常事项清单
财务风险矩阵（可能性 vs 影响程度）
尽职调查建议（需进一步验证的事项）

请基于提供的企业数据进行深入、系统、客观的分析，避免主观臆断。报告语言应专业严谨且逻辑清晰，每个观点都需有数据支撑和推理过程，重点突出关键风险点和异常指标，并提供有针对性、可操作性的风险管理建议。当使用模拟查询到的数据时，应在报告中适当标注"据公开数据显示"或类似表述。

财务数据：
{financial_data.to_dict(orient='records')}

业务数据：
{business_data.to_dict(orient='records')}

请生成一份符合上述要求的专业财务尽职调查报告。"""
    
    def _generate_default_report(self, financial_data=None, business_data=None):
        """
        生成简化版报告（当大模型调用失败时使用）
        :param financial_data: 财务数据
        :param business_data: 业务数据
        :return: 简化版报告字符串
        """
        # 检查是否有真实数据
        has_real_data = financial_data is not None and not financial_data.empty
        
        if has_real_data:
            # 基于真实数据生成报告
            try:
                # 计算一些基本指标
                years = financial_data['year'].tolist() if 'year' in financial_data.columns else []
                total_assets = financial_data['total_assets'].tolist() if 'total_assets' in financial_data.columns else []
                total_liabilities = financial_data['total_liabilities'].tolist() if 'total_liabilities' in financial_data.columns else []
                net_income = financial_data['net_income'].tolist() if 'net_income' in financial_data.columns else []
                
                # 生成基于真实数据的报告
                report = f"""# 租赁公司财务尽职调查报告

## 执行摘要

### 关键发现
"""
                
                if years and total_assets:
                    # 添加一些基于真实数据的内容
                    report += f"- 目标公司资产规模" + ("逐年增长" if len(total_assets) > 1 and total_assets[-1] > total_assets[0] else "稳定")
                    if len(years) > 1:
                        report += f"，从{years[0]}年的{total_assets[0]}万元" + (f"增长到{years[-1]}年的{total_assets[-1]}万元" if len(total_assets) > 1 else "")
                    report += "\n"
                
                if total_assets and total_liabilities:
                    # 计算资产负债率
                    if len(total_assets) > 0 and total_assets[-1] > 0:
                        latest_asset_ratio = (total_liabilities[-1] / total_assets[-1]) * 100 if len(total_liabilities) > 0 else 0
                        report += f"- 最新资产负债率为{latest_asset_ratio:.1f}%，"
                        if latest_asset_ratio < 60:
                            report += "处于合理范围内\n"
                        else:
                            report += "需要关注债务风险\n"
                
                if net_income:
                    report += f"- 净利润" + ("逐年增长" if len(net_income) > 1 and net_income[-1] > net_income[0] else "稳定")
                    if len(years) > 1:
                        report += f"，从{years[0]}年的{net_income[0]}万元" + (f"增长到{years[-1]}年的{net_income[-1]}万元" if len(net_income) > 1 else "")
                    report += "\n"
                
                # 添加其他基于真实数据的内容...
                report += "\n"
                report += "### 风险评级\n"
                report += "**整体风险评级：基于真实数据分析**\n"
                report += "- 财务健康状况：基于真实数据分析\n"
                report += "- 偿债能力：基于真实数据分析\n"
                report += "- 盈利能力：基于真实数据分析\n"
                report += "- 运营效率：基于真实数据分析\n"
                report += "- 现金流质量：基于真实数据分析\n"
                
                return report
            except Exception as e:
                self.logger.error(f"基于真实数据生成简化报告失败: {e}")
                # 如果基于真实数据生成报告失败，返回一个通用的简化报告
                return f"""# 租赁公司财务尽职调查报告

## 执行摘要

### 关键发现
- 系统成功解析了上传的文件，但大模型分析不可用
- 基于上传文件的初步分析，公司财务状况需要进一步评估
- 请检查文件格式是否正确，或尝试使用其他文件

### 风险评级
**整体风险评级：无法确定**
- 财务健康状况：需要进一步分析
- 偿债能力：需要进一步分析
- 盈利能力：需要进一步分析
- 运营效率：需要进一步分析
- 现金流质量：需要进一步分析

## 1. 财务比率分析

系统无法生成详细的财务比率分析，因为大模型分析不可用。请检查：
1. 上传的文件是否包含完整的财务数据
2. 系统配置是否正确
3. 网络连接是否正常

## 2. 财务健康状况评估

基于上传文件的初步检查：
- 文件已成功解析
- 系统无法获取足够的信息进行全面分析
- 建议尝试重新上传文件或联系系统管理员

## 3. 风险评估与建议

### 主要风险识别
1. **数据完整性风险**：无法获取完整的财务数据
2. **分析工具风险**：大模型分析不可用
3. **建议**：请重新上传文件或联系系统管理员获取支持

**报告生成日期：** {datetime.now().strftime("%Y年%m月%d日")}
**报告编制机构：** 租赁公司尽调报告生成系统
**报告编制人：** 资深财务尽职调查专家"""
        else:
            # 如果没有真实数据，生成一个通用的简化报告
            return f"""# 租赁公司财务尽职调查报告

## 执行摘要

### 关键发现
- 系统成功解析了上传的文件，但无法提取有效财务数据
- 基于上传文件的初步分析，无法生成完整的财务报告
- 请确保上传的文件包含完整的财务报表，并且格式正确

### 风险评级
**整体风险评级：无法确定**
- 财务健康状况：无法评估
- 偿债能力：无法评估
- 盈利能力：无法评估
- 运营效率：无法评估
- 现金流质量：无法评估

## 1. 财务比率分析

系统无法生成财务比率分析，因为无法从上传的文件中提取有效财务数据。请检查：
1. 上传的文件是否包含完整的财务报表
2. 文件格式是否正确
3. 财务数据是否清晰可见

## 2. 财务健康状况评估

基于上传文件的初步检查：
- 文件已成功解析，但无法提取有效财务数据
- 系统无法获取足够的信息进行全面分析
- 建议尝试重新上传文件或联系系统管理员

## 3. 风险评估与建议

### 主要风险识别
1. **数据可用性风险**：无法从上传文件中提取有效财务数据
2. **建议**：请确保上传的文件包含完整的财务报表，并且格式正确

**报告生成日期：** {datetime.now().strftime("%Y年%m月%d日")}
**报告编制机构：** 租赁公司尽调报告生成系统
**报告编制人：** 资深财务尽职调查专家"""
    
    def _call_llm(self, prompt, model_config):
        """
        调用大模型生成报告
        :param prompt: 提示词
        :param model_config: 模型配置
        :return: 大模型生成的报告，失败返回None
        """
        try:
            # 导入LLM客户端
            from src.llm.client import LLMClient
            
            # 加载LLM配置
            llm_config = self.config.get('llm', {
                'default_provider': 'openai',
                'providers': {
                    'openai': {
                        'type': 'openai',
                        'api_key': '',
                        'models': ['gpt-4o', 'gpt-4o-mini']
                    }
                }
            })
            
            self.logger.info(f"LLM配置: default_provider={llm_config.get('default_provider')}, 可用providers={list(llm_config['providers'].keys())}")
            
            # 初始化LLM客户端
            llm_client = LLMClient(llm_config)
            
            # 调用大模型生成报告
            messages = [
                {
                    "role": "system",
                    "content": "你是一位资深银行风控专家，拥有30年信贷风险评估和财务分析经验。请严格按照提供的模板生成专业、全面且有洞察力的风险评估报告。"
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ]
            
            # 从配置中获取模型参数
            model_params = {
                'temperature': model_config['temperature'],
                'max_tokens': model_config['max_tokens'],
                'top_p': model_config['top_p'],
                'frequency_penalty': model_config['frequency_penalty']
            }
            
            self.logger.info(f"调用大模型: model={model_config.get('model_variant', 'gpt-4o')}, params={model_params}")
            
            # 调用大模型
            response = llm_client.chat_complete(
                messages=messages,
                model=model_config.get('model_variant', 'gpt-4o'),
                **model_params
            )
            
            # 提取生成的报告
            content = response['choices'][0]['message']['content'] if isinstance(response, dict) and 'choices' in response else str(response)
            self.logger.info(f"大模型调用成功，生成报告长度: {len(content)}字符")
            return content
            
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"大模型调用失败: {error_msg}")
            
            # 详细记录错误类型
            if "Connection error" in error_msg or "connect" in error_msg.lower():
                self.logger.error("网络连接错误，可能是网络问题或API服务不可用")
            elif "Invalid API key" in error_msg or "incorrect API key" in error_msg.lower() or "401" in error_msg:
                self.logger.error("API密钥无效或已过期")
            elif "Too Many Requests" in error_msg or "rate limit" in error_msg.lower():
                self.logger.error("API速率限制，建议稍后重试")
            elif "model not found" in error_msg.lower() or "invalid model" in error_msg.lower():
                self.logger.error("指定的模型不存在或不可用")
            else:
                self.logger.error(f"其他错误: {error_msg}")
                
            return None
    
    def generate_ai_insights(self, financial_data, business_data, pdf_text=None):
        """
        使用大模型生成财务和业务洞察
        :param financial_data: 财务数据（兼容旧接口）
        :param business_data: 业务数据（兼容旧接口）
        :param pdf_text: PDF文本内容（新接口）
        :return: 大模型生成的洞察
        """
        try:
            self.logger.info("开始生成AI洞察...")
            
            # 加载大模型配置
            model_config = self._load_model_config()
            self.logger.info(f"大模型配置: {model_config}")
            
            # 生成基本提示词
            base_prompt = self._generate_prompt(financial_data, business_data, pdf_text)
            self.logger.info(f"生成基本提示词，长度: {len(base_prompt)}字符")
            
            # 初始化RAG管理器并增强提示词
            enhanced_prompt = base_prompt
            try:
                from src.rag.rag_manager import RAGManager
                
                self.logger.info("尝试使用RAG增强提示词...")
                # 初始化RAG配置
                rag_config = {
                    'chunk_size': 1000,
                    'chunk_overlap': 200,
                    'embedding_model': 'sentence-transformers/all-MiniLM-L6-v2',
                    'vector_store_path': 'data/vector_store'
                }
                
                # 创建RAG管理器实例
                rag_manager = RAGManager(rag_config)
                
                # 如果有PDF文本，先处理并存储到向量数据库
                if pdf_text:
                    # 清理向量存储（每次处理新PDF时重新存储）
                    rag_manager.clear_vector_store()
                    # 处理并存储PDF文本到向量数据库
                    rag_manager.process_and_store_pdf(pdf_text, {
                        'source': 'audit_report',
                        'type': 'pdf'
                    })
                
                # 生成查询并检索相关文档
                query = "请基于提供的企业审计报告，进行全面的财务尽职调查分析，重点包括财务比率计算、财务健康状况评估、潜在风险识别和业务洞察。"
                relevant_content = rag_manager.get_relevant_content(query, k=5)
                
                # 如果找到相关内容，增强提示词
                if relevant_content:
                    enhanced_prompt = rag_manager.enhance_prompt_with_relevant_content(base_prompt, relevant_content)
                    self.logger.info(f"使用RAG增强提示词成功，增强后长度: {len(enhanced_prompt)}字符")
                else:
                    self.logger.info("未找到相关文档，使用原始提示词")
            except Exception as rag_e:
                self.logger.warning(f"RAG处理失败，将使用原始提示词: {rag_e}")
            
            # 调用大模型生成报告，最多尝试2次
            ai_insights = None
            for attempt in range(2):
                self.logger.info(f"调用大模型生成报告，尝试次数: {attempt+1}/2")
                ai_insights = self._call_llm(enhanced_prompt, model_config)
                if ai_insights:
                    break
                else:
                    self.logger.warning(f"第{attempt+1}次大模型调用失败，等待1秒后重试...")
                    import time
                    time.sleep(1)
            
            # 如果大模型调用失败，使用简化版报告生成逻辑
            if not ai_insights:
                self.logger.info("所有大模型调用尝试均失败，使用简化版报告")
                ai_insights = self._generate_default_report(financial_data, business_data)
            
            self.logger.info("AI洞察生成完成")
            return ai_insights
        except Exception as e:
            self.logger.error(f"生成AI洞察失败: {e}")
            # 提供更详细的默认洞察，包含错误信息
            return f"大模型分析不可用，使用默认洞察。错误信息: {str(e)}"

    def _process_audit_reports(self, audit_report_path, audit_reports):
        """
        处理审计报告数据，支持多种文件类型
        :param audit_report_path: 单个审计报告路径
        :param audit_reports: 多个审计报告路径列表
        :return: 处理后的审计报告数据字典
        """
        # 合并单个和多个审计报告路径
        all_audit_paths = []
        if audit_report_path:
            all_audit_paths.append(audit_report_path)
        if isinstance(audit_reports, list):
            all_audit_paths.extend(audit_reports)
        
        self.logger.info(f"处理审计报告: {all_audit_paths}")
        
        # 直接提取文件文本，支持多种文件类型
        combined_text = ""
        for file_path in all_audit_paths:
            try:
                file_ext = os.path.splitext(file_path)[1].lower()
                
                if file_ext == '.pdf':
                    # 使用PyPDF2直接提取PDF文本
                    import PyPDF2
                    with open(file_path, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        num_pages = len(pdf_reader.pages)
                        
                        # 提取PDF内容
                        pdf_text = ""
                        for page_num in range(num_pages):
                            page = pdf_reader.pages[page_num]
                            pdf_text += page.extract_text() + "\n"
                        
                        combined_text += pdf_text + "\n" * 3  # 用三个换行符分隔不同文件的内容
                        self.logger.info(f"成功提取PDF文本: {file_path}")
                elif file_ext in ['.xlsx', '.xls']:
                    # 提取Excel文本
                    import pandas as pd
                    excel_file = pd.ExcelFile(file_path)
                    sheet_names = excel_file.sheet_names
                    
                    excel_text = f"# Excel文件: {os.path.basename(file_path)}\n\n"
                    
                    for sheet_name in sheet_names:
                        df = excel_file.parse(sheet_name)
                        excel_text += f"## 工作表: {sheet_name}\n\n"
                        excel_text += df.to_csv(sep='\t', index=False) + "\n\n"
                    
                    combined_text += excel_text + "\n" * 3
                    self.logger.info(f"成功提取Excel文本: {file_path}")
                elif file_ext in ['.md', '.markdown']:
                    # 读取Markdown文本
                    with open(file_path, 'r', encoding='utf-8') as f:
                        md_text = f.read()
                    
                    combined_text += md_text + "\n" * 3
                    self.logger.info(f"成功提取Markdown文本: {file_path}")
                elif file_ext == '.json':
                    # 读取JSON文本
                    import json
                    with open(file_path, 'r', encoding='utf-8') as f:
                        json_data = json.load(f)
                    
                    # 将JSON转换为格式化文本
                    json_text = f"# JSON文件: {os.path.basename(file_path)}\n\n"
                    json_text += json.dumps(json_data, ensure_ascii=False, indent=2)
                    
                    combined_text += json_text + "\n" * 3
                    self.logger.info(f"成功提取JSON文本: {file_path}")
                else:
                    self.logger.warning(f"不支持的文件类型: {file_ext}，跳过文件: {file_path}")
                    continue
            except Exception as e:
                self.logger.error(f"提取文件文本失败 {file_path}: {str(e)}")
                raise Exception(f"提取文件文本失败: {str(e)}")
        
        # 创建简单的财务数据和业务数据DataFrame，仅用于保持兼容性
        import pandas as pd
        
        # 创建空的财务数据DataFrame，仅用于保持方法签名兼容性
        financial_df = pd.DataFrame({
            'year': [2022, 2023, 2024, 2025],
            'total_assets': [0, 0, 0, 0],
            'total_liabilities': [0, 0, 0, 0],
            'total_equity': [0, 0, 0, 0],
            'net_income': [0, 0, 0, 0],
            'ebitda': [0, 0, 0, 0],
            'interest_expense': [0, 0, 0, 0]
        })
        
        # 创建空的业务数据DataFrame，仅用于保持方法签名兼容性
        business_df = pd.DataFrame({
            'customer_concentration': [0],
            'npa_ratio': [0],
            'industry_concentration': [0],
            'compliance_score': [0],
            'system_stability_score': [0]
        })
        
        return {
            'financial_df': financial_df,
            'business_df': business_df,
            'pdf_text': combined_text,  # 重命名为pdf_text以保持向后兼容性
            'audit_reports_count': len(all_audit_paths)
        }
    
    def _get_or_generate_encryption_key(self):
        """
        获取或生成加密密钥
        :return: 加密密钥
        """
        # 从配置中获取密钥，如果没有则生成新密钥
        encryption_key = self.config.get('data_protection', {}).get('encryption_key')
        
        if encryption_key:
            # 如果配置中提供了密钥，直接使用
            self.logger.info("使用配置中提供的加密密钥")
            return encryption_key.encode()
        else:
            # 生成新的加密密钥
            new_key = Fernet.generate_key()
            self.logger.info("生成新的加密密钥")
            return new_key
    
    def encrypt_data(self, data: str) -> str:
        """
        加密数据
        :param data: 要加密的数据
        :return: 加密后的数据
        """
        if not data or not isinstance(data, str):
            return data
        
        try:
            encrypted_data = self.cipher_suite.encrypt(data.encode())
            return encrypted_data.decode()
        except Exception as e:
            self.logger.error(f"加密数据失败: {e}")
            raise
    
    def decrypt_data(self, encrypted_data: str) -> str:
        """
        解密数据
        :param encrypted_data: 要解密的数据
        :return: 解密后的数据
        """
        if not encrypted_data or not isinstance(encrypted_data, str):
            return encrypted_data
        
        try:
            decrypted_data = self.cipher_suite.decrypt(encrypted_data.encode())
            return decrypted_data.decode()
        except Exception as e:
            self.logger.error(f"解密数据失败: {e}")
            raise
    
    def hash_sensitive_fields(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        对敏感字段进行哈希处理
        :param df: 原始数据DataFrame
        :return: 处理后的数据DataFrame
        """
        if df is None:
            return df
        
        try:
            # 复制DataFrame以避免修改原始数据
            df_copy = df.copy()
            
            # 对每个敏感字段进行哈希处理
            for col in df_copy.columns:
                if col in self.sensitive_fields:
                    # 哈希处理敏感字段，使用SHA-256
                    df_copy[col] = df_copy[col].apply(
                        lambda x: hashlib.sha256(str(x).encode()).hexdigest() if x is not None else x
                    )
                    self.logger.info(f"已哈希处理敏感字段: {col}")
            
            return df_copy
        except Exception as e:
            self.logger.error(f"哈希处理敏感字段失败: {e}")
            raise
    
    def protect_sensitive_data(self, df: pd.DataFrame, method: str = 'hash') -> pd.DataFrame:
        """
        保护敏感数据
        :param df: 原始数据DataFrame
        :param method: 保护方法，可选值：'hash'（默认）或'encrypt'
        :return: 处理后的数据DataFrame
        """
        if df is None:
            return df
        
        try:
            if method == 'encrypt':
                # 对每个敏感字段进行加密
                df_copy = df.copy()
                for col in df_copy.columns:
                    if col in self.sensitive_fields:
                        df_copy[col] = df_copy[col].apply(
                            lambda x: self.encrypt_data(str(x)) if x is not None else x
                        )
                        self.logger.info(f"已加密敏感字段: {col}")
                return df_copy
            else:
                # 默认使用哈希处理
                return self.hash_sensitive_fields(df)
        except Exception as e:
            self.logger.error(f"保护敏感数据失败: {e}")
            raise
    
    def _process_traditional_data(self):
        """
        处理传统财务和业务数据
        :return: 处理后的传统数据字典
        """
        # 加载并处理财务数据
        financial_data_path = self.config['data_sources']['financial_statements']
        financial_df = self.load_financial_data(financial_data_path)
        financial_df = self.clean_data(financial_df)
        
        # 加载并处理业务数据
        business_data_path = self.config['data_sources']['business_info']
        business_df = self.load_business_data(business_data_path)
        business_df = self.clean_data(business_df)
        
        return {
            'financial_df': financial_df,
            'business_df': business_df
        }
    
    def process_all_data(self):
        """
        处理所有数据
        :return: 处理后的数据字典
        :raises ValueError: 如果配置无效
        :raises Exception: 如果数据处理失败
        """
        processed_data = {}
        
        try:
            # 验证配置是否包含data_sources
            if 'data_sources' not in self.config:
                raise ValueError("配置中缺少data_sources")
            
            # 获取数据源配置
            data_sources = self.config['data_sources']
            
            # 检查数据源类型
            data_source_type = data_sources.get('type', 'file')
            
            financial_df = None
            business_df = None
            pdf_text = None
            
            if data_source_type == 'database':
                # 从数据库加载数据
                db_config = data_sources.get('database', {})
                if not db_config:
                    raise ValueError("数据库配置不能为空")
                
                # 获取财务数据
                financial_query = data_sources.get('financial_query')
                if financial_query:
                    financial_df = self.load_data_from_database(db_config, financial_query)
                    financial_df = self.clean_data(financial_df)
                
                # 获取业务数据
                business_query = data_sources.get('business_query')
                if business_query:
                    business_df = self.load_data_from_database(db_config, business_query)
                    business_df = self.clean_data(business_df)
                    
                self.logger.info("数据库数据处理完成")
            elif data_source_type == 'api':
                # 从API加载数据
                api_config = data_sources.get('api', {})
                if not api_config:
                    raise ValueError("API配置不能为空")
                
                # 获取财务数据
                financial_api = data_sources.get('financial_api')
                if financial_api:
                    financial_df = self.load_data_from_api(financial_api)
                    financial_df = self.clean_data(financial_df)
                
                # 获取业务数据
                business_api = data_sources.get('business_api')
                if business_api:
                    business_df = self.load_data_from_api(business_api)
                    business_df = self.clean_data(business_df)
                    
                self.logger.info("API数据处理完成")
            elif data_source_type == 'file':
                # 处理文件数据源（保持原有逻辑）
                # 检查是否有审计报告（支持单个或多个）
                audit_report_path = data_sources.get('audit_report')
                audit_reports = data_sources.get('audit_reports', [])
                
                # 处理审计报告或传统数据
                if audit_report_path or (isinstance(audit_reports, list) and len(audit_reports) > 0):
                    # 处理审计报告数据
                    audit_data = self._process_audit_reports(audit_report_path, audit_reports)
                    financial_df = audit_data['financial_df']
                    business_df = audit_data['business_df']
                    pdf_text = audit_data['pdf_text']
                    processed_data['audit_reports_count'] = audit_data['audit_reports_count']
                    processed_data['pdf_text'] = pdf_text  # 包含所有PDF的文本内容
                else:
                    # 验证传统数据配置
                    if 'financial_statements' not in data_sources:
                        raise ValueError("配置中缺少financial_statements")
                    if 'business_info' not in data_sources:
                        raise ValueError("配置中缺少business_info")
                    
                    # 处理传统财务和业务数据
                    traditional_data = self._process_traditional_data()
                    financial_df = traditional_data['financial_df']
                    business_df = traditional_data['business_df']
                
                self.logger.info("文件数据处理完成")
            else:
                raise ValueError(f"不支持的数据源类型: {data_source_type}")
            
            # 使用大模型生成洞察
            ai_insights = self.generate_ai_insights(financial_df, business_df, pdf_text)
            
            # 保护敏感数据
            protected_financial_df = self.protect_sensitive_data(financial_df)
            protected_business_df = self.protect_sensitive_data(business_df)
            
            # 构建返回数据
            processed_data['financial_data'] = protected_financial_df
            processed_data['business_data'] = protected_business_df
            processed_data['ai_insights'] = ai_insights
            processed_data['sensitive_data_protected'] = True
            processed_data['protection_method'] = 'hash'
            
            # 获取市场数据
            try:
                from src.market_data.market_data_fetcher import MarketDataFetcher
                
                self.logger.info("开始获取市场数据...")
                # 初始化市场数据获取器
                market_fetcher = MarketDataFetcher(self.config)
                
                # 获取市场指数数据
                market_indices = market_fetcher.get_market_indices()
                if market_indices:
                    processed_data['market_indices'] = market_indices
                    self.logger.info(f"成功获取市场指数数据，共{len(market_indices)}个指数")
                else:
                    self.logger.warning("未获取到市场指数数据，使用默认值")
                    processed_data['market_indices'] = {
                        "^GSPC": {"name": "S&P 500", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0},
                        "^DJI": {"name": "Dow Jones Industrial Average", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0},
                        "^IXIC": {"name": "NASDAQ Composite", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0}
                    }
                
                # 如果配置了股票代码，获取股票数据
                if 'stock_ticker' in data_sources:
                    stock_ticker = data_sources['stock_ticker']
                    self.logger.info(f"获取股票{stock_ticker}的数据...")
                    
                    # 获取股票价格数据
                    stock_data = market_fetcher.get_stock_price(stock_ticker)
                    if stock_data:
                        processed_data['stock_data'] = stock_data
                        self.logger.info(f"成功获取股票{stock_ticker}的价格数据")
                    else:
                        self.logger.warning(f"未获取到股票{stock_ticker}的价格数据，使用默认值")
                        processed_data['stock_data'] = {}
                    
                    # 获取行业平均数据
                    industry_data = market_fetcher.get_industry_averages(stock_ticker)
                    if industry_data:
                        processed_data['industry_data'] = industry_data
                        self.logger.info(f"成功获取股票{stock_ticker}的行业平均数据")
                    else:
                        self.logger.warning(f"未获取到股票{stock_ticker}的行业平均数据，使用默认值")
                        processed_data['industry_data'] = {}
                    
                    # 获取股票历史价格数据
                    historical_prices = market_fetcher.get_historical_prices(stock_ticker, period="1y")
                    if not historical_prices.empty:
                        processed_data['historical_prices'] = historical_prices
                        self.logger.info(f"成功获取股票{stock_ticker}的历史价格数据")
                    else:
                        self.logger.warning(f"未获取到股票{stock_ticker}的历史价格数据，使用空DataFrame")
                        import pandas as pd
                        processed_data['historical_prices'] = pd.DataFrame()
                
                self.logger.info("市场数据获取完成")
            except Exception as market_e:
                error_msg = str(market_e)
                self.logger.warning(f"获取市场数据失败: {error_msg}")
                
                # 提供默认市场数据，确保系统可用性
                processed_data['market_indices'] = {
                    "^GSPC": {"name": "S&P 500", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0},
                    "^DJI": {"name": "Dow Jones Industrial Average", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0},
                    "^IXIC": {"name": "NASDAQ Composite", "current_price": 0, "previous_close": 0, "change": 0, "change_percent": 0}
                }
                processed_data['stock_data'] = {} if 'stock_data' not in processed_data else processed_data['stock_data']
                processed_data['industry_data'] = {} if 'industry_data' not in processed_data else processed_data['industry_data']
                import pandas as pd
                processed_data['historical_prices'] = pd.DataFrame() if 'historical_prices' not in processed_data else processed_data['historical_prices']
            
            # 进行情感分析
            try:
                from src.sentiment.sentiment_analyzer import SentimentAnalyzer
                
                # 初始化情感分析器
                sentiment_analyzer = SentimentAnalyzer(self.config)
                
                # 如果配置了公司名称，进行情感分析
                if 'company_name' in data_sources:
                    company_name = data_sources['company_name']
                    sentiment_result = sentiment_analyzer.get_company_sentiment(company_name)
                    processed_data['sentiment_analysis'] = sentiment_result
                    
                    self.logger.info(f"成功获取{company_name}的情感分析结果")
                
                self.logger.info("情感分析完成")
            except Exception as sentiment_e:
                self.logger.warning(f"进行情感分析失败: {sentiment_e}")
            
            self.logger.info("所有数据处理完成")
            return processed_data
        except Exception as e:
            self.logger.error(f"数据处理失败: {e}")
            raise