from openai import OpenAI, AsyncOpenAI
from ..client import BaseLLMClient, LLMResponse


class GenericOpenAIClient(BaseLLMClient):
    def __init__(self, base_url: str, api_key: str = "sk-xxx"):
        self.client = OpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=30.0  # 设置30秒超时
        )
        self.async_client = AsyncOpenAI(
            base_url=base_url,
            api_key=api_key,
            timeout=30.0  # 设置30秒超时
        )

    def chat_complete(self, messages, model, temperature: float = 0.7, max_tokens: int = 1024, stream: bool = False, **kwargs):
        resp = self.client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            **kwargs
        )
        
        if stream:
            return resp
        
        return LLMResponse(
            content=resp.choices[0].message.content,
            model=resp.model,
            usage=resp.usage.model_dump()
        )

    async def achat_complete(self, messages, model, temperature: float = 0.7, max_tokens: int = 1024, stream: bool = False, **kwargs):
        resp = await self.async_client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
            **kwargs
        )
        
        if stream:
            return resp
        
        return LLMResponse(
            content=resp.choices[0].message.content,
            model=resp.model,
            usage=resp.usage.model_dump()
        )