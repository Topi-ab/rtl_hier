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
        from matplotlib.patches import FancyArrowPatch, Rectangle
    except Exception as exc:  # pragma: no cover - runtime dependency guard
        raise RuntimeError(
            "matplotlib is required for plotting. Run scripts/setup_venv.sh."
        ) from exc

    return nx, (plt, FancyArrowPatch, Rectangle)


def _node_color(node: Any) -> str:
    if getattr(node, "external", False):
        return "#f7c6c7"
    language = getattr(node, "language", "unknown")
    if language == "sv":
        return "#bfe3ff"
    if language == "vhdl":
        return "#c8f0d2"
    return "#e5e7eb"


def _top_down_layout(nx: Any, graph: Any) -> dict[str, tuple[float, float]]:
    from collections import deque

    if graph.number_of_nodes() == 1:
        only = next(iter(graph.nodes))
        return {only: (0.0, 0.0)}

    indegree = {node: graph.in_degree(node) for node in graph.nodes}
    roots = sorted(node for node, degree in indegree.items() if degree == 0)
    if not roots:
        roots = sorted(graph.nodes)

    # For tree/forest-shaped graphs (which instance-expanded hierarchy usually is),
    # place subtrees contiguously to avoid edge crossings.
    if max(indegree.values(), default=0) <= 1:
        x_step = 1.35
        y_step = 1.9
        x_cursor = 0.0
        positions: dict[str, tuple[float, float]] = {}

        def ordered_children(node: str) -> list[str]:
            return sorted(
                graph.successors(node),
                key=lambda child: graph.nodes[child].get("label", child),
            )

        def place(node: str, depth: int, path: set[str]) -> float:
            nonlocal x_cursor

            if node in path:
                if node not in positions:
                    positions[node] = (x_cursor, -float(depth) * y_step)
                    x_cursor += x_step
                return positions[node][0]

            children = [child for child in ordered_children(node) if child not in path]
            if not children:
                x_pos = x_cursor
                x_cursor += x_step
            else:
                child_x = [place(child, depth + 1, path | {node}) for child in children]
                x_pos = sum(child_x) / len(child_x)

            positions[node] = (x_pos, -float(depth) * y_step)
            return x_pos

        for index, root in enumerate(roots):
            place(root, 0, set())
            if index < len(roots) - 1:
                x_cursor += x_step * 0.8

        unresolved = [node for node in sorted(graph.nodes) if node not in positions]
        for node in unresolved:
            place(node, 0, set())

        return positions

    # Generic fallback for non-tree directed graphs.
    levels: dict[str, int] = {node: 0 for node in roots}
    indegree_work = dict(indegree)
    queue: deque[str] = deque(roots)

    while queue:
        parent = queue.popleft()
        parent_level = levels.get(parent, 0)
        for child in sorted(graph.successors(parent)):
            levels[child] = max(levels.get(child, 0), parent_level + 1)
            indegree_work[child] -= 1
            if indegree_work[child] == 0:
                queue.append(child)

    unresolved = [node for node in sorted(graph.nodes) if node not in levels]
    if unresolved:
        start_level = (max(levels.values()) + 1) if levels else 0
        for offset, seed in enumerate(unresolved):
            if seed in levels:
                continue
            levels[seed] = start_level + offset
            stack = [seed]
            while stack:
                node = stack.pop()
                node_level = levels[node]
                for child in sorted(graph.successors(node)):
                    candidate = node_level + 1
                    if candidate > levels.get(child, -1):
                        levels[child] = candidate
                        stack.append(child)

    nodes_by_level: dict[int, list[str]] = {}
    for node, level in levels.items():
        nodes_by_level.setdefault(level, []).append(node)

    positions: dict[str, tuple[float, float]] = {}
    for level, nodes in sorted(nodes_by_level.items()):
        ordered_nodes = sorted(nodes, key=lambda n: graph.nodes[n].get("label", n))
        count = len(ordered_nodes)
        if count == 1:
            x_values = [0.0]
        else:
            center = (count - 1) / 2.0
            x_values = [index - center for index in range(count)]
        for x_value, node in zip(x_values, ordered_nodes):
            positions[node] = (x_value * 1.35, -float(level) * 1.9)

    return positions


def _build_instance_plot_graph(nx: Any, result: Any) -> Any:
    source_nodes: dict[str, Any] = result.graph.nodes
    plot_graph = nx.DiGraph()
    instance_index = 0

    def create_instance(base_name: str) -> str:
        nonlocal instance_index
        instance_index += 1
        source = source_nodes[base_name]
        instance_id = f"{base_name}::{instance_index}"
        plot_graph.add_node(
            instance_id,
            base_name=base_name,
            label=getattr(source, "name", base_name),
            color=_node_color(source),
        )
        return instance_id

    def expand(base_name: str, parent_instance: str | None, path: set[str]) -> None:
        instance_id = create_instance(base_name)
        if parent_instance is not None:
            plot_graph.add_edge(parent_instance, instance_id)

        if base_name in path:
            return

        next_path = set(path)
        next_path.add(base_name)

        for child_name in sorted(getattr(source_nodes[base_name], "children", [])):
            if child_name not in source_nodes:
                continue
            expand(child_name, instance_id, next_path)

    roots = list(getattr(result.graph, "roots", []))
    if not roots:
        roots = sorted(source_nodes.keys())

    for root_name in sorted(roots):
        if root_name in source_nodes:
            expand(root_name, None, set())

    if plot_graph.number_of_nodes() == 0:
        for node_name in sorted(source_nodes.keys()):
            create_instance(node_name)

    return plot_graph


def _display_size_to_data_size(ax: Any, width_px: float, height_px: float) -> tuple[float, float]:
    inverse = ax.transData.inverted()
    x0, y0 = inverse.transform((0.0, 0.0))
    x1, y1 = inverse.transform((width_px, height_px))
    return abs(x1 - x0), abs(y1 - y0)


def plot_hierarchy(result: Any, output_path: str, *, title: str | None = None) -> str:
    nx, mpl_tools = _ensure_plot_dependencies()
    plt, FancyArrowPatch, Rectangle = mpl_tools

    graph = _build_instance_plot_graph(nx, result)

    if graph.number_of_nodes() == 0:
        raise ValueError("Cannot plot an empty hierarchy graph.")

    pos = _top_down_layout(nx, graph)
    labels = {node: graph.nodes[node]["label"] for node in graph.nodes}

    fig, ax = plt.subplots(figsize=(12, 8), dpi=120)
    node_patches: dict[str, Any] = {}
    node_widths: dict[str, float] = {}
    node_heights: dict[str, float] = {}

    all_x = [point[0] for point in pos.values()]
    all_y = [point[1] for point in pos.values()]
    ax.set_xlim(min(all_x) - 3.0, max(all_x) + 3.0)
    ax.set_ylim(min(all_y) - 3.0, max(all_y) + 3.0)

    text_artists: dict[str, Any] = {}
    for node in graph.nodes:
        x_pos, y_pos = pos[node]
        text_artists[node] = ax.text(
            x_pos,
            y_pos,
            labels[node],
            fontsize=9,
            ha="center",
            va="center",
            zorder=3,
            color="#111827",
        )

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()

    for node in graph.nodes:
        x_pos, y_pos = pos[node]
        label_bbox = text_artists[node].get_window_extent(renderer=renderer)
        text_width_data, text_height_data = _display_size_to_data_size(
            ax,
            label_bbox.width,
            label_bbox.height,
        )
        node_width = max(0.9, text_width_data + 0.42)
        node_height = max(0.5, text_height_data + 0.26)
        node_widths[node] = node_width
        node_heights[node] = node_height
        patch = Rectangle(
            (x_pos - node_width / 2.0, y_pos - node_height / 2.0),
            node_width,
            node_height,
            facecolor=graph.nodes[node]["color"],
            edgecolor="#1f2937",
            linewidth=1.2,
            zorder=2,
        )
        ax.add_patch(patch)
        node_patches[node] = patch

    for parent, child in graph.edges:
        level_delta = abs((pos[parent][1] - pos[child][1]) / 1.9)
        if level_delta > 1.0:
            bend = 0.14 if f"{parent}->{child}" < f"{child}->{parent}" else -0.14
        else:
            bend = 0.0

        arrow = FancyArrowPatch(
            posA=pos[parent],
            posB=pos[child],
            patchA=node_patches[parent],
            patchB=node_patches[child],
            arrowstyle="-|>",
            mutation_scale=20,
            linewidth=1.7,
            color="#4b5563",
            connectionstyle=f"arc3,rad={bend}",
            shrinkA=0,
            shrinkB=0,
            zorder=4,
        )
        ax.add_patch(arrow)

    title_text = title if title else "RTL Hierarchy"
    ax.set_title(title_text, fontsize=14)
    all_x_left = [pos[node][0] - (node_widths[node] / 2.0) for node in graph.nodes]
    all_x_right = [pos[node][0] + (node_widths[node] / 2.0) for node in graph.nodes]
    all_y_bottom = [pos[node][1] - (node_heights[node] / 2.0) for node in graph.nodes]
    all_y_top = [pos[node][1] + (node_heights[node] / 2.0) for node in graph.nodes]
    x_padding = 0.65
    y_padding = 0.75
    ax.set_xlim(min(all_x_left) - x_padding, max(all_x_right) + x_padding)
    ax.set_ylim(min(all_y_bottom) - y_padding, max(all_y_top) + y_padding)
    ax.axis("off")
    fig.tight_layout()

    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, format=output.suffix.lstrip(".") or "png")
    plt.close(fig)
    return str(output)
