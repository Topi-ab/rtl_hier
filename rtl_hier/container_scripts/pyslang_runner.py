from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Callable

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rtl_hier.parsers.sv_ast import extract_sv_records_from_tree


def _resolve_syntax_tree_loader() -> Callable[[str], object]:
    try:
        from pyslang import SyntaxTree
    except Exception as exc:
        raise RuntimeError("pyslang is not importable inside Docker image") from exc

    if hasattr(SyntaxTree, "fromFile"):
        return getattr(SyntaxTree, "fromFile")
    if hasattr(SyntaxTree, "from_file"):
        return getattr(SyntaxTree, "from_file")

    raise RuntimeError("Unsupported pyslang API in Docker: missing fromFile/from_file")


def main() -> int:
    payload = json.load(sys.stdin)
    files = payload.get("files", [])

    definitions_by_file: dict[str, list[dict]] = {}
    instantiations_by_file: dict[str, list[dict]] = {}

    load_tree = _resolve_syntax_tree_loader()

    with tempfile.TemporaryDirectory(prefix="pyslang_extract_") as tmpdir:
        tmpdir_path = Path(tmpdir)

        for index, file_record in enumerate(files):
            original_path = file_record["path"]
            content = file_record["content"]

            suffix = Path(original_path).suffix or ".sv"
            temp_path = tmpdir_path / f"input_{index}{suffix}"
            temp_path.write_text(content, encoding="utf-8")

            try:
                tree = load_tree(str(temp_path))
            except Exception as exc:
                raise RuntimeError(f"pyslang failed to parse '{original_path}': {exc}") from exc

            definitions, instantiations = extract_sv_records_from_tree(original_path, tree)
            definitions_by_file[original_path] = definitions
            instantiations_by_file[original_path] = instantiations

    result = {
        "definitions": [d for defs in definitions_by_file.values() for d in defs],
        "instantiations": [i for insts in instantiations_by_file.values() for i in insts],
        "definitions_by_file": definitions_by_file,
        "instantiations_by_file": instantiations_by_file,
        "metadata": {
            "sv_backend": "docker",
            "sv_parser": "pyslang",
        },
    }

    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
