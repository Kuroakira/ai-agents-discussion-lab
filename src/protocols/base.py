"""Base protocol interface."""

from abc import ABC, abstractmethod

from src.agents.thinker import ThinkerAgent
from src.core.state import AgentMessage, DiscussionState


class BaseProtocol(ABC):
    """Base class for dialogue protocols."""

    def __init__(self, agents: list[ThinkerAgent]):
        self.agents = agents

    @abstractmethod
    async def run_round(
        self,
        state: DiscussionState,
        knowledge_context: str,
        round_number: int,
    ) -> list[AgentMessage]:
        """Execute one round of dialogue."""
        pass

    @abstractmethod
    async def synthesize_round(
        self,
        state: DiscussionState,
        round_messages: list[AgentMessage],
    ) -> str:
        """Create a synthesis of the round's discussion."""
        pass
