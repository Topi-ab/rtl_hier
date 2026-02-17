from __future__ import annotations

from pathlib import Path

from rtl_hier.docker_runner import run_compose_json


def parse_vhdl_files_with_docker(files: list[str]) -> dict:
    payload = {
        "files": [
            {
                "path": file_path,
                "content": Path(file_path).read_text(encoding="utf-8"),
            }
            for file_path in files
        ]
    }
    result = run_compose_json("pyghdl", payload)

    required = {
        "definitions",
        "instantiations",
        "views",
        "definitions_by_file",
        "instantiations_by_file",
        "views_by_file",
        "metadata",
    }
    missing = required.difference(result.keys())
    if missing:
        raise RuntimeError(f"pyGHDL docker response missing keys: {sorted(missing)}")
    return result
