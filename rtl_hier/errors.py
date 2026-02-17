from __future__ import annotations

from typing import Any


class DuplicateDefinitionError(ValueError):
    def __init__(self, duplicates: dict[str, list[dict[str, Any]]]) -> None:
        self.duplicates = duplicates
        details: list[str] = []
        for normalized_name, definitions in sorted(duplicates.items()):
            locations = ", ".join(sorted(d["file"] for d in definitions))
            details.append(f"{normalized_name}: {locations}")
        message = "Duplicate module/entity names were found (case-insensitive): "
        message += "; ".join(details)
        super().__init__(message)
