from __future__ import annotations


def normalize_name(name: str, *, strip_vhdl_library: bool = False) -> str:
    cleaned = name.strip()
    if strip_vhdl_library and "." in cleaned:
        # NOTE: We intentionally strip VHDL library prefixes (`work.foo` -> `foo`).
        # Revisit this behavior here if you want library-qualified names later.
        cleaned = cleaned.split(".")[-1]
    return cleaned.lower()
