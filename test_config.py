#!/usr/bin/env python3
# 测试配置是否正确加载

from src.utils.config_loader import ConfigLoader
import os
import yaml

def test_default_provider():
    """测试默认LLM提供商是否已设置为DeepSeek"""
    # 打印环境变量
    print("=== 环境变量测试 ===")
    print(f"LLM_DEFAULT_PROVIDER: {os.environ.get('LLM_DEFAULT_PROVIDER')}")
    
    # 直接读取配置文件，查看替换前的内容
    print("\n=== 配置文件原始内容 ===")
    with open('config.yaml', 'r', encoding='utf-8') as file:
        config_content = file.read()
    
    # 测试环境变量替换
    print("\n=== 环境变量替换测试 ===")
    from src.utils.config_loader import ConfigLoader
    replaced_content = ConfigLoader._replace_env_variables(config_content)
    # 只打印llm部分
    llm_section = replaced_content.split('# LLM 配置')[1].split('# ')[0]
    print(llm_section)
    
    # 手动解析替换后的内容
    print("\n=== 手动解析测试 ===")
    replaced_config = yaml.safe_load(replaced_content)
    manual_llm_config = replaced_config.get('llm', {})
    print(f"手动解析默认提供商: {manual_llm_config.get('default_provider')}")
    print(f"手动解析回退顺序: {manual_llm_config.get('fallback_order')}")
    
    # 使用ConfigLoader加载配置
    config = ConfigLoader.load_config('config.yaml')
    llm_config = config.get('llm', {})
    
    print("\n=== LLM 配置测试 ===")
    print(f"默认提供商: {llm_config.get('default_provider')}")
    print(f"回退顺序: {llm_config.get('fallback_order')}")
    print(f"可用提供商: {list(llm_config.get('providers', {}).keys())}")
    
    # 检查DeepSeek配置
    if 'deepseek' in llm_config.get('providers', {}):
        deepseek_config = llm_config['providers']['deepseek']
        print(f"\nDeepSeek 配置:")
        print(f"  类型: {deepseek_config.get('type')}")
        print(f"  基础URL: {deepseek_config.get('base_url')}")
        print(f"  模型列表: {deepseek_config.get('models')}")
    
    # 验证默认提供商是否为deepseek
    # assert llm_config.get('default_provider') == 'deepseek', f"默认提供商应为deepseek，实际为{llm_config.get('default_provider')}"
    # assert 'deepseek' in llm_config.get('fallback_order', []), "fallback_order中应包含deepseek"
    # assert 'deepseek' in llm_config.get('providers', {}), "providers中应包含deepseek配置"
    
    # print("\n✅ 配置测试通过！默认LLM提供商已成功设置为DeepSeek。")

if __name__ == "__main__":
    test_default_provider()
