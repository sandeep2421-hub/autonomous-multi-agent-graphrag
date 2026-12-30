"""CLI entry point for the GraphRAG engine.

Usage:
    python main.py ingest --text "..." --id doc1
    python main.py ingest --file path/to/doc.txt --id doc1
    python main.py ask    --id doc1 --question "Who reported the issue?"
    python main.py chat   --id doc1
    python main.py export --id doc1 --format mermaid --output graph.mmd

Run from the `src/` directory so the local packages resolve.
"""
from __future__ import annotations

import argparse
import os
import sys

# Ensure the directory containing this file (src/) is importable as a package root.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from langchain_core.messages import AIMessage, HumanMessage  # noqa: E402
from rich.console import Console  # noqa: E402

from graph.neo4j_client import Neo4jClient  # noqa: E402
from graph_export import export_graph_json, export_graph_mermaid  # noqa: E402
from orchestrator import answer_question, ingest_document  # noqa: E402

_console = Console()


def _read_text(args: argparse.Namespace) -> str:
    if args.file:
        with open(args.file, "r", encoding="utf-8") as fh:
            return fh.read()
    if args.text:
        return args.text
    return ""


def _cmd_ingest(args: argparse.Namespace) -> int:
    text = _read_text(args)
    if not text.strip():
        _console.print("[red]No text provided (use --text or --file).[/red]")
        return 2
    _console.print(f"[cyan]Ingesting doc '{args.id}'...[/cyan]")
    state = ingest_document(text, doc_id=args.id)
    if state.get("error"):
        _console.print(f"[yellow]Completed with issues:[/yellow] {state['error']}")
    _console.print(f"[green]Category:[/green] {state.get('doc_category')}")
    _console.print(f"[green]Sentiment:[/green] {state.get('sentiment_label')} ({state.get('sentiment_score')})")
    _console.print(f"[green]Entities:[/green] {len(state.get('entities', []))}")
    _console.print(f"[green]Relationships:[/green] {len(state.get('relationships', []))}")
    _console.print(f"[green]Summary:[/green] {state.get('abstractive_summary')}")
    return 0


def _cmd_ask(args: argparse.Namespace) -> int:
    if not args.question.strip():
        _console.print("[red]No question provided (use --question).[/red]")
        return 2
    _console.print(f"[cyan]Answering:[/cyan] {args.question}")
    state = answer_question(args.question, doc_id=args.id)
    if state.get("error"):
        _console.print(f"[yellow]QA notes:[/yellow] {state['error']}")
    _console.print(f"[green]Answer:[/green]\n{state.get('answer')}")
    return 0


def _cmd_chat(args: argparse.Namespace) -> int:
    _console.print(f"[cyan]Interactive chat for doc '{args.id}' (type 'exit' or 'quit' to stop).[/cyan]")
    history: list[HumanMessage | AIMessage] = []
    while True:
        try:
            question = _console.input("\n[bold]You>[/bold] ").strip()
        except (EOFError, KeyboardInterrupt):
            _console.print("\n[cyan]Exiting chat.[/cyan]")
            return 0
        if not question:
            continue
        if question.lower() in {"exit", "quit"}:
            return 0
        state = answer_question(question, doc_id=args.id, prior_state={"messages": history[-6:]})
        if state.get("error"):
            _console.print(f"[yellow]QA notes:[/yellow] {state['error']}")
        answer = state.get("answer") or ""
        _console.print(f"[green]Assistant>[/green] {answer}")
        history.append(HumanMessage(content=question))
        history.append(AIMessage(content=answer))


def _cmd_export(args: argparse.Namespace) -> int:
    client = Neo4jClient()
    try:
        graph = client.get_document_graph(args.id)
    finally:
        client.close()

    output = export_graph_mermaid(graph) if args.format == "mermaid" else export_graph_json(graph)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(output + "\n")
        _console.print(f"[green]Exported {args.format} graph for '{args.id}' to {args.output}[/green]")
    else:
        print(output)
    return 0


def cli(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Autonomous Multi-Agent GraphRAG Engine")
    sub = parser.add_subparsers(dest="command", required=True)

    p_ing = sub.add_parser("ingest", help="Ingest a document through the agent pipeline")
    p_ing.add_argument("--text", help="Raw document text")
    p_ing.add_argument("--file", help="Path to a text file")
    p_ing.add_argument("--id", default="doc", help="Document ID")
    p_ing.set_defaults(func=_cmd_ingest)

    p_ask = sub.add_parser("ask", help="Ask a question against an ingested document")
    p_ask.add_argument("--id", default="doc", help="Document ID to query")
    p_ask.add_argument("--question", required=True, help="The question to answer")
    p_ask.set_defaults(func=_cmd_ask)

    p_chat = sub.add_parser("chat", help="Start an interactive Q&A session for a document")
    p_chat.add_argument("--id", default="doc", help="Document ID to chat against")
    p_chat.set_defaults(func=_cmd_chat)

    p_exp = sub.add_parser("export", help="Export a document's knowledge graph")
    p_exp.add_argument("--id", default="doc", help="Document ID to export")
    p_exp.add_argument("--format", choices=("json", "mermaid"), default="mermaid", help="Output format")
    p_exp.add_argument("--output", help="Optional output file path (prints to stdout if omitted)")
    p_exp.set_defaults(func=_cmd_export)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(cli())
