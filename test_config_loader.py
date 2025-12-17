"""
测试配置加载功能
"""

import logging
from src.utils.config_loader import ConfigLoader

# 设置日志级别
logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    try:
        # 加载配置
        config = ConfigLoader.load_config('config.yaml')
        
        # 打印LLM配置
        print("\n=== LLM配置 ===")
        llm_config = config.get('llm', {})
        print(f"默认提供商: {llm_config.get('default_provider')}")
        print(f"回退顺序: {llm_config.get('fallback_order')}")
        
        print("\n=== 提供商配置 ===")
        providers = llm_config.get('providers', {})
        for provider_name, provider_config in providers.items():
            print(f"\n{provider_name}:")
            print(f"  类型: {provider_config.get('type')}")
            print(f"  API密钥: {'已配置' if provider_config.get('api_key') else '未配置'}")
            print(f"  基础URL: {provider_config.get('base_url')}")
            print(f"  模型列表: {provider_config.get('models')}")
            if 'referer' in provider_config:
                print(f"  Referer: {provider_config.get('referer')}")
        
        print("\n配置加载成功！")
    except Exception as e:
        print(f"配置加载失败: {e}")
        import traceback
        traceback.print_exc()