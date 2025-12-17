#!/usr/bin/env python3
# 简单测试配置加载

from src.utils.config_loader import ConfigLoader
import os

# 确保没有设置环境变量
if 'LLM_DEFAULT_PROVIDER' in os.environ:
    del os.environ['LLM_DEFAULT_PROVIDER']

# 加载配置
config = ConfigLoader.load_config('config.yaml')

# 打印LLM配置
print("=== 简单配置测试 ===")
llm_config = config.get('llm', {})
print(f"默认提供商: {llm_config.get('default_provider')}")
print(f"回退顺序: {llm_config.get('fallback_order')}")
print(f"可用提供商: {list(llm_config.get('providers', {}).keys())}")

# 检查是否存在deepseek配置
if 'deepseek' in llm_config.get('providers', {}):
    deepseek_config = llm_config['providers']['deepseek']
    print(f"\nDeepSeek 配置:")
    print(f"  类型: {deepseek_config.get('type')}")
    print(f"  基础URL: {deepseek_config.get('base_url')}")
    print(f"  模型列表: {deepseek_config.get('models')}")
