"""Evaluation metrics for structural understanding."""

from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from src.core.config import EvaluationConfig, ModelConfig
from src.core.state import DiscussionState


@dataclass
class EvaluationResult:
    """Result of structural understanding evaluation."""

    abstraction_score: float  # 0-1: ability to generalize
    analogy_score: float  # 0-1: ability to find cross-domain patterns
    metacognition_score: float  # 0-1: self-awareness of biases
    insight_score: float  # 0-1: non-obvious discoveries
    overall_score: float  # weighted average

    qualitative_assessment: str
    identified_structures: list[str]
    suggested_analogies: list[str]
    blind_spots: list[str]


class StructureEvaluator:
    """Evaluates the quality of structural understanding achieved."""

    def __init__(self, config: EvaluationConfig, model_config: ModelConfig):
        self.config = config
        self._llm = ChatGoogleGenerativeAI(
            model=model_config.model_name,
            temperature=0.2,
        )

    async def evaluate(self, state: DiscussionState) -> EvaluationResult:
        """Evaluate the structural understanding from the discussion."""
        if not state["final_structure"]:
            return self._empty_result()

        prompt = self._build_evaluation_prompt(state)

        response = await self._llm.ainvoke([
            SystemMessage(content=self._system_prompt),
            HumanMessage(content=prompt),
        ])

        return self._parse_evaluation(response.content)

    @property
    def _system_prompt(self) -> str:
        return """あなたは「構造理解」の評価専門家です。
AIが生成した分析が、真に「構造的理解」に達しているかを厳密に評価してください。

評価基準：
1. **抽象化能力** (abstraction): 具体的事象を普遍的関係性に変換できているか
2. **アナロジー創発** (analogy): 異なる領域の事象を構造的類似性で結びつけているか
3. **メタ認知** (metacognition): 自身のバイアスや限界を認識できているか
4. **非自明な洞察** (insight): ソースに直接書かれていない力学を言語化できているか

JSON形式で出力してください。
"""

    def _build_evaluation_prompt(self, state: DiscussionState) -> str:
        return f"""## 評価対象

### テーマ
{state["theme"]}

### 背景知識（ソース）
{state["knowledge_summary"][:3000] if state["knowledge_summary"] else "なし"}

### 生成された構造分析
{state["final_structure"]}

## 評価タスク

上記の構造分析を以下の形式で評価してください：

```json
{{
    "abstraction_score": 0.0-1.0,
    "abstraction_reasoning": "評価理由",
    "analogy_score": 0.0-1.0,
    "analogy_reasoning": "評価理由",
    "metacognition_score": 0.0-1.0,
    "metacognition_reasoning": "評価理由",
    "insight_score": 0.0-1.0,
    "insight_reasoning": "評価理由",
    "identified_structures": ["抽出された構造1", "構造2", ...],
    "suggested_analogies": ["提案されたアナロジー1", ...],
    "blind_spots": ["見落とされている視点1", ...],
    "qualitative_assessment": "総合評価（200字程度）"
}}
```
"""

    def _parse_evaluation(self, response: str) -> EvaluationResult:
        """Parse the evaluation response."""
        import json
        import re

        # Extract JSON from response
        json_match = re.search(r"\{[\s\S]*\}", response)
        if not json_match:
            return self._empty_result()

        try:
            data = json.loads(json_match.group())
        except json.JSONDecodeError:
            return self._empty_result()

        scores = {
            "abstraction": float(data.get("abstraction_score", 0)),
            "analogy": float(data.get("analogy_score", 0)),
            "metacognition": float(data.get("metacognition_score", 0)),
            "insight": float(data.get("insight_score", 0)),
        }

        overall = sum(scores.values()) / len(scores)

        return EvaluationResult(
            abstraction_score=scores["abstraction"],
            analogy_score=scores["analogy"],
            metacognition_score=scores["metacognition"],
            insight_score=scores["insight"],
            overall_score=overall,
            qualitative_assessment=data.get("qualitative_assessment", ""),
            identified_structures=data.get("identified_structures", []),
            suggested_analogies=data.get("suggested_analogies", []),
            blind_spots=data.get("blind_spots", []),
        )

    def _empty_result(self) -> EvaluationResult:
        return EvaluationResult(
            abstraction_score=0.0,
            analogy_score=0.0,
            metacognition_score=0.0,
            insight_score=0.0,
            overall_score=0.0,
            qualitative_assessment="評価不可",
            identified_structures=[],
            suggested_analogies=[],
            blind_spots=[],
        )
