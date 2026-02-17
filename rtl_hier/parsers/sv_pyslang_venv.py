from __future__ import annotations

from pathlib import Path
from typing import Callable

from rtl_hier.parsers.text_extract import extract_sv_records


def _resolve_syntax_tree_loader() -> Callable[[str], object]:
    try:
        from pyslang import SyntaxTree
    except Exception as exc:  # pragma: no cover - exercised in runtime env
        raise RuntimeError(
            "pyslang is not available in the current Python environment. "
            "Run scripts/setup_venv.sh first."
        ) from exc

    if hasattr(SyntaxTree, "fromFile"):
        return getattr(SyntaxTree, "fromFile")
    if hasattr(SyntaxTree, "from_file"):
        return getattr(SyntaxTree, "from_file")

    raise RuntimeError("Unsupported pyslang API: missing SyntaxTree.fromFile/from_file")


def parse_sv_files_with_venv(files: list[str]) -> dict:
    load_tree = _resolve_syntax_tree_loader()

    definitions_by_file: dict[str, list[dict]] = {file_path: [] for file_path in files}
    instantiations_by_file: dict[str, list[dict]] = {file_path: [] for file_path in files}

    for file_path in files:
        path_obj = Path(file_path)
        try:
            load_tree(str(path_obj))
        except Exception as exc:
            raise RuntimeError(f"pyslang failed to parse '{file_path}': {exc}") from exc

        text = path_obj.read_text(encoding="utf-8")
        definitions, instantiations = extract_sv_records(file_path, text)
        definitions_by_file[file_path].extend(definitions)
        instantiations_by_file[file_path].extend(instantiations)

    all_definitions = [d for defs in definitions_by_file.values() for d in defs]
    all_instantiations = [i for insts in instantiations_by_file.values() for i in insts]

    return {
        "definitions": all_definitions,
        "instantiations": all_instantiations,
        "definitions_by_file": definitions_by_file,
        "instantiations_by_file": instantiations_by_file,
        "metadata": {
            "sv_backend": "venv",
            "sv_parser": "pyslang",
        },
    }
