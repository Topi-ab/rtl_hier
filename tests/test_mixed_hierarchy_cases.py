from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from rtl_hier import DuplicateDefinitionError, analyze

TEST_DATA_ROOT = Path(__file__).resolve().parent / "data"
SUPPORTED_EXTENSIONS = {".sv", ".svh", ".vhd", ".vhdl"}


def _case_files(case_name: str) -> list[str]:
    case_dir = TEST_DATA_ROOT / case_name
    return [
        str(path.resolve())
        for path in sorted(case_dir.iterdir())
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]


def _docker_compose_available() -> bool:
    if shutil.which("docker-compose"):
        return True
    if not shutil.which("docker"):
        return False

    proc = subprocess.run(
        ["docker", "compose", "version"],
        capture_output=True,
        text=True,
        check=False,
    )
    return proc.returncode == 0


def _assert_file_links_present(result) -> None:
    for file_path, definitions in result.definitions_by_file.items():
        for definition in definitions:
            assert definition.file == file_path

    for file_path, views in result.views_by_file.items():
        for view in views:
            assert view.file == file_path

    for file_path, instantiations in result.instantiations_by_file.items():
        for instantiation in instantiations:
            assert instantiation.file == file_path


def test_sv_top_case_with_cross_language_transitions() -> None:
    result = analyze(_case_files("sv_top_case"), sv_backend="venv")

    nodes = result.graph.nodes
    assert "svtop" in nodes
    assert "bridgevhdl" in nodes
    assert "vhdlleaf" in nodes
    assert "svleaf" in nodes
    assert "unknownext" in nodes

    assert "bridgevhdl" in nodes["svtop"].children
    assert "svleaf" in nodes["svtop"].children
    assert "vhdlleaf" in nodes["bridgevhdl"].children
    assert "svleaf" in nodes["bridgevhdl"].children

    assert "svtop" in nodes["bridgevhdl"].parents
    assert "svtop" in nodes["svleaf"].parents
    assert "bridgevhdl" in nodes["svleaf"].parents
    assert nodes["unknownext"].external is True

    assert any(ref.target_normalized_name == "unknownext" for ref in result.undefined_references)
    _assert_file_links_present(result)


@pytest.mark.skipif(not _docker_compose_available(), reason="docker-compose is not available")
def test_vhdl_top_case_with_dockerized_pyslang() -> None:
    result = analyze(_case_files("vhdl_top_case"), sv_backend="docker")

    nodes = result.graph.nodes
    assert "vhdltop2" in nodes
    assert "svbridge2" in nodes
    assert "vhdlleaf2" in nodes
    assert "svleaf2" in nodes

    assert "svbridge2" in nodes["vhdltop2"].children
    assert "vhdlleaf2" in nodes["vhdltop2"].children
    assert "vhdlleaf2" in nodes["svbridge2"].children
    assert "svleaf2" in nodes["svbridge2"].children
    assert "svleaf2" in nodes["vhdlleaf2"].children

    assert "vhdltop2" in result.graph.roots
    assert len(result.undefined_references) == 0
    _assert_file_links_present(result)


def test_duplicate_names_raise_error_case_insensitive_and_global() -> None:
    with pytest.raises(DuplicateDefinitionError):
        analyze(_case_files("duplicate_case"), sv_backend="venv")


def test_duplicate_modules_raise_error_case_insensitive() -> None:
    with pytest.raises(DuplicateDefinitionError):
        analyze(_case_files("duplicate_module_case"), sv_backend="venv")


def test_top_filters_unreachable_duplicates() -> None:
    case_files = _case_files("top_filter_case")

    with pytest.raises(DuplicateDefinitionError):
        analyze(case_files, sv_backend="venv")

    result = analyze(case_files, sv_backend="venv", top="MainTop")

    assert "maintop" in result.graph.nodes
    assert "usedleaf" in result.graph.nodes
    assert "ghost" not in result.graph.nodes
    assert result.graph.roots == ["maintop"]


def test_top_reachable_duplicates_still_raise_error() -> None:
    with pytest.raises(DuplicateDefinitionError):
        analyze(
            _case_files("top_reachable_duplicate_case"),
            sv_backend="venv",
            top="TopDup",
        )


def test_top_uses_submodule_when_unrelated_duplicates_exist() -> None:
    case_files = _case_files("sv_top_unused_duplicate_module_case")

    with pytest.raises(DuplicateDefinitionError):
        analyze(case_files, sv_backend="venv")

    result = analyze(case_files, sv_backend="venv", top="MainTop2")
    assert "maintop2" in result.graph.nodes
    assert "goodleaf2" in result.graph.nodes
    assert "sparedup2" not in result.graph.nodes
