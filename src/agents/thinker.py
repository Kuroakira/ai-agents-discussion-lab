"""Thinker agent with philosophical lens projection."""

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI

import json
import re

from src.core.config import AgentConfig, ModelConfig
from src.core.state import AgentMessage, AgentReflection


class ThinkerAgent:
    """Agent that analyzes themes through a specific philosophical lens."""

    def __init__(self, agent_config: AgentConfig, model_config: ModelConfig):
        self.config = agent_config
        self.model_config = model_config
        self._llm = self._create_llm()

    def _create_llm(self) -> ChatGoogleGenerativeAI:
        """Create the LLM instance for this agent."""
        model_name = self.config.model or self.model_config.model_name
        return ChatGoogleGenerativeAI(
            model=model_name,
            temperature=self.config.temperature,
            max_output_tokens=self.model_config.max_tokens,
        )

    @property
    def system_prompt(self) -> str:
        """Build the system prompt with the philosophical lens."""
        return f"""あなたは「{self.config.name}」という名前の思想家です。

## あなたの分析レンズ（視点）
{self.config.lens}

## 分析の指針
1. 上記のレンズを通して、与えられたテーマを深く分析してください
2. 表層的な事実の羅列ではなく、背後にある「構造」や「力学」を見出すことを重視してください
3. 他の視点からの批判に対しては、自身の立場を維持しつつも建設的に応答してください
4. 自身のバイアスを認識しつつ、それでもなお有効な洞察を提供してください

## 出力フォーマット
- 明確な構造で分析を提示してください
- 抽象的な洞察には具体例を添えてください
- 他のエージェントへの応答時は、相手の論点を正確に要約してから反論してください
"""

    async def analyze(
        self,
        theme: str,
        knowledge_context: str,
        round_number: int,
        previous_messages: list[AgentMessage] | None = None,
    ) -> AgentMessage:
        """Perform analysis through the philosophical lens."""
        messages = [SystemMessage(content=self.system_prompt)]

        # Build the analysis prompt
        if previous_messages:
            # Responding to other agents
            other_analyses = "\n\n".join(
                f"### {msg.agent_name}の分析\n{msg.content}"
                for msg in previous_messages
                if msg.agent_name != self.config.name
            )
            prompt = f"""## テーマ: {theme}

## 背景知識
{knowledge_context}

## 他の思想家たちの分析
{other_analyses}

## あなたのタスク
上記の分析を踏まえ、あなたの視点から：
1. 同意できる点と、それを補強する論拠
2. 異議を唱える点と、代替的な解釈
3. 他の視点では見落とされている重要な構造や力学
を述べてください。"""
        else:
            # Initial analysis
            prompt = f"""## テーマ: {theme}

## 背景知識
{knowledge_context}

## あなたのタスク
上記の背景知識を踏まえ、あなたの視点から「{theme}」の構造的分析を行ってください。
特に以下の点に注目してください：
1. この事象を可能にした構造的条件は何か
2. どのような力学（対立、協調、変容）が働いているか
3. この事象から抽出できる普遍的なパターンは何か
"""

        messages.append(HumanMessage(content=prompt))
        response = await self._llm.ainvoke(messages)

        return AgentMessage(
            agent_name=self.config.name,
            content=response.content,
            round_number=round_number,
            message_type="analysis" if not previous_messages else "response",
        )

    async def reflect(
        self,
        own_analysis: AgentMessage,
        other_analyses: list[AgentMessage],
    ) -> AgentMessage:
        """Self-critique and refinement of own analysis."""
        messages = [SystemMessage(content=self.system_prompt)]

        other_views = "\n\n".join(
            f"### {msg.agent_name}の視点\n{msg.content}"
            for msg in other_analyses
        )

        prompt = f"""## あなたの前回の分析
{own_analysis.content}

## 他の思想家たちの視点
{other_views}

## 自己批判タスク
他の視点を踏まえ、自身の分析を批判的に再検討してください：
1. 自分の立場の盲点や限界は何か
2. 他の視点を取り入れることで、より深い理解が得られる点はあるか
3. それでもなお、自分の視点が有効である理由は何か

これらを踏まえた、洗練された分析を提示してください。
"""

        messages.append(HumanMessage(content=prompt))
        response = await self._llm.ainvoke(messages)

        return AgentMessage(
            agent_name=self.config.name,
            content=response.content,
            round_number=own_analysis.round_number,
            message_type="reflection",
        )

    async def post_discussion_reflection(
        self,
        theme: str,
        all_messages: list[AgentMessage],
        other_agent_names: list[str],
    ) -> AgentReflection:
        """Generate post-discussion emotional and satisfaction reflection."""
        own_messages = [m for m in all_messages if m.agent_name == self.config.name]
        other_messages = [m for m in all_messages if m.agent_name != self.config.name]

        dialogue_summary = "\n\n".join(
            f"### {msg.agent_name} (Round {msg.round_number}, {msg.message_type})\n{msg.content[:500]}..."
            for msg in all_messages[:10]  # Limit to avoid token overflow
        )

        prompt = f"""## 議論終了後の振り返り

あなたは「{self.config.name}」として、「{theme}」についての議論に参加しました。

### 議論の概要
{dialogue_summary}

### あなたの発言数: {len(own_messages)}
### 他の参加者: {', '.join(other_agent_names)}

## タスク
この議論を終えて、あなたの内面的な状態を正直に振り返り、以下のJSON形式で回答してください。
すべてのスコアは1-10の整数で、10が最高です。

```json
{{
    "emotional_state": {{
        "intellectual_excitement": 1-10,
        "frustration": 1-10,
        "curiosity_remaining": 1-10,
        "sense_of_discovery": 1-10
    }},
    "satisfaction": {{
        "self_expression_satisfaction": 1-10,
        "understanding_depth": 1-10,
        "dialogue_quality": 1-10,
        "perspective_shift": 1-10
    }},
    "reflections": {{
        "key_learning": "この議論で得た最も重要な学び（1-2文）",
        "unresolved_questions": ["未解決の問い1", "未解決の問い2"],
        "appreciation_for_others": {{
            "エージェント名": "そのエージェントへの評価・感謝"
        }},
        "self_critique": "自分の議論参加への反省点"
    }},
    "meta": {{
        "would_change_approach": true/false,
        "desired_additional_rounds": 0-5
    }}
}}
```

率直に、あなたの「主観的体験」として回答してください。
"""

        messages = [
            SystemMessage(content=self.system_prompt),
            HumanMessage(content=prompt),
        ]

        response = await self._llm.ainvoke(messages)
        return self._parse_reflection(response.content, other_agent_names)

    def _parse_reflection(
        self, response: str, other_agent_names: list[str]
    ) -> AgentReflection:
        """Parse the reflection JSON response."""
        # Extract JSON from response
        json_match = re.search(r"\{[\s\S]*\}", response)
        if not json_match:
            return self._default_reflection(other_agent_names)

        try:
            data = json.loads(json_match.group())
        except json.JSONDecodeError:
            return self._default_reflection(other_agent_names)

        emotional = data.get("emotional_state", {})
        satisfaction = data.get("satisfaction", {})
        reflections = data.get("reflections", {})
        meta = data.get("meta", {})

        return AgentReflection(
            agent_name=self.config.name,
            intellectual_excitement=float(emotional.get("intellectual_excitement", 5)),
            frustration=float(emotional.get("frustration", 3)),
            curiosity_remaining=float(emotional.get("curiosity_remaining", 5)),
            sense_of_discovery=float(emotional.get("sense_of_discovery", 5)),
            self_expression_satisfaction=float(satisfaction.get("self_expression_satisfaction", 5)),
            understanding_depth=float(satisfaction.get("understanding_depth", 5)),
            dialogue_quality=float(satisfaction.get("dialogue_quality", 5)),
            perspective_shift=float(satisfaction.get("perspective_shift", 5)),
            key_learning=reflections.get("key_learning", ""),
            unresolved_questions=reflections.get("unresolved_questions", []),
            appreciation_for_others=reflections.get("appreciation_for_others", {}),
            self_critique=reflections.get("self_critique", ""),
            would_change_approach=meta.get("would_change_approach", False),
            desired_additional_rounds=int(meta.get("desired_additional_rounds", 0)),
        )

    def _default_reflection(self, other_agent_names: list[str]) -> AgentReflection:
        """Return default reflection when parsing fails."""
        return AgentReflection(
            agent_name=self.config.name,
            intellectual_excitement=5.0,
            frustration=3.0,
            curiosity_remaining=5.0,
            sense_of_discovery=5.0,
            self_expression_satisfaction=5.0,
            understanding_depth=5.0,
            dialogue_quality=5.0,
            perspective_shift=5.0,
            key_learning="（解析失敗）",
            unresolved_questions=[],
            appreciation_for_others={},
            self_critique="（解析失敗）",
            would_change_approach=False,
            desired_additional_rounds=0,
        )
