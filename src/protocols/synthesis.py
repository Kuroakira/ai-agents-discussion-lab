"""Hegelian dialectic synthesis protocol."""

import asyncio

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.agents.thinker import ThinkerAgent
from src.core.config import ModelConfig
from src.core.state import AgentMessage, DiscussionState
from src.protocols.base import BaseProtocol


class SynthesisProtocol(BaseProtocol):
    """Hegelian dialectic: thesis-antithesis-synthesis pattern."""

    def __init__(
        self,
        agents: list[ThinkerAgent],
        model_config: ModelConfig,
    ):
        super().__init__(agents)
        self.model_config = model_config
        self._synthesizer = ChatGoogleGenerativeAI(
            model=model_config.model_name,
            temperature=0.5,
        )

    async def run_round(
        self,
        state: DiscussionState,
        knowledge_context: str,
        round_number: int,
    ) -> list[AgentMessage]:
        """Execute thesis-antithesis-synthesis cycle."""
        all_messages: list[AgentMessage] = []

        if len(self.agents) < 2:
            # Solo mode: single analysis
            msg = await self.agents[0].analyze(
                state["theme"], knowledge_context, round_number
            )
            return [msg]

        # Phase 1: Thesis (first agent)
        thesis = await self.agents[0].analyze(
            state["theme"], knowledge_context, round_number
        )
        thesis.message_type = "thesis"
        all_messages.append(thesis)

        # Phase 2: Antithesis (second agent responds to thesis)
        antithesis = await self.agents[1].analyze(
            state["theme"],
            knowledge_context,
            round_number,
            [thesis],
        )
        antithesis.message_type = "antithesis"
        all_messages.append(antithesis)

        # Phase 3: Additional perspectives (if more agents)
        if len(self.agents) > 2:
            additional_tasks = [
                agent.analyze(
                    state["theme"],
                    knowledge_context,
                    round_number,
                    [thesis, antithesis],
                )
                for agent in self.agents[2:]
            ]
            additional = await asyncio.gather(*additional_tasks)
            for msg in additional:
                msg.message_type = "perspective"
            all_messages.extend(additional)

        # Phase 4: Synthesis (LLM generates synthesis)
        synthesis_content = await self._generate_synthesis(
            state["theme"], all_messages
        )
        synthesis_msg = AgentMessage(
            agent_name="synthesizer",
            content=synthesis_content,
            round_number=round_number,
            message_type="synthesis",
        )
        all_messages.append(synthesis_msg)

        return all_messages

    async def _generate_synthesis(
        self,
        theme: str,
        messages: list[AgentMessage],
    ) -> str:
        """Generate Hegelian synthesis from thesis and antithesis."""
        dialogue = "\n\n".join(
            f"### {msg.message_type.upper()}: {msg.agent_name}\n{msg.content}"
            for msg in messages
        )

        prompt = f"""## テーマ: {theme}

## 弁証法的議論
{dialogue}

## 止揚（アウフヘーベン）タスク
上記のテーゼとアンチテーゼを止揚し、より高次の統合を生成してください：

1. **矛盾の核心**: 対立する主張の本質的な対立点
2. **両者の真理契機**: 各立場が捉えている部分的真理
3. **止揚された統合**: 両者を包摂しつつ超克する新たな視座
4. **構造的洞察**: この弁証法的運動から見出される普遍的パターン

単なる折衷ではなく、質的に新しい理解を提示してください。
"""

        response = await self._synthesizer.ainvoke([
            SystemMessage(content="あなたはヘーゲル弁証法の専門家です。対立を通じて真理に近づく弁証法的思考を実践してください。"),
            HumanMessage(content=prompt),
        ])

        return response.content

    async def synthesize_round(
        self,
        state: DiscussionState,
        round_messages: list[AgentMessage],
    ) -> str:
        """Return the synthesis message as round summary."""
        synthesis = next(
            (m for m in round_messages if m.message_type == "synthesis"),
            None,
        )
        if synthesis:
            return synthesis.content

        # Fallback: create summary
        return await self._generate_synthesis(state["theme"], round_messages)
