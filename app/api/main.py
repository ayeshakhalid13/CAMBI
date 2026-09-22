"""
CAMBI CLI — command-line interface for investigating business questions.

Usage:
    python -m app.api.main investigate "Why did revenue decline?"
    python -m app.api.main investigate "Which products are most profitable?" --category profitability
    python -m app.api.main init-db
    python -m app.api.main tools
"""

import sys
import json
import argparse
from app.database import init_db
from app.domain.sample_data import init_sample_db
from app.agent.react_executor import ReActExecutor
from app.context.schemas import TaskDefinition, TaskCategory


def investigate(question: str, category: str = None, verbose: bool = False):
    """Run a business investigation."""
    cat = None
    if category:
        try:
            cat = TaskCategory(category)
        except ValueError:
            print(f"Unknown category: {category}. Available: {[c.value for c in TaskCategory]}")
            return

    task = TaskDefinition(question=question, category=cat)
    executor = ReActExecutor()

    print(f"\n{'='*60}")
    print(f"  CAMBI Investigation")
    print(f"{'='*60}")
    print(f"  Question: {question}")
    print(f"  Category: {category or 'auto-detected'}")
    print(f"{'='*60}\n")

    print("Running investigation...")
    result = executor.execute(task)

    print(f"\n{'='*60}")
    print(f"  RESULT")
    print(f"{'='*60}")
    print(f"\nAnswer (confidence: {result['confidence']:.0%}):\n")
    print(result["answer"])

    if result.get("evidence"):
        print(f"\n{'─'*60}")
        print(f"  Evidence ({len(result['evidence'])} items):")
        print(f"{'─'*60}")
        for ev in result["evidence"]:
            print(f"  • {ev['fact']}")
            print(f"    source: {ev['source']}, confidence: {ev['confidence']:.0%}")

    print(f"\n{'─'*60}")
    print(f"  Metrics:")
    print(f"{'─'*60}")
    print(f"  Iterations:    {result.get('iterations', 0)}")
    print(f"  Tool calls:    {result.get('tool_calls', 0)}")
    print(f"  Tokens:        {result.get('tokens', 0)}")
    print(f"  Cost:          ${result.get('cost_usd', 0):.4f}")
    print(f"  Latency:       {result.get('latency_ms', 0):.0f}ms")

    if result.get("evaluation"):
        print(f"\n{'─'*60}")
        print(f"  Evaluation:")
        print(f"{'─'*60}")
        ev = result["evaluation"]
        print(f"  Quality:       {ev['quality_score']:.1%}")
        print(f"  Correctness:   {ev['correctness']:.1%}")
        print(f"  Completeness:  {ev['completeness']:.1%}")
        print(f"  Evidence:      {ev['evidence_quality']:.1%}")
        print(f"  Clarity:       {ev['answer_clarity']:.1%}")
        print(f"  Latency pass:  {'YES' if ev['latency_pass'] else 'NO'}")
        print(f"  Cost pass:     {'YES' if ev['cost_pass'] else 'NO'}")
        print(f"  Overall pass:  {'YES' if ev['overall_pass'] else 'NO'}")

    if verbose and result.get("plan"):
        print(f"\n{'─'*60}")
        print(f"  Plan executed:")
        print(f"{'─'*60}")
        for i, step in enumerate(result["plan"]):
            print(f"  {i+1}. {step}")

    print(f"\n{'='*60}\n")


def init_database():
    """Initialize the databases."""
    print("Initializing CAMBI database...")
    init_db()
    print("CAMBI database created.")

    print("Initializing sample business database...")
    db_path = init_sample_db()
    print(f"Sample business database created at: {db_path}")


def list_tools():
    """List available tools."""
    from app.tools.registry import ToolRegistry
    registry = ToolRegistry()
    print("\nAvailable tools:")
    for name in registry.list_tools():
        tool = registry.get(name)
        print(f"  {name:12s} — {tool.description}")
    print()


def main():
    parser = argparse.ArgumentParser(description="CAMBI — Business Investigation System")
    subparsers = parser.add_subparsers(dest="command")

    # investigate
    inv_parser = subparsers.add_parser("investigate", help="Run a business investigation")
    inv_parser.add_argument("question", type=str, help="The business question to investigate")
    inv_parser.add_argument("--category", type=str, help="Question category")
    inv_parser.add_argument("--verbose", "-v", action="store_true", help="Show detailed output")

    # init-db
    subparsers.add_parser("init-db", help="Initialize databases with sample data")

    # tools
    subparsers.add_parser("tools", help="List available tools")

    args = parser.parse_args()

    if args.command == "investigate":
        investigate(args.question, args.category, args.verbose)
    elif args.command == "init-db":
        init_database()
    elif args.command == "tools":
        list_tools()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
