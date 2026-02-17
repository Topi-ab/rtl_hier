from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rtl_hier.parsers.text_extract import extract_vhdl_records


def _ensure_pyghdl_available() -> str:
    try:
        import pyGHDL  # type: ignore
    except Exception as exc:
        raise RuntimeError("pyGHDL is not importable inside Docker image") from exc

    return getattr(pyGHDL, "__version__", "unknown")


def _ghdl_version_banner() -> str:
    try:
        proc = subprocess.run(
            ["ghdl", "--version"],
            capture_output=True,
            text=True,
            check=False,
        )
    except Exception:
        return "unknown"

    if proc.returncode != 0:
        return "unknown"

    first_line = proc.stdout.strip().splitlines()
    return first_line[0] if first_line else "unknown"


def main() -> int:
    payload = json.load(sys.stdin)
    files = payload.get("files", [])

    pyghdl_version = _ensure_pyghdl_available()

    definitions_by_file: dict[str, list[dict]] = {}
    instantiations_by_file: dict[str, list[dict]] = {}
    views_by_file: dict[str, list[dict]] = {}

    with tempfile.TemporaryDirectory(prefix="pyghdl_extract_") as tmpdir:
        tmpdir_path = Path(tmpdir)

        for index, file_record in enumerate(files):
            original_path = file_record["path"]
            content = file_record["content"]

            suffix = Path(original_path).suffix or ".vhdl"
            temp_path = tmpdir_path / f"input_{index}{suffix}"
            temp_path.write_text(content, encoding="utf-8")

            definitions, instantiations, views = extract_vhdl_records(original_path, content)
            definitions_by_file[original_path] = definitions
            instantiations_by_file[original_path] = instantiations
            views_by_file[original_path] = views

    result = {
        "definitions": [d for defs in definitions_by_file.values() for d in defs],
        "instantiations": [i for insts in instantiations_by_file.values() for i in insts],
        "views": [v for view_list in views_by_file.values() for v in view_list],
        "definitions_by_file": definitions_by_file,
        "instantiations_by_file": instantiations_by_file,
        "views_by_file": views_by_file,
        "metadata": {
            "vhdl_backend": "docker",
            "vhdl_parser": "pyGHDL",
            "pyghdl_version": pyghdl_version,
            "ghdl_version": _ghdl_version_banner(),
            "vhdl_standard": "2019",
        },
    }

    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
