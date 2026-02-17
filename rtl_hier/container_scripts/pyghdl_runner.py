from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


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


def _worker_script_path() -> Path:
    return Path(__file__).resolve().with_name("pyghdl_file_worker.py")


def _check_vhdl_syntax(source_path: Path, original_path: str) -> None:
    proc = subprocess.run(
        ["ghdl", "-s", "--std=19", str(source_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode == 0:
        return

    detail = proc.stderr.strip()
    if not detail:
        detail = proc.stdout.strip()
    if not detail:
        detail = "unknown error"
    raise RuntimeError(f"GHDL syntax check failed for '{original_path}': {detail}")


def _contains_hierarchy_units(content: str) -> bool:
    # NOTE: pyGHDL currently hard-crashes on some valid package-view files.
    # We only run pyGHDL DOM extraction on files that can contribute hierarchy.
    return re.search(r"\b(entity|architecture)\b", content, flags=re.IGNORECASE) is not None


def _parse_single_file_with_worker(source_path: Path, original_path: str) -> dict:
    proc = subprocess.run(
        [
            sys.executable,
            str(_worker_script_path()),
            str(source_path),
            original_path,
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    if proc.returncode != 0:
        stderr = proc.stderr.strip()
        stdout = proc.stdout.strip()
        detail = stderr if stderr else stdout
        raise RuntimeError(
            f"pyGHDL worker failed for '{original_path}' (exit {proc.returncode}): {detail}"
        )

    if not proc.stdout.strip():
        raise RuntimeError(f"pyGHDL worker returned empty output for '{original_path}'")

    try:
        result = json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"pyGHDL worker returned invalid JSON for '{original_path}': {exc}; raw: {proc.stdout}"
        ) from exc

    if "error" in result:
        raise RuntimeError(f"pyGHDL parse error in '{original_path}': {result['error']}")

    for key in ("definitions", "instantiations", "views"):
        if key not in result:
            raise RuntimeError(f"pyGHDL worker response missing '{key}' for '{original_path}'")

    return result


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

            if not _contains_hierarchy_units(content):
                # Still run syntax check for non-hierarchy files, because they
                # are skipped from pyGHDL DOM extraction due known crash cases.
                _check_vhdl_syntax(temp_path, original_path)
                definitions_by_file[original_path] = []
                instantiations_by_file[original_path] = []
                views_by_file[original_path] = []
                continue

            file_result = _parse_single_file_with_worker(temp_path, original_path)
            definitions_by_file[original_path] = file_result["definitions"]
            instantiations_by_file[original_path] = file_result["instantiations"]
            views_by_file[original_path] = file_result["views"]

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
