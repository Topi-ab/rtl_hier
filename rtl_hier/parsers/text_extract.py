from __future__ import annotations

import re

from rtl_hier.normalize import normalize_name


_SV_KEYWORDS = {
    "always",
    "always_comb",
    "always_ff",
    "always_latch",
    "assign",
    "begin",
    "case",
    "class",
    "cover",
    "else",
    "end",
    "endcase",
    "endclass",
    "endfunction",
    "endgenerate",
    "endinterface",
    "endmodule",
    "endpackage",
    "endprimitive",
    "endprogram",
    "endtask",
    "for",
    "force",
    "foreach",
    "function",
    "generate",
    "if",
    "initial",
    "interface",
    "module",
    "package",
    "primitive",
    "program",
    "release",
    "repeat",
    "task",
    "while",
}

_VHDL_NON_COMPONENT_LABELS = {
    "block",
    "entity",
    "for",
    "if",
    "loop",
    "package",
    "process",
    "when",
}

_SV_MODULE_RE = re.compile(
    r"\bmodule\s+([A-Za-z_]\w*)\b(?P<body>.*?)(?:\bendmodule\b)",
    re.IGNORECASE | re.DOTALL,
)

_SV_INSTANCE_RE = re.compile(
    r"(?:^|[;\n])\s*([A-Za-z_]\w*)\s*(?:#\s*\([^;]*?\)\s*)?([A-Za-z_]\w*)\s*\(",
    re.MULTILINE | re.DOTALL,
)

_VHDL_ENTITY_RE = re.compile(r"\bentity\s+([A-Za-z_]\w*)\s+is\b", re.IGNORECASE)

_VHDL_VIEW_DECL_RE = re.compile(
    r"\bview\s+([A-Za-z_]\w*)\s+of\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?)\s+is\b",
    re.IGNORECASE,
)

_VHDL_ARCHITECTURE_RE = re.compile(
    r"\barchitecture\s+([A-Za-z_]\w*)\s+of\s+([A-Za-z_]\w*)\s+is\b(.*?)"
    r"\bend\b(?:\s+architecture)?(?:\s+[A-Za-z_]\w*)?\s*;",
    re.IGNORECASE | re.DOTALL,
)

_VHDL_DIRECT_INST_RE = re.compile(
    r"\b[A-Za-z_]\w*\s*:\s*entity\s+([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)?)"
    r"(?:\s*\([^)]*\))?(?:\s+view\s+([A-Za-z_]\w*))?\b",
    re.IGNORECASE,
)

_VHDL_COMPONENT_INST_RE = re.compile(
    r"\b[A-Za-z_]\w*\s*:\s*(?:component\s+)?([A-Za-z_]\w*)"
    r"(?:\s+view\s+([A-Za-z_]\w*))?\b",
    re.IGNORECASE,
)


def strip_sv_comments(text: str) -> str:
    text = re.sub(r"//.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return text


def strip_vhdl_comments(text: str) -> str:
    return re.sub(r"--.*?$", "", text, flags=re.MULTILINE)


def extract_sv_records(file_path: str, text: str) -> tuple[list[dict], list[dict]]:
    cleaned = strip_sv_comments(text)
    definitions: list[dict] = []
    instantiations: list[dict] = []

    for module_match in _SV_MODULE_RE.finditer(cleaned):
        module_name = module_match.group(1)
        module_norm = normalize_name(module_name)
        module_body = module_match.group("body")

        definitions.append(
            {
                "name": module_name,
                "normalized_name": module_norm,
                "kind": "sv_module",
                "language": "sv",
                "file": file_path,
            }
        )

        for instance_match in _SV_INSTANCE_RE.finditer(module_body):
            child_name = instance_match.group(1)
            if child_name.lower() in _SV_KEYWORDS:
                continue
            instantiations.append(
                {
                    "parent_name": module_name,
                    "parent_normalized_name": module_norm,
                    "target_name": child_name,
                    "target_normalized_name": normalize_name(child_name),
                    "kind": "sv_instantiation",
                    "language": "sv",
                    "file": file_path,
                }
            )

    return definitions, instantiations


def extract_vhdl_records(file_path: str, text: str) -> tuple[list[dict], list[dict], list[dict]]:
    cleaned = strip_vhdl_comments(text)
    definitions: list[dict] = []
    instantiations: list[dict] = []
    views: list[dict] = []

    for entity_match in _VHDL_ENTITY_RE.finditer(cleaned):
        entity_name = entity_match.group(1)
        definitions.append(
            {
                "name": entity_name,
                "normalized_name": normalize_name(entity_name, strip_vhdl_library=True),
                "kind": "vhdl_entity",
                "language": "vhdl",
                "file": file_path,
            }
        )

    for view_match in _VHDL_VIEW_DECL_RE.finditer(cleaned):
        view_name = view_match.group(1)
        target_name = view_match.group(2)
        views.append(
            {
                "name": view_name,
                "normalized_name": normalize_name(view_name, strip_vhdl_library=True),
                "target_name": target_name,
                "target_normalized_name": normalize_name(
                    target_name,
                    strip_vhdl_library=True,
                ),
                "language": "vhdl",
                "file": file_path,
            }
        )

    for architecture_match in _VHDL_ARCHITECTURE_RE.finditer(cleaned):
        parent_entity_name = architecture_match.group(2)
        parent_norm = normalize_name(parent_entity_name, strip_vhdl_library=True)
        architecture_body = architecture_match.group(3)

        begin_match = re.search(r"\bbegin\b", architecture_body, flags=re.IGNORECASE)
        if not begin_match:
            continue
        executable_region = architecture_body[begin_match.end() :]

        direct_spans: list[tuple[int, int]] = []
        for direct_match in _VHDL_DIRECT_INST_RE.finditer(executable_region):
            target_name = direct_match.group(1)
            view_name = direct_match.group(2)
            direct_spans.append(direct_match.span())
            instantiations.append(
                {
                    "parent_name": parent_entity_name,
                    "parent_normalized_name": parent_norm,
                    "target_name": target_name,
                    "target_normalized_name": normalize_name(
                        target_name,
                        strip_vhdl_library=True,
                    ),
                    "view_name": view_name,
                    "view_normalized_name": (
                        normalize_name(view_name, strip_vhdl_library=True)
                        if view_name
                        else None
                    ),
                    "kind": "vhdl_direct_entity_instantiation",
                    "language": "vhdl",
                    "file": file_path,
                }
            )

        for component_match in _VHDL_COMPONENT_INST_RE.finditer(executable_region):
            span = component_match.span()
            if any(not (span[1] <= s[0] or span[0] >= s[1]) for s in direct_spans):
                continue

            target_name = component_match.group(1)
            view_name = component_match.group(2)
            if target_name.lower() in _VHDL_NON_COMPONENT_LABELS:
                continue
            instantiations.append(
                {
                    "parent_name": parent_entity_name,
                    "parent_normalized_name": parent_norm,
                    "target_name": target_name,
                    "target_normalized_name": normalize_name(
                        target_name,
                        strip_vhdl_library=True,
                    ),
                    "view_name": view_name,
                    "view_normalized_name": (
                        normalize_name(view_name, strip_vhdl_library=True)
                        if view_name
                        else None
                    ),
                    "kind": "vhdl_component_instantiation",
                    "language": "vhdl",
                    "file": file_path,
                }
            )

    return definitions, instantiations, views
