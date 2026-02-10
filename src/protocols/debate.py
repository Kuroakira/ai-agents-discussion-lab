"""Free-form debate protocol."""

import asyncio

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.agents.thinker import ThinkerAgent
from src.core.config import ModelConfig
from src.core.state import AgentMessage, DiscussionState
from src.protocols.base import BaseProtocol


class DebateProtocol(BaseProtocol):
    """Free-form debate where agents directly respond to each other."""

    def __init__(
        self,
        agents: list[ThinkerAgent],
        model_config: ModelConfig,
        reflection_enabled: bool = True,
    ):
        super().__init__(agents)
        self.model_config = model_config
        self.reflection_enabled = reflection_enabled
        self._synthesizer = ChatGoogleGenerativeAI(
            model=model_config.model_name,
            temperature=0.3,
        )

    async def run_round(
        self,
        state: DiscussionState,
        knowledge_context: str,
        round_number: int,
    ) -> list[AgentMessage]:
        """Execute one round of debate."""
        all_messages: list[AgentMessage] = []

        if round_number == 1:
            # First round: parallel initial analyses
            tasks = [
                agent.analyze(state["theme"], knowledge_context, round_number)
                for agent in self.agents
            ]
            all_messages = await asyncio.gather(*tasks)
        else:
            # Subsequent rounds: respond to previous analyses
            previous_messages = []
            for agent_name, messages in state["agent_analyses"].items():
                if messages:
                    previous_messages.extend(messages)

            tasks = [
                agent.analyze(
                    state["theme"],
                    knowledge_context,
                    round_number,
                    previous_messages,
                )
                for agent in self.agents
            ]
            all_messages = await asyncio.gather(*tasks)

        # Optional reflection phase
        if self.reflection_enabled and len(self.agents) > 1:
            reflection_tasks = []
            for agent in self.agents:
                own_msg = next(m for m in all_messages if m.agent_name == agent.config.name)
                other_msgs = [m for m in all_messages if m.agent_name != agent.config.name]
                reflection_tasks.append(agent.reflect(own_msg, other_msgs))

            reflections = await asyncio.gather(*reflection_tasks)
            all_messages.extend(reflections)

        return all_messages

    async def synthesize_round(
        self,
        state: DiscussionState,
        round_messages: list[AgentMessage],
    ) -> str:
        """Synthesize the round's discussion into key insights."""
        analyses = "\n\n".join(
            f"### {msg.agent_name} ({msg.message_type})\n{msg.content}"
            for msg in round_messages
        )

        prompt = f"""## テーマ: {state["theme"]}

## このラウンドの議論
{analyses}

## タスク
上記の議論から：
1. 共通して認識されている構造的要因
2. 対立している解釈とその根拠
3. 議論を通じて新たに浮上した洞察
4. 次のラウンドで深掘りすべき論点

を簡潔にまとめてください。
"""

        response = await self._synthesizer.ainvoke([
            SystemMessage(content="あなたは議論の統合者です。複数の視点を公平に統合し、構造的な理解を抽出してください。"),
            HumanMessage(content=prompt),
        ])

        return response.content
