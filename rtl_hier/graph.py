from __future__ import annotations

from collections import defaultdict
from types import SimpleNamespace


def find_duplicates(definitions: list[dict]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for definition in definitions:
        grouped[definition["normalized_name"]].append(definition)
    return {name: defs for name, defs in grouped.items() if len(defs) > 1}


def build_graph(
    definitions: list[dict],
    instantiations: list[dict],
    views: list[dict] | None = None,
) -> tuple[SimpleNamespace, list[dict], list[dict]]:
    view_target_by_name: dict[str, str] = {}
    if views:
        for view in views:
            view_target_by_name[view["normalized_name"]] = view["target_normalized_name"]

    node_index: dict[str, dict] = {}
    definition_language: dict[str, str] = {}

    for definition in definitions:
        normalized_name = definition["normalized_name"]
        definition_language[normalized_name] = definition["language"]
        node_index[normalized_name] = {
            "name": definition["name"],
            "normalized_name": normalized_name,
            "kind": definition["kind"],
            "language": definition["language"],
            "file": definition["file"],
            "defined": True,
            "external": False,
            "children": set(),
            "parents": set(),
        }

    unresolved: list[dict] = []
    resolved_instantiations: list[dict] = []
    edge_set: set[tuple[str, str]] = set()

    for instantiation in instantiations:
        parent_name = instantiation["parent_normalized_name"]
        original_child_name = instantiation["target_normalized_name"]
        child_name = original_child_name

        mapped_via_view = False
        view_name = instantiation.get("view_normalized_name")
        if instantiation["language"] == "vhdl" and view_name:
            view_target = view_target_by_name.get(view_name)
            if (
                definition_language.get(parent_name) == "vhdl"
                and view_target
                and definition_language.get(view_target) == "vhdl"
            ):
                child_name = view_target
                mapped_via_view = True

        if parent_name not in node_index:
            node_index[parent_name] = {
                "name": instantiation["parent_name"],
                "normalized_name": parent_name,
                "kind": "unknown_parent",
                "language": instantiation["language"],
                "file": instantiation["file"],
                "defined": False,
                "external": True,
                "children": set(),
                "parents": set(),
            }

        child_defined = child_name in node_index
        if not child_defined:
            node_index[child_name] = {
                "name": instantiation["target_name"] if not mapped_via_view else child_name,
                "normalized_name": child_name,
                "kind": "external_reference",
                "language": "unknown",
                "file": None,
                "defined": False,
                "external": True,
                "children": set(),
                "parents": set(),
            }
            unresolved.append(
                {
                    "parent_name": instantiation["parent_name"],
                    "parent_normalized_name": parent_name,
                    "target_name": instantiation["target_name"],
                    "target_normalized_name": original_child_name,
                    "mapped_target_normalized_name": child_name,
                    "kind": instantiation["kind"],
                    "file": instantiation["file"],
                    "language": instantiation["language"],
                    "mapped_via_view": mapped_via_view,
                }
            )

        node_index[parent_name]["children"].add(child_name)
        node_index[child_name]["parents"].add(parent_name)
        edge_set.add((parent_name, child_name))

        resolved_record = dict(instantiation)
        resolved_record["target_normalized_name"] = original_child_name
        resolved_record["mapped_target_normalized_name"] = child_name
        resolved_record["mapped_via_view"] = mapped_via_view
        resolved_record["resolved"] = child_defined
        resolved_instantiations.append(resolved_record)

    serializable_nodes: dict[str, SimpleNamespace] = {}
    for normalized_name, node in sorted(node_index.items()):
        serializable_nodes[normalized_name] = SimpleNamespace(
            name=node["name"],
            normalized_name=normalized_name,
            kind=node["kind"],
            language=node["language"],
            file=node["file"],
            defined=node["defined"],
            external=node["external"],
            children=sorted(node["children"]),
            parents=sorted(node["parents"]),
        )

    roots = sorted(
        name for name, node in serializable_nodes.items() if len(node.parents) == 0
    )
    leaves = sorted(
        name for name, node in serializable_nodes.items() if len(node.children) == 0
    )

    graph = SimpleNamespace(
        nodes=serializable_nodes,
        edges=sorted(edge_set),
        roots=roots,
        leaves=leaves,
    )

    return graph, unresolved, resolved_instantiations
