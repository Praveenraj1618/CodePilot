from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class LLMMessage:
    role: str
    content: str


@dataclass(frozen=True)
class LLMResponse:
    content: str
    model: str | None = None
    provider: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    latency_ms: int | None = None


class LLMProvider(ABC):
    """Provider-neutral contract for coding-capable language models.

    Concrete API adapters will implement this interface. Keeping provider
    details behind this contract prevents agent logic from becoming coupled
    to a single vendor SDK.
    """

    @abstractmethod
    async def generate(self, messages: list[LLMMessage]) -> LLMResponse:
        """Generate a response for a list of chat messages."""
        raise NotImplementedError
