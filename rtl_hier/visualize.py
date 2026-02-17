from __future__ import annotations

from pathlib import Path
from typing import Any


def _ensure_plot_dependencies() -> tuple[Any, Any]:
    try:
        import networkx as nx
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise RuntimeError(
            "networkx is required for plotting. Run scripts/setup_venv.sh."
        ) from exc

    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise RuntimeError(
            "matplotlib is required for plotting. Run scripts/setup_venv.sh."
        ) from exc

    return nx, plt


def _node_color(node: Any) -> str:
    if getattr(node, "external", False):
        return "#f7c6c7"
    language = getattr(node, "language", "unknown")
    if language == "sv":
        return "#bfe3ff"
    if language == "vhdl":
        return "#c8f0d2"
    return "#e5e7eb"


def plot_hierarchy(result: Any, output_path: str, *, title: str | None = None) -> str:
    nx, plt = _ensure_plot_dependencies()

    graph = nx.DiGraph()
    node_map = result.graph.nodes

    for normalized_name, node in node_map.items():
        graph.add_node(
            normalized_name,
            label=getattr(node, "name", normalized_name),
            color=_node_color(node),
        )

    for parent, child in result.graph.edges:
        graph.add_edge(parent, child)

    if graph.number_of_nodes() == 0:
        raise ValueError("Cannot plot an empty hierarchy graph.")

    pos = nx.spring_layout(graph, seed=42)
    node_colors = [graph.nodes[node]["color"] for node in graph.nodes]
    labels = {node: graph.nodes[node]["label"] for node in graph.nodes}

    fig, ax = plt.subplots(figsize=(12, 8), dpi=120)
    nx.draw_networkx_nodes(
        graph,
        pos,
        node_color=node_colors,
        node_size=1500,
        linewidths=1.2,
        edgecolors="#1f2937",
        ax=ax,
    )
    nx.draw_networkx_edges(
        graph,
        pos,
        arrows=True,
        arrowstyle="-|>",
        arrowsize=18,
        width=1.6,
        edge_color="#4b5563",
        ax=ax,
    )
    nx.draw_networkx_labels(graph, pos, labels=labels, font_size=9, ax=ax)

    title_text = title if title else "RTL Hierarchy"
    ax.set_title(title_text, fontsize=14)
    ax.axis("off")
    fig.tight_layout()

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, format=output.suffix.lstrip(".") or "png")
    plt.close(fig)
    return str(output)
