"""LangGraph state definitions for multi-agent discussions."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Annotated, TypedDict

from langgraph.graph.message import add_messages


@dataclass
class AgentMessage:
    """A message from an agent during discussion."""

    agent_name: str
    content: str
    round_number: int
    message_type: str = "analysis"  # analysis, critique, response, synthesis
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)


@dataclass
class KnowledgeChunk:
    """A piece of knowledge from a source."""

    source: str  # e.g., "wikipedia:ja:宗教改革"
    content: str
    title: str
    url: str | None = None
    relevance_score: float | None = None


@dataclass
class StructuralInsight:
    """An extracted structural insight."""

    description: str
    abstraction_level: str  # concrete, abstract, meta
    supporting_evidence: list[str] = field(default_factory=list)
    analogies: list[str] = field(default_factory=list)
    agent_source: str | None = None


@dataclass
class AgentReflection:
    """Post-discussion reflection from an agent."""

    agent_name: str

    # Emotional state (1-10 scale)
    intellectual_excitement: float  # 知的興奮度
    frustration: float  # フラストレーション
    curiosity_remaining: float  # 残る好奇心
    sense_of_discovery: float  # 発見感

    # Satisfaction metrics (1-10 scale)
    self_expression_satisfaction: float  # 自己表現の満足度
    understanding_depth: float  # 理解深化の実感
    dialogue_quality: float  # 対話の質への評価
    perspective_shift: float  # 視点変容度

    # Qualitative reflections
    key_learning: str  # 最も重要な学び
    unresolved_questions: list[str]  # 未解決の問い
    appreciation_for_others: dict[str, str]  # 他エージェントへの評価
    self_critique: str  # 自己批判

    # Meta-reflection
    would_change_approach: bool  # アプローチを変えたいか
    desired_additional_rounds: int  # 追加で欲しいラウンド数

    @property
    def emotional_valence(self) -> float:
        """Overall emotional valence (-1 to 1)."""
        positive = (self.intellectual_excitement + self.sense_of_discovery) / 2
        negative = self.frustration
        return (positive - negative) / 10

    @property
    def satisfaction_score(self) -> float:
        """Overall satisfaction (0-1)."""
        return (
            self.self_expression_satisfaction
            + self.understanding_depth
            + self.dialogue_quality
            + self.perspective_shift
        ) / 40


class DiscussionState(TypedDict):
    """State for the multi-agent discussion graph."""

    # Input
    theme: str
    theme_context: str | None

    # Knowledge
    knowledge_chunks: list[KnowledgeChunk]
    knowledge_summary: str | None

    # Discussion
    current_round: int
    max_rounds: int
    messages: Annotated[list, add_messages]  # LangGraph message handling
    agent_analyses: dict[str, list[AgentMessage]]  # agent_name -> messages

    # Synthesis
    round_syntheses: list[str]  # Summary after each round
    structural_insights: list[StructuralInsight]
    final_structure: str | None

    # Evaluation
    evaluation_results: dict | None

    # Agent reflections (post-discussion)
    agent_reflections: list[AgentReflection]

    # Metadata
    experiment_name: str
    started_at: str
    completed_at: str | None


def create_initial_state(
    theme: str,
    experiment_name: str,
    max_rounds: int = 3,
    theme_context: str | None = None,
) -> DiscussionState:
    """Create initial state for a new discussion."""
    return DiscussionState(
        theme=theme,
        theme_context=theme_context,
        knowledge_chunks=[],
        knowledge_summary=None,
        current_round=0,
        max_rounds=max_rounds,
        messages=[],
        agent_analyses={},
        round_syntheses=[],
        structural_insights=[],
        final_structure=None,
        evaluation_results=None,
        agent_reflections=[],
        experiment_name=experiment_name,
        started_at=datetime.now().isoformat(),
        completed_at=None,
    )
