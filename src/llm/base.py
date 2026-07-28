from abc import ABC, abstractmethod
from typing import AsyncIterator, Dict, List, Optional


class BaseLLMClient(ABC):
    @abstractmethod
    async def chat(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> Dict:
        """返回 {'role':'assistant','content': str, 'tool_calls': list|None}"""
        ...

    @abstractmethod
    async def stream(self, messages: List[Dict], tools: Optional[List[Dict]] = None) -> AsyncIterator[Dict]:
        """逐个 yield {'type':'token','content': str} 或 {'type':'tool_call', ...}"""
        ...
