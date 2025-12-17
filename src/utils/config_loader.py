"""
配置加载模块
负责加载和解析配置文件，支持从.env文件和环境变量加载配置
"""

import yaml
import logging
import os
import re
from typing import Dict, Any
from dotenv import load_dotenv


class ConfigLoader:
    @staticmethod
    def load_config(config_path: str = None) -> Dict[str, Any]:
        """
        加载配置文件，支持从.env文件和环境变量加载配置
        优先使用环境变量，其次使用配置文件
        :param config_path: 配置文件路径，若为None则自动查找
        :return: 配置字典
        """
        try:
            # 加载环境变量（从.env文件和系统环境变量）
            load_dotenv()
            
            # 如果没有提供配置文件路径，自动查找
            if config_path is None:
                config_path = ConfigLoader._find_config_file()
            
            # 加载基础配置文件
            with open(config_path, 'r', encoding='utf-8') as file:
                config_content = file.read()
            
            # 替换环境变量占位符
            config_content = ConfigLoader._replace_env_variables(config_content)
            
            # 解析YAML配置
            config = yaml.safe_load(config_content)
            
            # 验证配置
            ConfigLoader._validate_config(config)
            
            logging.info(f"配置文件加载成功: {config_path}")
            return config
        except FileNotFoundError:
            logging.error(f"配置文件未找到: {config_path}")
            # 如果是自动查找失败，尝试从环境变量构建配置
            if config_path is None:
                logging.info("尝试从环境变量构建配置...")
                return ConfigLoader._build_config_from_env()
            raise
        except yaml.YAMLError as e:
            logging.error(f"配置文件解析错误: {e}")
            raise
        except ValueError as e:
            logging.error(f"配置验证失败: {e}")
            raise
    
    @staticmethod
    def _find_config_file() -> str:
        """
        自动查找配置文件
        :return: 配置文件路径
        :raises FileNotFoundError: 如果找不到配置文件
        """
        # 可能的配置文件路径列表
        possible_paths = [
            'config.yaml',
            'config.yml',
            '../config.yaml',
            '../config.yml',
            './config/config.yaml',
            './config/config.yml'
        ]
        
        # 获取当前脚本所在目录
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.abspath(os.path.join(script_dir, '../../..'))
        
        # 扩展可能的路径列表，包括项目根目录
        project_paths = [
            os.path.join(project_root, 'config.yaml'),
            os.path.join(project_root, 'config.yml')
        ]
        possible_paths.extend(project_paths)
        
        # 检查每个可能的路径
        for path in possible_paths:
            if os.path.exists(path):
                logging.info(f"自动找到了配置文件: {path}")
                return path
        
        # 如果找不到，抛出异常
        raise FileNotFoundError(f"未找到配置文件，尝试了以下路径: {', '.join(possible_paths)}")
    
    @staticmethod
    def _build_config_from_env() -> Dict[str, Any]:
        """
        从环境变量构建完整配置
        :return: 完整配置字典
        """
        logging.info("从环境变量构建完整配置...")
        
        # 构建LLM配置
        llm_config = ConfigLoader._build_llm_config_from_env()
        
        # 构建基础配置
        config = {
            'llm': llm_config,
            'data_sources': {
                'audit_reports': '',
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
            }
        }
        
        return config
    
    @staticmethod
    def _build_llm_config_from_env() -> Dict[str, Any]:
        """
        从环境变量构建LLM配置
        支持以下模型提供商：openai, claude, grok, qwen, deepseek, zhipu, openrouter, 以及多个自定义模型
        :return: LLM配置字典
        """
        llm_config = {
            'default_provider': os.environ.get('LLM_DEFAULT_PROVIDER', 'deepseek'),
            'fallback_order': [
                os.environ.get('LLM_FALLBACK_1', 'deepseek'),
                os.environ.get('LLM_FALLBACK_2', 'openai'),
                os.environ.get('LLM_FALLBACK_3', 'openrouter')
            ],
            'providers': {}
        }
        
        # 支持的模型提供商列表
        providers = ['openai', 'claude', 'grok', 'qwen', 'deepseek', 'zhipu', 'openrouter']
        
        # 添加每个提供商的配置
        for provider in providers:
            provider_config = ConfigLoader._build_provider_config(provider)
            if provider_config:
                llm_config['providers'][provider] = provider_config
        
        # 添加自定义模型提供商
        custom_provider_idx = 1
        while True:
            provider = f'custom{custom_provider_idx}'
            provider_config = ConfigLoader._build_provider_config(provider)
            if provider_config:
                llm_config['providers'][provider] = provider_config
                custom_provider_idx += 1
            else:
                break
        
        return llm_config
    
    @staticmethod
    def _build_provider_config(provider: str) -> Dict[str, Any]:
        """
        从环境变量构建单个提供商的配置
        :param provider: 提供商名称
        :return: 提供商配置字典，如果没有配置则返回空字典
        """
        provider = provider.lower()
        config = {}
        
        # 构建环境变量前缀
        prefix = provider.upper()
        
        # 获取API密钥
        api_key = os.environ.get(f'{prefix}_API_KEY')
        if not api_key:
            # 如果没有API密钥，跳过此提供商（除了generic类型）
            if provider.startswith('custom'):
                # 自定义模型可能使用generic类型，不需要API密钥
                if os.environ.get(f'{prefix}_TYPE') == 'generic' and os.environ.get(f'{prefix}_BASE_URL'):
                    api_key = os.environ.get(f'{prefix}_API_KEY', '')
                else:
                    return {}
            else:
                return {}
        
        # 设置提供商类型
        if provider == 'openai':
            config['type'] = 'openai'
        elif provider == 'claude':
            config['type'] = 'openai'  # Claude使用OpenAI兼容API
        elif provider == 'grok':
            config['type'] = 'grok'
        elif provider == 'qwen':
            config['type'] = 'openai'  # 千问使用OpenAI兼容API
        elif provider == 'deepseek':
            config['type'] = 'openai'  # DeepSeek使用OpenAI兼容API
        elif provider == 'zhipu':
            config['type'] = 'openai'  # 智谱使用OpenAI兼容API
        elif provider == 'openrouter':
            config['type'] = 'openrouter'
        elif provider.startswith('custom'):
            config['type'] = os.environ.get(f'{prefix}_TYPE', 'generic')
        else:
            config['type'] = 'generic'
        
        # 设置基础URL
        base_url = os.environ.get(f'{prefix}_BASE_URL')
        if base_url:
            config['base_url'] = base_url
        
        # 设置API密钥
        config['api_key'] = api_key
        
        # 设置Referer（仅OpenRouter需要）
        if provider == 'openrouter':
            config['referer'] = os.environ.get(f'{prefix}_REFERER', 'leasing-due-diligence-system')
        
        # 设置模型列表
        models = []
        model_idx = 1
        while True:
            model = os.environ.get(f'{prefix}_MODEL_{model_idx}')
            if model:
                models.append(model)
                model_idx += 1
            else:
                break
        
        if models:
            config['models'] = models
        
        return config
    
    @staticmethod
    def _replace_env_variables(content: str) -> str:
        """
        替换配置文件中的环境变量占位符
        支持格式: ${VAR_NAME} 或 ${VAR_NAME:-default_value}
        
        :param content: 包含环境变量占位符的配置内容
        :return: 替换后的配置内容
        """
        # 正则表达式匹配环境变量占位符
        env_pattern = re.compile(r'\$\{([^}]+)\}')
        
        def replace_env_var(match):
            var_spec = match.group(1)
            if ':-' in var_spec:
                var_name, default_value = var_spec.split(':-', 1)
            else:
                var_name = var_spec
                default_value = ''
            
            return os.environ.get(var_name.strip(), default_value.strip())
        
        return env_pattern.sub(replace_env_var, content)
    
    @staticmethod
    def _validate_config(config: Dict[str, Any]):
        """
        验证配置的正确性
        :param config: 配置字典
        :raises ValueError: 如果配置无效
        """
        # 验证配置是否为字典
        if not isinstance(config, dict):
            raise ValueError("配置必须是字典类型")
        
        # 验证LLM配置
        if 'llm' in config:
            llm_config = config['llm']
            
            # 验证LLM配置是否为字典
            if not isinstance(llm_config, dict):
                raise ValueError("LLM配置必须是字典类型")
            
            # 验证默认提供商
            default_provider = llm_config.get('default_provider')
            if not default_provider:
                raise ValueError("LLM配置缺少默认提供商")
            if not isinstance(default_provider, str):
                raise ValueError("默认提供商必须是字符串类型")
            
            # 验证回退顺序
            fallback_order = llm_config.get('fallback_order', [])
            if not isinstance(fallback_order, list):
                raise ValueError("fallback_order必须是列表类型")
            
            # 验证提供商配置
            providers = llm_config.get('providers', {})
            if not providers:
                raise ValueError("LLM配置缺少提供商配置")
            if not isinstance(providers, dict):
                raise ValueError("providers配置必须是字典类型")
            
            # 验证默认提供商是否在提供商列表中
            if default_provider not in providers:
                raise ValueError(f"默认提供商 '{default_provider}' 不在提供商列表中")
            
            # 验证每个提供商的配置
            for provider_name, provider_config in providers.items():
                # 验证提供商配置是否为字典
                if not isinstance(provider_config, dict):
                    raise ValueError(f"提供商 '{provider_name}' 的配置必须是字典类型")
                
                # 验证提供商类型
                provider_type = provider_config.get('type')
                if not provider_type:
                    raise ValueError(f"提供商 '{provider_name}' 缺少类型配置")
                if not isinstance(provider_type, str):
                    raise ValueError(f"提供商 '{provider_name}' 的类型配置必须是字符串类型")
                
                # 验证模型列表
                models = provider_config.get('models', [])
                if not isinstance(models, list):
                    raise ValueError(f"提供商 '{provider_name}' 的模型配置必须是列表类型")
                if not models:
                    logging.warning(f"提供商 '{provider_name}' 缺少模型配置")
                else:
                    # 验证模型列表中的每个模型是否为字符串
                    for model in models:
                        if not isinstance(model, str):
                            raise ValueError(f"提供商 '{provider_name}' 的模型 '{model}' 必须是字符串类型")
                
                # 验证API密钥
                api_key = provider_config.get('api_key')
                if api_key and not isinstance(api_key, str):
                    raise ValueError(f"提供商 '{provider_name}' 的API密钥必须是字符串类型")
                
                # 验证base_url（如果提供）
                base_url = provider_config.get('base_url')
                if base_url:
                    if not isinstance(base_url, str):
                        raise ValueError(f"提供商 '{provider_name}' 的base_url必须是字符串类型")
                    if not ConfigLoader._is_valid_url(base_url):
                        raise ValueError(f"提供商 '{provider_name}' 的base_url '{base_url}' 格式无效")
                
                # 验证提供商特定配置
                if provider_type == 'openrouter':
                    # OpenRouter需要referer
                    referer = provider_config.get('referer')
                    if not referer:
                        raise ValueError(f"OpenRouter提供商 '{provider_name}' 缺少referer配置")
        
    @staticmethod
    def _is_valid_url(url: str) -> bool:
        """
        验证URL格式是否有效
        :param url: URL字符串
        :return: 格式是否有效
        """
        url_pattern = re.compile(r'^(https?|ftp)://[a-zA-Z0-9.-]+(:[0-9]+)?(/[^\s]*)?$')
        return bool(url_pattern.match(url))