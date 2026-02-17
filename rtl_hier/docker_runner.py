from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any


def _compose_binary() -> list[str]:
    if shutil.which("docker-compose"):
        return ["docker-compose"]
    if shutil.which("docker"):
        return ["docker", "compose"]
    raise RuntimeError("Neither docker-compose nor docker compose is available.")


def compose_file_path() -> Path:
    return Path(__file__).resolve().parent.parent / "docker" / "compose.yaml"


def run_compose_json(service: str, payload: dict[str, Any]) -> dict[str, Any]:
    command = _compose_binary() + [
        "-f",
        str(compose_file_path()),
        "run",
        "--rm",
        "-T",
        service,
    ]

    proc = subprocess.run(
        command,
        input=json.dumps(payload),
        text=True,
        capture_output=True,
        check=False,
    )

    if proc.returncode != 0:
        stderr = proc.stderr.strip()
        stdout = proc.stdout.strip()
        diagnostic = stderr if stderr else stdout
        raise RuntimeError(
            f"docker-compose service '{service}' failed with code {proc.returncode}: {diagnostic}"
        )

    output = proc.stdout.strip()
    if not output:
        raise RuntimeError(f"docker-compose service '{service}' returned empty stdout")

    json_start = output.find("{")
    if json_start == -1:
        raise RuntimeError(
            f"docker-compose service '{service}' did not output JSON. Raw output: {output}"
        )

    try:
        return json.loads(output[json_start:])
    except json.JSONDecodeError as exc:
        raise RuntimeError(
            f"Failed to parse JSON from docker-compose service '{service}': {exc}; raw: {output}"
        ) from exc
