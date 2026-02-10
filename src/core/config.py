"""Experiment configuration schema with full parameter flexibility."""

from enum import Enum
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class SourceType(str, Enum):
    """Knowledge source types."""

    WIKIPEDIA = "wikipedia"
    RAG = "rag"
    HYBRID = "hybrid"


class ProtocolType(str, Enum):
    """Dialogue protocol types."""

    DEBATE = "debate"  # Free-form discussion with counterarguments
    SYNTHESIS = "synthesis"  # Hegelian dialectic: thesis-antithesis-synthesis
    MODERATED = "moderated"  # Facilitator-guided discussion


class AgentConfig(BaseModel):
    """Configuration for a single agent with its philosophical lens."""

    name: str = Field(..., description="Agent identifier")
    lens: str = Field(
        ...,
        description="System prompt defining the agent's philosophical perspective and analysis approach",
    )
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    model: str | None = Field(
        default=None,
        description="Override default model for this agent (enables heterogeneous agent experiments)",
    )


class SourceConfig(BaseModel):
    """Knowledge source configuration."""

    type: SourceType = Field(default=SourceType.WIKIPEDIA)
    languages: list[str] = Field(default=["ja", "en"])
    max_articles: int = Field(default=5, ge=1, le=20)
    max_chars_per_article: int = Field(default=10000, ge=1000)


class ProtocolConfig(BaseModel):
    """Dialogue protocol configuration."""

    type: ProtocolType = Field(default=ProtocolType.DEBATE)
    max_rounds: int = Field(default=3, ge=1, le=10)
    reflection_enabled: bool = Field(
        default=True, description="Enable self-critique loop after each round"
    )
    moderator_prompt: str | None = Field(
        default=None, description="Custom moderator prompt for MODERATED protocol"
    )


class OutputConfig(BaseModel):
    """Output configuration."""

    extract_structure: bool = Field(
        default=True, description="Generate final structural synthesis"
    )
    format: str = Field(default="markdown")
    include_raw_dialogue: bool = Field(default=True)
    include_metadata: bool = Field(default=True)


class ModelConfig(BaseModel):
    """LLM model configuration."""

    provider: str = Field(default="google")
    model_name: str = Field(default="gemini-1.5-pro")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=4096)


class EvaluationConfig(BaseModel):
    """Evaluation metrics configuration."""

    enabled: bool = Field(default=True)
    metrics: list[str] = Field(
        default=["abstraction", "analogy", "metacognition", "insight"],
        description="Which metrics to compute",
    )
    self_evaluation: bool = Field(
        default=True, description="Let agents evaluate their own structural understanding"
    )


class ExperimentConfig(BaseModel):
    """Complete experiment configuration."""

    name: str = Field(..., description="Experiment identifier")
    description: str = Field(default="")
    theme: str = Field(..., description="Topic for structural analysis")
    theme_context: str | None = Field(
        default=None, description="Additional context or specific questions about the theme"
    )

    model: ModelConfig = Field(default_factory=ModelConfig)
    sources: SourceConfig = Field(default_factory=SourceConfig)
    agents: list[AgentConfig] = Field(
        default_factory=list, description="List of agents (empty = single default agent)"
    )
    protocol: ProtocolConfig = Field(default_factory=ProtocolConfig)
    output: OutputConfig = Field(default_factory=OutputConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)

    @property
    def is_solo(self) -> bool:
        """Check if this is a single-agent experiment."""
        return len(self.agents) <= 1

    @property
    def is_polyphony(self) -> bool:
        """Check if this is a multi-voice experiment."""
        return len(self.agents) >= 3


def load_config(path: str | Path) -> ExperimentConfig:
    """Load experiment configuration from YAML file."""
    path = Path(path)
    with path.open() as f:
        data = yaml.safe_load(f)
    return ExperimentConfig(**data)


def save_config(config: ExperimentConfig, path: str | Path) -> None:
    """Save experiment configuration to YAML file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w") as f:
        yaml.dump(config.model_dump(), f, allow_unicode=True, default_flow_style=False)
