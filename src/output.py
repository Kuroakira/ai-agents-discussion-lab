"""Output formatters for experiment results."""

from src.core.config import ExperimentConfig
from src.core.state import AgentReflection, DiscussionState
from src.evaluation.metrics import EvaluationResult


class MarkdownFormatter:
    """Format experiment results as Markdown."""

    def format(
        self,
        config: ExperimentConfig,
        state: DiscussionState,
        evaluation: EvaluationResult | None = None,
    ) -> str:
        """Format the complete experiment output."""
        sections = [
            self._header(config, state),
            self._metadata(config, state),
            self._knowledge_summary(state),
            self._discussion_log(state),
            self._structural_analysis(state),
            self._agent_reflections(state),
        ]

        if evaluation:
            sections.append(self._evaluation(evaluation))

        return "\n\n".join(s for s in sections if s)

    def _header(self, config: ExperimentConfig, state: DiscussionState) -> str:
        return f"""# 実験結果: {config.name}

## テーマ: {config.theme}

{config.description}
"""

    def _metadata(self, config: ExperimentConfig, state: DiscussionState) -> str:
        agents = ", ".join(a.name for a in config.agents) or "solo"
        return f"""## 実験メタデータ

| 項目 | 値 |
|------|-----|
| 実験名 | {config.name} |
| テーマ | {config.theme} |
| エージェント | {agents} |
| プロトコル | {config.protocol.type.value} |
| ラウンド数 | {config.protocol.max_rounds} |
| 知識ソース | {config.sources.type.value} |
| 開始時刻 | {state["started_at"]} |
| 完了時刻 | {state["completed_at"]} |
"""

    def _knowledge_summary(self, state: DiscussionState) -> str:
        chunks = state.get("knowledge_chunks", [])
        if not chunks:
            return ""

        sources = "\n".join(f"- [{c.title}]({c.url})" for c in chunks if c.url)
        return f"""## 参照した知識ソース

{sources}
"""

    def _discussion_log(self, state: DiscussionState) -> str:
        if not state.get("agent_analyses"):
            return ""

        sections = ["## 議論ログ"]

        for round_num, synthesis in enumerate(state.get("round_syntheses", []), 1):
            sections.append(f"\n### ラウンド {round_num}")

            # Agent messages for this round
            for agent_name, messages in state["agent_analyses"].items():
                round_messages = [m for m in messages if m.round_number == round_num]
                for msg in round_messages:
                    sections.append(f"\n#### {agent_name} ({msg.message_type})\n\n{msg.content}")

            sections.append(f"\n#### ラウンド {round_num} 統合\n\n{synthesis}")

        return "\n".join(sections)

    def _structural_analysis(self, state: DiscussionState) -> str:
        if not state.get("final_structure"):
            return ""

        return f"""## 構造分析（最終出力）

{state["final_structure"]}
"""

    def _evaluation(self, evaluation: EvaluationResult) -> str:
        structures = "\n".join(f"- {s}" for s in evaluation.identified_structures)
        analogies = "\n".join(f"- {a}" for a in evaluation.suggested_analogies)
        blind_spots = "\n".join(f"- {b}" for b in evaluation.blind_spots)

        return f"""## 評価結果

### スコア

| メトリクス | スコア |
|-----------|--------|
| 抽象化能力 | {evaluation.abstraction_score:.2f} |
| アナロジー創発 | {evaluation.analogy_score:.2f} |
| メタ認知 | {evaluation.metacognition_score:.2f} |
| 非自明な洞察 | {evaluation.insight_score:.2f} |
| **総合** | **{evaluation.overall_score:.2f}** |

### 定性評価

{evaluation.qualitative_assessment}

### 抽出された構造

{structures or "なし"}

### 提案されたアナロジー

{analogies or "なし"}

### 見落とされている視点

{blind_spots or "なし"}
"""

    def _agent_reflections(self, state: DiscussionState) -> str:
        """Format agent post-discussion reflections."""
        reflections = state.get("agent_reflections", [])
        if not reflections:
            return ""

        sections = ["## エージェント振り返り（議論後の感情・満足度）"]

        # Summary table
        sections.append("\n### 総合スコア一覧\n")
        sections.append("| エージェント | 感情価 | 満足度 | 知的興奮 | 発見感 | 追加希望ラウンド |")
        sections.append("|-------------|--------|--------|----------|--------|------------------|")

        for r in reflections:
            sections.append(
                f"| {r.agent_name} | {r.emotional_valence:+.2f} | {r.satisfaction_score:.2f} | "
                f"{r.intellectual_excitement:.0f}/10 | {r.sense_of_discovery:.0f}/10 | "
                f"{r.desired_additional_rounds} |"
            )

        # Detailed reflections per agent
        for r in reflections:
            sections.append(f"\n### {r.agent_name} の振り返り\n")

            sections.append("#### 感情状態\n")
            sections.append(f"- 知的興奮度: {r.intellectual_excitement:.0f}/10")
            sections.append(f"- フラストレーション: {r.frustration:.0f}/10")
            sections.append(f"- 残る好奇心: {r.curiosity_remaining:.0f}/10")
            sections.append(f"- 発見感: {r.sense_of_discovery:.0f}/10")
            sections.append(f"- **感情価（総合）: {r.emotional_valence:+.2f}** (-1〜+1)")

            sections.append("\n#### 満足度\n")
            sections.append(f"- 自己表現の満足度: {r.self_expression_satisfaction:.0f}/10")
            sections.append(f"- 理解深化の実感: {r.understanding_depth:.0f}/10")
            sections.append(f"- 対話の質への評価: {r.dialogue_quality:.0f}/10")
            sections.append(f"- 視点変容度: {r.perspective_shift:.0f}/10")
            sections.append(f"- **満足度（総合）: {r.satisfaction_score:.2f}** (0〜1)")

            sections.append("\n#### 定性的振り返り\n")
            sections.append(f"**最も重要な学び:** {r.key_learning}\n")

            if r.unresolved_questions:
                sections.append("**未解決の問い:**")
                for q in r.unresolved_questions:
                    sections.append(f"- {q}")

            if r.appreciation_for_others:
                sections.append("\n**他エージェントへの評価:**")
                for agent, comment in r.appreciation_for_others.items():
                    sections.append(f"- **{agent}**: {comment}")

            sections.append(f"\n**自己批判:** {r.self_critique}")

            sections.append("\n#### メタ振り返り\n")
            sections.append(f"- アプローチを変えたいか: {'はい' if r.would_change_approach else 'いいえ'}")
            sections.append(f"- 追加で欲しいラウンド数: {r.desired_additional_rounds}")

        # Aggregate analysis
        if len(reflections) > 1:
            sections.append("\n### 集計分析\n")

            avg_emotional = sum(r.emotional_valence for r in reflections) / len(reflections)
            avg_satisfaction = sum(r.satisfaction_score for r in reflections) / len(reflections)
            avg_additional = sum(r.desired_additional_rounds for r in reflections) / len(reflections)

            sections.append(f"- **平均感情価:** {avg_emotional:+.2f}")
            sections.append(f"- **平均満足度:** {avg_satisfaction:.2f}")
            sections.append(f"- **平均追加希望ラウンド:** {avg_additional:.1f}")

            # Who learned the most from whom
            all_appreciations = []
            for r in reflections:
                for agent, comment in r.appreciation_for_others.items():
                    all_appreciations.append(f"{r.agent_name} → {agent}: {comment}")

            if all_appreciations:
                sections.append("\n**相互評価ネットワーク:**")
                for a in all_appreciations:
                    sections.append(f"- {a}")

        return "\n".join(sections)
