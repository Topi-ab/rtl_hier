from __future__ import annotations

from collections import defaultdict, deque
from pathlib import Path
from types import SimpleNamespace
from typing import Literal

from rtl_hier.errors import DuplicateDefinitionError
from rtl_hier.graph import build_graph, find_duplicates
from rtl_hier.normalize import normalize_name
from rtl_hier.parsers import (
    parse_sv_files_with_docker,
    parse_sv_files_with_venv,
    parse_vhdl_files_with_docker,
)

SV_EXTENSIONS = {".sv", ".svh"}
VHDL_EXTENSIONS = {".vhd", ".vhdl"}


def _resolve_reachable_child(
    instantiation: dict,
    parent_name: str,
    view_target_by_name: dict[str, str],
    definition_languages: dict[str, set[str]],
) -> str:
    child_name = instantiation["target_normalized_name"]

    if instantiation.get("language") != "vhdl":
        return child_name

    view_name = instantiation.get("view_normalized_name")
    if not view_name:
        return child_name

    view_target = view_target_by_name.get(view_name)
    if not view_target:
        return child_name

    parent_languages = definition_languages.get(parent_name, set())
    target_languages = definition_languages.get(view_target, set())

    if "vhdl" in parent_languages and ("vhdl" in target_languages or not target_languages):
        return view_target
    return child_name


def _reachable_names_from_top(
    top_normalized_name: str,
    definitions: list[dict],
    instantiations: list[dict],
    views: list[dict],
) -> set[str]:
    definition_languages: dict[str, set[str]] = defaultdict(set)
    for definition in definitions:
        definition_languages[definition["normalized_name"]].add(definition["language"])

    view_target_by_name = {
        view["normalized_name"]: view["target_normalized_name"] for view in views
    }

    instantiations_by_parent: dict[str, list[dict]] = defaultdict(list)
    for instantiation in instantiations:
        instantiations_by_parent[instantiation["parent_normalized_name"]].append(instantiation)

    reachable: set[str] = set()
    queue: deque[str] = deque([top_normalized_name])
    while queue:
        parent_name = queue.popleft()
        if parent_name in reachable:
            continue
        reachable.add(parent_name)

        for instantiation in instantiations_by_parent.get(parent_name, []):
            child_name = _resolve_reachable_child(
                instantiation,
                parent_name,
                view_target_by_name,
                definition_languages,
            )
            if child_name not in reachable:
                queue.append(child_name)

    return reachable


def _group_records_by_file(records: list[dict], files: list[str]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = {file_path: [] for file_path in files}
    for record in records:
        file_path = record.get("file")
        if file_path in grouped:
            grouped[file_path].append(record)
    return grouped


def analyze(
    files: list[str],
    sv_backend: Literal["venv", "docker"] = "venv",
    top: str | None = None,
) -> SimpleNamespace:
    if sv_backend not in {"venv", "docker"}:
        raise ValueError("sv_backend must be 'venv' or 'docker'.")

    if not files:
        raise ValueError("'files' must be a non-empty list of file paths.")

    resolved_files: list[str] = []
    for file_path in files:
        resolved = str(Path(file_path).resolve())
        if not Path(resolved).is_file():
            raise FileNotFoundError(f"Input file not found: {resolved}")
        resolved_files.append(resolved)

    sv_files: list[str] = []
    vhdl_files: list[str] = []

    for file_path in resolved_files:
        suffix = Path(file_path).suffix.lower()
        if suffix in SV_EXTENSIONS:
            sv_files.append(file_path)
            continue
        if suffix in VHDL_EXTENSIONS:
            vhdl_files.append(file_path)
            continue
        raise ValueError(
            f"Unsupported extension for '{file_path}'. Supported: {sorted(SV_EXTENSIONS | VHDL_EXTENSIONS)}"
        )

    definitions_by_file: dict[str, list[dict]] = {path: [] for path in resolved_files}
    instantiations_by_file: dict[str, list[dict]] = {path: [] for path in resolved_files}
    views_by_file: dict[str, list[dict]] = {path: [] for path in resolved_files}

    all_definitions: list[dict] = []
    all_instantiations: list[dict] = []
    all_views: list[dict] = []

    metadata = {
        "sv_backend": sv_backend,
        "vhdl_backend": "docker",
        "vhdl_parser": "pyGHDL",
        "pyghdl_image": "ghdl/ghdl:6.0.0-dev-gcc-ubuntu-24.04",
        "pyghdl_commit": "bababe6b1",
    }

    if sv_files:
        sv_result = (
            parse_sv_files_with_venv(sv_files)
            if sv_backend == "venv"
            else parse_sv_files_with_docker(sv_files)
        )

        for file_path, defs in sv_result["definitions_by_file"].items():
            definitions_by_file[file_path].extend(defs)
        for file_path, instantiations in sv_result["instantiations_by_file"].items():
            instantiations_by_file[file_path].extend(instantiations)

        all_definitions.extend(sv_result["definitions"])
        all_instantiations.extend(sv_result["instantiations"])
        metadata.update(sv_result.get("metadata", {}))

    if vhdl_files:
        vhdl_result = parse_vhdl_files_with_docker(vhdl_files)
        for file_path, defs in vhdl_result["definitions_by_file"].items():
            definitions_by_file[file_path].extend(defs)
        for file_path, instantiations in vhdl_result["instantiations_by_file"].items():
            instantiations_by_file[file_path].extend(instantiations)
        for file_path, views in vhdl_result["views_by_file"].items():
            views_by_file[file_path].extend(views)

        all_definitions.extend(vhdl_result["definitions"])
        all_instantiations.extend(vhdl_result["instantiations"])
        all_views.extend(vhdl_result["views"])
        metadata.update(vhdl_result.get("metadata", {}))

    duplicates = find_duplicates(all_definitions)
    definitions_for_graph = all_definitions
    instantiations_for_graph = all_instantiations
    views_for_graph = all_views

    if top is None:
        if duplicates:
            raise DuplicateDefinitionError(duplicates)
    else:
        top_normalized_name = normalize_name(top, strip_vhdl_library=True)
        metadata["top_name"] = top
        metadata["top_normalized_name"] = top_normalized_name

        definitions_by_name: dict[str, list[dict]] = defaultdict(list)
        for definition in all_definitions:
            definitions_by_name[definition["normalized_name"]].append(definition)

        if top_normalized_name not in definitions_by_name:
            raise ValueError(f"Top '{top}' was not found in provided files.")

        reachable_names = _reachable_names_from_top(
            top_normalized_name,
            all_definitions,
            all_instantiations,
            all_views,
        )

        blocking_duplicates = {
            name: definitions
            for name, definitions in duplicates.items()
            if name in reachable_names
        }
        if blocking_duplicates:
            raise DuplicateDefinitionError(blocking_duplicates)

        definitions_for_graph = [
            definition
            for definition in all_definitions
            if definition["normalized_name"] in reachable_names
        ]
        instantiations_for_graph = [
            instantiation
            for instantiation in all_instantiations
            if instantiation["parent_normalized_name"] in reachable_names
        ]
        used_view_names = {
            instantiation.get("view_normalized_name")
            for instantiation in instantiations_for_graph
            if instantiation.get("view_normalized_name")
        }
        views_for_graph = [
            view
            for view in all_views
            if view["normalized_name"] in used_view_names
            or view["target_normalized_name"] in reachable_names
        ]

    graph, undefined_references, resolved_instantiations = build_graph(
        definitions_for_graph,
        instantiations_for_graph,
        views_for_graph,
    )

    definitions_by_file = _group_records_by_file(definitions_for_graph, resolved_files)
    views_by_file = _group_records_by_file(views_for_graph, resolved_files)
    instantiations_by_file_with_resolution = _group_records_by_file(
        resolved_instantiations,
        resolved_files,
    )

    for instantiation in resolved_instantiations:
        if instantiation["file"] not in instantiations_by_file_with_resolution:
            instantiations_by_file_with_resolution[instantiation["file"]] = [instantiation]

    return SimpleNamespace(
        definitions_by_file={
            file_path: [SimpleNamespace(**record) for record in records]
            for file_path, records in definitions_by_file.items()
        },
        views_by_file={
            file_path: [SimpleNamespace(**record) for record in records]
            for file_path, records in views_by_file.items()
        },
        instantiations_by_file={
            file_path: [SimpleNamespace(**record) for record in records]
            for file_path, records in instantiations_by_file_with_resolution.items()
        },
        graph=graph,
        duplicates={},
        undefined_references=[SimpleNamespace(**record) for record in undefined_references],
        metadata=SimpleNamespace(**metadata),
    )
