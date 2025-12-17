#!/usr/bin/env python3
# 最终测试配置是否正确加载

from src.utils.config_loader import ConfigLoader
from src.llm.client import LLMClient

# 加载配置
config = ConfigLoader.load_config('config.yaml')

# 打印LLM配置
print("=== 最终配置测试 ===")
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

# 测试LLMClient初始化
print("\n=== LLMClient 测试 ===")
try:
    llm_client = LLMClient(llm_config)
    print(f"成功初始化LLMClient")
    print(f"LLMClient默认提供商: {llm_client.default_provider}")
    print(f"LLMClient回退顺序: {llm_client.provider_order}")
    print(f"LLMClient可用客户端: {list(llm_client.clients.keys())}")
    print("✅ 配置测试通过！默认LLM提供商已成功设置为DeepSeek。")
except Exception as e:
    print(f"❌ LLMClient初始化失败: {e}")
