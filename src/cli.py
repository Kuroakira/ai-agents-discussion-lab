"""CLI for running experiments."""

import asyncio
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from src.core.config import ExperimentConfig, load_config, save_config
from src.core.graph import run_experiment
from src.evaluation.metrics import StructureEvaluator
from src.output import MarkdownFormatter

app = typer.Typer(
    name="lab",
    help="AI Agents Discussion Lab - Humanities Knowledge Accelerator",
)
console = Console()


@app.command()
def run(
    config_path: Path = typer.Argument(..., help="Path to experiment config YAML"),
    output_dir: Path = typer.Option(
        Path("outputs"),
        "--output",
        "-o",
        help="Output directory",
    ),
    no_eval: bool = typer.Option(
        False,
        "--no-eval",
        help="Skip evaluation",
    ),
) -> None:
    """Run an experiment from a config file."""
    console.print(Panel.fit("🧠 AI Agents Discussion Lab", style="bold blue"))

    if not config_path.exists():
        console.print(f"[red]Config file not found: {config_path}[/red]")
        raise typer.Exit(1)

    config = load_config(config_path)
    console.print(f"[green]Loaded config:[/green] {config.name}")
    console.print(f"[green]Theme:[/green] {config.theme}")
    console.print(f"[green]Agents:[/green] {len(config.agents)} ({', '.join(a.name for a in config.agents) or 'solo'})")
    console.print(f"[green]Protocol:[/green] {config.protocol.type.value}")
    console.print(f"[green]Rounds:[/green] {config.protocol.max_rounds}")

    asyncio.run(_run_experiment(config, output_dir, not no_eval))


async def _run_experiment(
    config: ExperimentConfig,
    output_dir: Path,
    run_evaluation: bool,
) -> None:
    """Run the experiment asynchronously."""
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
    ) as progress:
        task = progress.add_task("Running experiment...", total=None)

        try:
            final_state = await run_experiment(config)
            progress.update(task, description="[green]Experiment complete!")
        except Exception as e:
            console.print(f"[red]Experiment failed: {e}[/red]")
            raise typer.Exit(1)

    # Evaluation
    eval_result = None
    if run_evaluation and config.evaluation.enabled:
        console.print("\n[yellow]Running evaluation...[/yellow]")
        evaluator = StructureEvaluator(config.evaluation, config.model)
        eval_result = await evaluator.evaluate(final_state)

        console.print("\n[bold]Evaluation Results:[/bold]")
        console.print(f"  Abstraction:   {eval_result.abstraction_score:.2f}")
        console.print(f"  Analogy:       {eval_result.analogy_score:.2f}")
        console.print(f"  Metacognition: {eval_result.metacognition_score:.2f}")
        console.print(f"  Insight:       {eval_result.insight_score:.2f}")
        console.print(f"  [bold]Overall:       {eval_result.overall_score:.2f}[/bold]")

    # Output
    formatter = MarkdownFormatter()
    output = formatter.format(config, final_state, eval_result)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    experiment_dir = output_dir / f"{config.name}_{timestamp}"
    experiment_dir.mkdir(parents=True, exist_ok=True)

    # Save result and config together
    result_path = experiment_dir / "result.md"
    config_path = experiment_dir / "config.yaml"

    result_path.write_text(output, encoding="utf-8")
    save_config(config, config_path)

    console.print(f"\n[green]Output saved to:[/green] {experiment_dir}/")
    console.print(f"  - result.md")
    console.print(f"  - config.yaml")


@app.command()
def init(
    name: str = typer.Argument(..., help="Experiment name"),
    theme: str = typer.Argument(..., help="Theme to analyze"),
    output: Path = typer.Option(
        Path("configs/experiments"),
        "--output",
        "-o",
        help="Output directory for config",
    ),
) -> None:
    """Initialize a new experiment config."""
    from src.core.config import (
        AgentConfig,
        ExperimentConfig,
        ModelConfig,
        OutputConfig,
        ProtocolConfig,
        SourceConfig,
        save_config,
    )

    config = ExperimentConfig(
        name=name,
        description=f"Experiment analyzing: {theme}",
        theme=theme,
        model=ModelConfig(),
        sources=SourceConfig(),
        agents=[
            AgentConfig(
                name="materialist",
                lens="""あなたは唯物史観の立場から歴史を分析する。
経済的基盤と生産関係が上部構造を規定するという視点で、
事象の物質的・経済的要因を重視して解釈せよ。""",
            ),
            AgentConfig(
                name="structuralist",
                lens="""あなたは構造主義者として分析する。
表層の出来事の背後にある深層構造、
二項対立やシステムの自己維持機能に着目せよ。""",
            ),
            AgentConfig(
                name="existentialist",
                lens="""あなたは実存主義の立場から分析する。
個人の選択、不安、自由と責任の観点から、
歴史における人間の主体的決断を重視せよ。""",
            ),
        ],
        protocol=ProtocolConfig(),
        output=OutputConfig(),
    )

    output.mkdir(parents=True, exist_ok=True)
    config_path = output / f"{name}.yaml"
    save_config(config, config_path)

    console.print(f"[green]Config created:[/green] {config_path}")
    console.print("Edit the config file to customize agents and parameters.")


if __name__ == "__main__":
    app()
