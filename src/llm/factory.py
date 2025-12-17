from .adapters.openai import OpenAILLMClient
from .adapters.grok import GrokLLMClient
from .adapters.openrouter import OpenRouterClient
from .adapters.generic_openai import GenericOpenAIClient


def create_llm_client(provider_config: dict) -> "BaseLLMClient":
    """
    创建LLM客户端实例
    
    Args:
        provider_config: 提供商配置字典，包含type、api_key、base_url等字段
        
    Returns:
        BaseLLMClient: 具体的LLM客户端实例
        
    Raises:
        ValueError: 如果提供商类型不支持
    """
    provider_type = provider_config["type"]
    
    if provider_type == "openai":
        return OpenAILLMClient(
            api_key=provider_config["api_key"],
            base_url=provider_config.get("base_url")
        )
    elif provider_type == "grok":
        return GrokLLMClient(
            api_key=provider_config["api_key"]
        )
    elif provider_type == "openrouter":
        return OpenRouterClient(
            api_key=provider_config["api_key"],
            referer=provider_config.get("referer", "your-app.com")
        )
    elif provider_type == "generic":
        return GenericOpenAIClient(
            base_url=provider_config["base_url"],
            api_key=provider_config.get("api_key", "sk-xxx")
        )
    else:
        raise ValueError(f"Unsupported provider type: {provider_type}")