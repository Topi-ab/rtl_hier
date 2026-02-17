from __future__ import annotations

from typing import Iterable

from rtl_hier.normalize import normalize_name


def _iter_children(node: object) -> Iterable[object]:
    try:
        iterator = iter(node)  # type: ignore[arg-type]
    except TypeError:
        return

    for child in iterator:
        if type(child).__name__ == "Token":
            continue
        yield child


def _collect_hierarchy_instantiations(node: object, out: list[object]) -> None:
    if type(node).__name__ == "HierarchyInstantiationSyntax":
        out.append(node)
        return

    for child in _iter_children(node):
        if type(child).__name__ == "ModuleDeclarationSyntax":
            continue
        _collect_hierarchy_instantiations(child, out)


def _diagnostic_summary(diagnostic: object) -> str:
    code = getattr(diagnostic, "code", "unknown")
    location = getattr(diagnostic, "location", "unknown")
    return f"{code} at {location}"


def extract_sv_records_from_tree(file_path: str, tree: object) -> tuple[list[dict], list[dict]]:
    diagnostics = list(getattr(tree, "diagnostics", []))
    if diagnostics:
        details = ", ".join(_diagnostic_summary(diag) for diag in diagnostics[:3])
        if len(diagnostics) > 3:
            details += ", ..."
        raise RuntimeError(
            f"pyslang reported {len(diagnostics)} diagnostic(s) for '{file_path}': {details}"
        )

    definitions: list[dict] = []
    instantiations: list[dict] = []

    root = getattr(tree, "root", None)
    members = getattr(root, "members", []) if root is not None else []
    for member in members:
        if type(member).__name__ != "ModuleDeclarationSyntax":
            continue

        header = getattr(member, "header", None)
        name_node = getattr(header, "name", None)
        module_name = getattr(name_node, "valueText", None)
        if not isinstance(module_name, str) or not module_name:
            continue

        module_norm = normalize_name(module_name)
        definitions.append(
            {
                "name": module_name,
                "normalized_name": module_norm,
                "kind": "sv_module",
                "language": "sv",
                "file": file_path,
            }
        )

        hierarchy_nodes: list[object] = []
        for module_item in getattr(member, "members", []):
            _collect_hierarchy_instantiations(module_item, hierarchy_nodes)

        for hierarchy_node in hierarchy_nodes:
            target_node = getattr(hierarchy_node, "type", None)
            target_name = getattr(target_node, "valueText", None)
            if not isinstance(target_name, str) or not target_name:
                continue

            instances = list(getattr(hierarchy_node, "instances", []))
            if not instances:
                instances = [None]

            for instance in instances:
                instance_name: str | None = None
                if instance is not None:
                    decl = getattr(instance, "decl", None)
                    inst_name_node = getattr(decl, "name", None)
                    candidate = getattr(inst_name_node, "valueText", None)
                    if isinstance(candidate, str) and candidate:
                        instance_name = candidate

                instantiations.append(
                    {
                        "parent_name": module_name,
                        "parent_normalized_name": module_norm,
                        "target_name": target_name,
                        "target_normalized_name": normalize_name(target_name),
                        "instance_name": instance_name,
                        "kind": "sv_instantiation",
                        "language": "sv",
                        "file": file_path,
                    }
                )

    return definitions, instantiations
