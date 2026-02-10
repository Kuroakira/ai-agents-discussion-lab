# AI Agents Discussion Lab

**人文知加速器** — AIは自律的に人文的態度や構造理解を獲得しうるか？

## 概要

このプロジェクトは、AIエージェント同士の議論を通じて「構造的理解」が創発するかどうかを実験的に検証するプラットフォームです。

### 核心の問い

1. **多声性の効果**: 異なる視点（思想的レンズ）を持つ複数のエージェントの衝突は、単一エージェントよりも深い構造理解をもたらすか？
2. **臨界点の探索**: 単なる情報の要約から「構造の発見」への質的転換は、どのような条件下で起きるか？
3. **メタ認知の獲得**: AIは自身のバイアスを自己言及できるようになるか？

### 人文的態度の定義

> 「単一の正解を保留し、複数の矛盾する文脈を並存させたまま、それらを貫くメタな構造を記述しようとする姿勢」

## インストール

```bash
# リポジトリをクローン
git clone https://github.com/yourname/ai-agents-discussion-lab.git
cd ai-agents-discussion-lab

# 依存関係をインストール
pip install -e ".[dev]"

# 環境変数を設定
cp .env.example .env
# .env を編集して GOOGLE_API_KEY を設定
```

## 使い方

### 実験設定の作成

```bash
# テンプレートから新しい実験設定を生成
lab init my_experiment "資本主義の誕生"
```

### 実験の実行

```bash
# 実験を実行
lab run configs/experiments/polyphony_debate.yaml

# 評価をスキップして実行
lab run configs/experiments/solo_wikipedia.yaml --no-eval
```

### 出力

実験結果は `outputs/` ディレクトリにMarkdown形式で保存されます。

## 実験パラメータ

| カテゴリ | パラメータ | 説明 |
|---------|-----------|------|
| **知識ソース** | `sources.type` | wikipedia, rag, hybrid |
| **エージェント数** | `agents` | 空=単一, 3以上=多声性 |
| **思想的レンズ** | `agents[].lens` | カスタムシステムプロンプト |
| **対話プロトコル** | `protocol.type` | debate, synthesis, moderated |
| **反復回数** | `protocol.max_rounds` | ラウンド数（1-10） |
| **リフレクション** | `protocol.reflection_enabled` | 自己批判ループの有無 |

## 評価指標

| 指標 | 説明 |
|-----|------|
| **抽象化能力** | 具体的事象を普遍的関係性に変換できているか |
| **アナロジー創発** | 異分野の事象を構造的類似性で結びつけられるか |
| **メタ認知** | 自身のバイアスを自己言及できているか |
| **非自明な洞察** | ソースに直接書かれていない力学を言語化できているか |

## プロジェクト構造

```
ai-agents-discussion-lab/
├── configs/              # 実験設定YAML
│   ├── base.yaml
│   └── experiments/
├── src/
│   ├── core/            # 設定、状態、グラフ
│   ├── agents/          # エージェント実装
│   ├── protocols/       # 対話プロトコル
│   ├── sources/         # 知識ソース
│   └── evaluation/      # 評価メトリクス
├── outputs/             # 実験結果
└── run_experiment.py    # CLI
```

## インスピレーション

- **COTEN「人文知ボード」**: ユーザーに構造的理解を与える試み
- **『Composable Life』**: 生命や知性を組み替え可能なモジュールとして捉える視点

## ライセンス

MIT License
