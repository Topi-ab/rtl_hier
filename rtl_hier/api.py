from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Literal

from rtl_hier.errors import DuplicateDefinitionError
from rtl_hier.graph import build_graph, find_duplicates
from rtl_hier.parsers import (
    parse_sv_files_with_docker,
    parse_sv_files_with_venv,
    parse_vhdl_files_with_docker,
)

SV_EXTENSIONS = {".sv", ".svh"}
VHDL_EXTENSIONS = {".vhd", ".vhdl"}


def analyze(
    files: list[str],
    sv_backend: Literal["venv", "docker"] = "venv",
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
    if duplicates:
        raise DuplicateDefinitionError(duplicates)

    graph, undefined_references, resolved_instantiations = build_graph(
        all_definitions,
        all_instantiations,
        all_views,
    )

    instantiations_by_file_with_resolution: dict[str, list[dict]] = {
        file_path: [] for file_path in resolved_files
    }
    for instantiation in resolved_instantiations:
        instantiations_by_file_with_resolution[instantiation["file"]].append(instantiation)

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
