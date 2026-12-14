
from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: dict[str, object]


@dataclass(frozen=True)
class AIResponse:
    content: str | None = None
    tool_calls: tuple[ToolCall, ...] = ()


class AIProvider(ABC):

    @abstractmethod
    def generate(
        self,
        messages: list[dict],
        tools: list[dict] | None = None
    ) -> AIResponse:
        pass
