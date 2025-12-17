from abc import ABC, abstractmethod
from typing import List, Dict, Optional, AsyncGenerator


class Message:
    def __init__(self, role: str, content: str):
        self.role = role
        self.content = content


class LLMResponse:
    def __init__(self, content: str, model: str, usage: dict):
        self.content = content
        self.model = model
        self.usage = usage


class BaseLLMClient(ABC):
    @abstractmethod
    def chat_complete(
        self,
        messages: List[Dict[str, str]],
        model: str,
        temperature: float = 0.7,
        max_tokens: int = 1024,
        stream: bool = False,
        **kwargs
    ):
        pass

    @abstractmethod
    async def achat_complete(self, messages: List[Dict[str, str]], model: str, **kwargs):
        pass


class LLMClient:
    def __init__(self, config: dict):
        from .factory import create_llm_client
        import logging
        self.logger = logging.getLogger(__name__)
        self.clients = {}
        self.provider_order = config.get("fallback_order", ["openai", "openrouter", "grok"])
        self.providers = config["providers"]
        self.default_provider = config.get("default_provider", "openai")
        
        # 初始化所有客户端，增加容错机制
        for name, cfg in self.providers.items():
            try:
                self.clients[name] = create_llm_client(cfg)
                self.logger.info(f"成功初始化LLM客户端: {name}")
            except Exception as e:
                self.logger.warning(f"初始化LLM客户端{name}失败: {str(e)}")

    def chat_complete(self, messages, model, **kwargs):
        # 查找支持该模型的provider
        providers_to_try = []
        
        # 首先收集所有支持该模型的provider
        for provider in self.provider_order:
            if provider in self.clients:  # 只尝试已成功初始化的客户端
                provider_models = self.providers[provider].get("models", [])
                if model in provider_models or not provider_models:  # 如果provider没有指定模型列表，默认支持所有模型
                    providers_to_try.append(provider)
        
        # 如果没有找到支持该模型的provider，添加默认provider（如果可用）
        if not providers_to_try and self.default_provider in self.clients:
            providers_to_try.append(self.default_provider)
        
        # 尝试所有可用的provider，增加重试机制
        for provider in providers_to_try:
            # 每个provider最多重试2次
            for attempt in range(3):
                try:
                    self.logger.info(f"使用{provider}客户端调用模型{model}，尝试次数: {attempt+1}/3")
                    # 添加超时参数，避免长时间等待
                    kwargs_with_timeout = {**kwargs, "timeout": 30}
                    return self.clients[provider].chat_complete(messages, model, **kwargs_with_timeout)
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"{provider}调用失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是无法重试的错误
                    if "Invalid API key" in error_msg or "api_key" in error_msg.lower() or "401" in error_msg:
                        self.logger.error(f"{provider} API密钥错误，跳过后续重试")
                        break
                    
                    # 如果是最后一次尝试，继续下一个provider
                    if attempt == 2:
                        self.logger.warning(f"{provider}已重试3次，尝试下一个客户端...")
                    else:
                        # 等待一段时间后重试（指数退避）
                        import time
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
        
        # 如果所有provider都失败，抛出异常
        self.logger.error("所有LLM客户端调用失败")
        raise Exception("所有LLM服务提供商调用失败，请检查配置和网络连接")

    async def achat_complete(self, messages, model, **kwargs):
        # 查找支持该模型的provider
        providers_to_try = []
        
        # 首先收集所有支持该模型的provider
        for provider in self.provider_order:
            if provider in self.clients:  # 只尝试已成功初始化的客户端
                provider_models = self.providers[provider].get("models", [])
                if model in provider_models or not provider_models:  # 如果provider没有指定模型列表，默认支持所有模型
                    providers_to_try.append(provider)
        
        # 如果没有找到支持该模型的provider，添加默认provider（如果可用）
        if not providers_to_try and self.default_provider in self.clients:
            providers_to_try.append(self.default_provider)
        
        # 尝试所有可用的provider，增加重试机制
        for provider in providers_to_try:
            # 每个provider最多重试2次
            for attempt in range(3):
                try:
                    self.logger.info(f"使用{provider}客户端异步调用模型{model}，尝试次数: {attempt+1}/3")
                    # 添加超时参数，避免长时间等待
                    kwargs_with_timeout = {**kwargs, "timeout": 30}
                    return await self.clients[provider].achat_complete(messages, model, **kwargs_with_timeout)
                except Exception as e:
                    error_msg = str(e)
                    self.logger.warning(f"{provider}异步调用失败 (尝试 {attempt+1}/3): {error_msg}")
                    
                    # 检查是否是无法重试的错误
                    if "Invalid API key" in error_msg or "api_key" in error_msg.lower() or "401" in error_msg:
                        self.logger.error(f"{provider} API密钥错误，跳过后续重试")
                        break
                    
                    # 如果是最后一次尝试，继续下一个provider
                    if attempt == 2:
                        self.logger.warning(f"{provider}已重试3次，尝试下一个客户端...")
                    else:
                        # 等待一段时间后重试（指数退避）
                        import time
                        wait_time = 2 ** attempt  # 1s, 2s, 4s...
                        self.logger.info(f"等待 {wait_time} 秒后重试...")
                        time.sleep(wait_time)
        
        # 如果所有provider都失败，抛出异常
        self.logger.error("所有LLM客户端异步调用失败")
        raise Exception("所有LLM服务提供商异步调用失败，请检查配置和网络连接")

    def _get_models(self, provider: str) -> List[str]:
        # 从config中读取该provider支持的模型列表
        return self.providers[provider].get("models", [])