#!/usr/bin/env python3
from __future__ import annotations

import argparse
from pathlib import Path

from rtl_hier import DuplicateDefinitionError, analyze, plot_hierarchy

SUPPORTED_EXTENSIONS = {".sv", ".svh", ".vhd", ".vhdl"}
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = PROJECT_ROOT / "tests" / "data"


def _case_files(case_name: str) -> list[str]:
    case_dir = DATA_ROOT / case_name
    if not case_dir.exists():
        raise FileNotFoundError(f"Case directory not found: {case_dir}")
    return [
        str(path.resolve())
        for path in sorted(case_dir.iterdir())
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]


def _run_case(case_name: str, sv_backend: str, output_dir: Path) -> str:
    files = _case_files(case_name)
    result = analyze(files, sv_backend=sv_backend)
    image_path = output_dir / f"{case_name}.png"
    generated = plot_hierarchy(
        result,
        str(image_path),
        title=f"{case_name} (sv_backend={sv_backend})",
    )
    print(f"[ok] {case_name}: {generated}")
    print(f"     roots={result.graph.roots} edges={len(result.graph.edges)}")
    return generated


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run hierarchy analysis test cases and plot hierarchy graphs."
    )
    parser.add_argument(
        "--case",
        choices=["all", "sv_top_case", "vhdl_top_case"],
        default="all",
        help="Which case to run and plot.",
    )
    parser.add_argument(
        "--sv-backend",
        choices=["venv", "docker"],
        default="venv",
        help="Backend used for SystemVerilog parsing.",
    )
    parser.add_argument(
        "--output-dir",
        default=str((PROJECT_ROOT / "plots").resolve()),
        help="Directory to write PNG outputs.",
    )
    parser.add_argument(
        "--check-duplicate-case",
        action="store_true",
        help="Also validate that duplicate_case raises DuplicateDefinitionError.",
    )
    args = parser.parse_args()

    output_dir = Path(args.output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    cases = ["sv_top_case", "vhdl_top_case"] if args.case == "all" else [args.case]
    for case_name in cases:
        _run_case(case_name, args.sv_backend, output_dir)

    if args.check_duplicate_case:
        try:
            analyze(_case_files("duplicate_case"), sv_backend=args.sv_backend)
        except DuplicateDefinitionError:
            print("[ok] duplicate_case: DuplicateDefinitionError raised as expected")
        else:
            raise RuntimeError("duplicate_case did not raise DuplicateDefinitionError")

    print(f"Plots written to: {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
