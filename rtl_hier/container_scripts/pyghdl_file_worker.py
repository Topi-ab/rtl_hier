from __future__ import annotations

import json
import sys
from pathlib import Path

from pyGHDL.dom.NonStandard import Document  # type: ignore
from pyGHDL.libghdl import (  # type: ignore
    analyze_init_status,
    errorout_memory,
    finalize as libghdl_finalize,
    initialize as libghdl_initialize,
    name_table,
    set_option as libghdl_set_option,
)
from pyGHDL.libghdl.flags import Flag_Gather_Comments  # type: ignore
from pyGHDL.libghdl.utils import chain_iter  # type: ignore
from pyGHDL.libghdl.vhdl import nodes  # type: ignore
from pyGHDL.libghdl.vhdl.parse import Flag_Parse_Parenthesis  # type: ignore
from pyVHDLModel import VHDLVersion  # type: ignore

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rtl_hier.normalize import normalize_name


def _name_from_identifier(identifier: int) -> str | None:
    if not identifier:
        return None
    name = name_table.Get_Name_Ptr(identifier)
    if not name:
        return None
    return str(name)


def _name_from_node_identifier(node: int) -> str | None:
    if not node or node == nodes.Null_Iir:
        return None
    return _name_from_identifier(nodes.Get_Identifier(node))


def _init_libghdl_std19() -> None:
    libghdl_finalize()
    libghdl_initialize()
    errorout_memory.Install_Handler()
    libghdl_set_option("--std=19")
    Flag_Gather_Comments.value = True
    Flag_Parse_Parenthesis.value = True
    status = analyze_init_status()
    if status != 0:
        raise RuntimeError(f"libghdl initialization failed with status {status}")


def _target_name_from_instantiated_unit(instantiated_unit: int) -> tuple[str | None, str]:
    if not instantiated_unit or instantiated_unit == nodes.Null_Iir:
        return None, "vhdl_component_instantiation"

    kind = nodes.Iir_Kind(nodes.Get_Kind(instantiated_unit))
    if kind == nodes.Iir_Kind.Entity_Aspect_Entity:
        entity_name_node = nodes.Get_Entity_Name(instantiated_unit)
        target_name = _name_from_node_identifier(entity_name_node)
        return target_name, "vhdl_direct_entity_instantiation"

    target_name = _name_from_node_identifier(instantiated_unit)
    if target_name:
        return target_name, "vhdl_component_instantiation"

    named_entity = nodes.Get_Named_Entity(instantiated_unit)
    target_name = _name_from_node_identifier(named_entity)
    return target_name, "vhdl_component_instantiation"


def _extract_records(file_path: str, source_path: Path) -> dict[str, list[dict]]:
    _init_libghdl_std19()
    document = Document(
        source_path,
        vhdlVersion=VHDLVersion.VHDL2019,
        dontTranslate=True,
    )
    ghdl_file = document._Document__ghdlFile

    definitions: list[dict] = []
    instantiations: list[dict] = []
    views: list[dict] = []

    for design_unit in chain_iter(nodes.Get_First_Design_Unit(ghdl_file)):
        library_unit = nodes.Get_Library_Unit(design_unit)
        if not library_unit or library_unit == nodes.Null_Iir:
            continue

        unit_kind = nodes.Iir_Kind(nodes.Get_Kind(library_unit))
        if unit_kind == nodes.Iir_Kind.Entity_Declaration:
            entity_name = _name_from_node_identifier(library_unit)
            if entity_name:
                definitions.append(
                    {
                        "name": entity_name,
                        "normalized_name": normalize_name(
                            entity_name,
                            strip_vhdl_library=True,
                        ),
                        "kind": "vhdl_entity",
                        "language": "vhdl",
                        "file": file_path,
                    }
                )
            continue

        if unit_kind != nodes.Iir_Kind.Architecture_Body:
            continue

        parent_entity_name_node = nodes.Get_Entity_Name(library_unit)
        parent_name = _name_from_node_identifier(parent_entity_name_node)
        if not parent_name:
            continue

        parent_norm = normalize_name(parent_name, strip_vhdl_library=True)

        for statement in chain_iter(nodes.Get_Concurrent_Statement_Chain(library_unit)):
            statement_kind = nodes.Iir_Kind(nodes.Get_Kind(statement))
            if statement_kind != nodes.Iir_Kind.Component_Instantiation_Statement:
                continue

            instantiated_unit = nodes.Get_Instantiated_Unit(statement)
            target_name, inst_kind = _target_name_from_instantiated_unit(instantiated_unit)
            if not target_name:
                continue

            instance_name = _name_from_identifier(nodes.Get_Label(statement))
            instantiations.append(
                {
                    "parent_name": parent_name,
                    "parent_normalized_name": parent_norm,
                    "target_name": target_name,
                    "target_normalized_name": normalize_name(
                        target_name,
                        strip_vhdl_library=True,
                    ),
                    "instance_name": instance_name,
                    "kind": inst_kind,
                    "language": "vhdl",
                    "file": file_path,
                }
            )

    return {
        "definitions": definitions,
        "instantiations": instantiations,
        "views": views,
    }


def main() -> int:
    if len(sys.argv) != 3:
        sys.stderr.write("usage: pyghdl_file_worker.py <source_path> <original_path>\n")
        return 2

    source_path = Path(sys.argv[1])
    original_path = sys.argv[2]

    try:
        result = _extract_records(original_path, source_path)
    except Exception as exc:
        sys.stdout.write(
            json.dumps(
                {
                    "error": f"{type(exc).__name__}: {exc}",
                }
            )
        )
        return 2

    sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
