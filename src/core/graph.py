"""LangGraph graph builder for multi-agent discussions."""

import asyncio
from datetime import datetime
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from src.agents.thinker import ThinkerAgent
from src.core.config import AgentConfig, ExperimentConfig, ProtocolType
from src.core.state import AgentReflection, DiscussionState, StructuralInsight, create_initial_state
from src.protocols.base import BaseProtocol
from src.protocols.debate import DebateProtocol
from src.protocols.synthesis import SynthesisProtocol
from src.sources.wikipedia import WikipediaSource


def build_discussion_graph(config: ExperimentConfig) -> StateGraph:
    """Build the LangGraph for multi-agent discussion."""

    # Create agents
    if config.agents:
        agents = [ThinkerAgent(agent_cfg, config.model) for agent_cfg in config.agents]
    else:
        # Default single agent
        default_agent = AgentConfig(
            name="analyst",
            lens="あなたは中立的な分析者です。多角的な視点から事象を分析し、構造的な理解を目指してください。",
        )
        agents = [ThinkerAgent(default_agent, config.model)]

    # Create protocol
    protocol: BaseProtocol
    if config.protocol.type == ProtocolType.SYNTHESIS:
        protocol = SynthesisProtocol(agents, config.model)
    else:
        protocol = DebateProtocol(
            agents, config.model, config.protocol.reflection_enabled
        )

    # Create knowledge source
    source = WikipediaSource(config.sources)

    # Create synthesizer LLM
    synthesizer = ChatGoogleGenerativeAI(
        model=config.model.model_name,
        temperature=0.3,
    )

    # Define nodes
    async def fetch_knowledge(state: DiscussionState) -> dict:
        """Fetch knowledge from configured sources."""
        chunks = source.fetch(state["theme"])
        summary = source.summarize_for_context(chunks)
        return {
            "knowledge_chunks": chunks,
            "knowledge_summary": summary,
        }

    async def run_discussion_round(state: DiscussionState) -> dict:
        """Execute one round of multi-agent discussion."""
        current_round = state["current_round"] + 1
        messages = await protocol.run_round(
            state,
            state["knowledge_summary"] or "",
            current_round,
        )

        # Update agent analyses
        agent_analyses = dict(state["agent_analyses"])
        for msg in messages:
            if msg.agent_name not in agent_analyses:
                agent_analyses[msg.agent_name] = []
            agent_analyses[msg.agent_name].append(msg)

        # Generate round synthesis
        round_synthesis = await protocol.synthesize_round(state, messages)
        round_syntheses = list(state["round_syntheses"])
        round_syntheses.append(round_synthesis)

        return {
            "current_round": current_round,
            "agent_analyses": agent_analyses,
            "round_syntheses": round_syntheses,
        }

    async def extract_structure(state: DiscussionState) -> dict:
        """Extract final structural insights from the discussion."""
        all_syntheses = "\n\n---\n\n".join(
            f"## ラウンド {i+1}\n{s}"
            for i, s in enumerate(state["round_syntheses"])
        )

        prompt = f"""## テーマ: {state["theme"]}

## 議論の推移
{all_syntheses}

## 構造抽出タスク
上記の議論全体から、具体的な固有名詞や時代背景を削ぎ落とし、
抽象的な「構造」と「力学」を抽出してください。

### 出力フォーマット

#### 1. 抽出された構造パターン
- パターン名と説明
- このパターンが他の事象にも適用可能な条件

#### 2. 識別された力学（ダイナミクス）
- どのような力の相互作用が働いているか
- 対立・協調・変容のメカニズム

#### 3. アナロジー的適用
- この構造が適用できそうな他の歴史的/現代的事象
- なぜそのアナロジーが成立するか

#### 4. メタ的考察
- この分析自体の限界と盲点
- さらなる探究が必要な論点

"""

        response = await synthesizer.ainvoke([
            SystemMessage(content="""あなたは構造分析の専門家です。
具体的事象から普遍的パターンを抽出することを専門としています。
「人文的態度」—すなわち、単一の正解を保留し、複数の矛盾する文脈を並存させたまま、
それらを貫くメタな構造を記述しようとする姿勢—を持って分析してください。"""),
            HumanMessage(content=prompt),
        ])

        return {
            "final_structure": response.content,
        }

    async def collect_agent_reflections(state: DiscussionState) -> dict:
        """Collect post-discussion reflections from all agents."""
        all_messages = []
        for agent_name, messages in state["agent_analyses"].items():
            all_messages.extend(messages)

        agent_names = [a.config.name for a in agents]

        # Collect reflections in parallel
        reflection_tasks = [
            agent.post_discussion_reflection(
                state["theme"],
                all_messages,
                [n for n in agent_names if n != agent.config.name],
            )
            for agent in agents
        ]

        reflections = await asyncio.gather(*reflection_tasks)

        return {
            "agent_reflections": list(reflections),
            "completed_at": datetime.now().isoformat(),
        }

    def should_continue(state: DiscussionState) -> Literal["continue", "extract"]:
        """Determine if more discussion rounds are needed."""
        if state["current_round"] < state["max_rounds"]:
            return "continue"
        return "extract"

    # Build graph
    graph = StateGraph(DiscussionState)

    graph.add_node("fetch_knowledge", fetch_knowledge)
    graph.add_node("discussion_round", run_discussion_round)
    graph.add_node("extract_structure", extract_structure)
    graph.add_node("agent_reflections", collect_agent_reflections)

    graph.set_entry_point("fetch_knowledge")
    graph.add_edge("fetch_knowledge", "discussion_round")
    graph.add_conditional_edges(
        "discussion_round",
        should_continue,
        {
            "continue": "discussion_round",
            "extract": "extract_structure",
        },
    )
    graph.add_edge("extract_structure", "agent_reflections")
    graph.add_edge("agent_reflections", END)

    return graph.compile()


async def run_experiment(config: ExperimentConfig) -> DiscussionState:
    """Run a complete experiment and return the final state."""
    from src.core.state import create_initial_state

    graph = build_discussion_graph(config)

    initial_state = create_initial_state(
        theme=config.theme,
        experiment_name=config.name,
        max_rounds=config.protocol.max_rounds,
        theme_context=config.theme_context,
    )

    final_state = await graph.ainvoke(initial_state)
    return final_state
