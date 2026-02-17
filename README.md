# rtl_hier

Python library to analyze SystemVerilog and VHDL files, extract definitions and instantiations, and build a bidirectional hierarchy graph.

- SystemVerilog backend: `pyslang` in local `venv` or Docker.
- VHDL backend: `pyGHDL` in Docker.
- VHDL interface views: supported in package definitions and entity port interfaces.

## Installation

Prerequisites:
- Python `3.12+`
- Docker
- Docker Compose (`docker compose` or `docker-compose`)

Install directly from GitHub:

```bash
pip install "rtl-hier @ git+https://github.com/Topi-ab/rtl_hier.git"
```

With optional plotting and test extras:

```bash
pip install "rtl-hier[viz,test] @ git+https://github.com/Topi-ab/rtl_hier.git"
```

Recommended for full project workflow (tests, scripts, plot runner, docker compose files):

```bash
git clone https://github.com/Topi-ab/rtl_hier.git
cd rtl_hier
./scripts/setup_venv.sh
./scripts/build_docker_images.sh
```

## Smoke test (pytest)

Run the full smoke tests:

```bash
.venv/bin/pytest -q
```

Expected result:

```text
7 passed
```

## Plot generation

Generate hierarchy plots from the included test cases:

```bash
.venv/bin/python scripts/run_plot_test.py --case all --sv-backend venv
```

### Example output

`sv_top_case`:

<img src="plots/sv_top_case.png" alt="sv_top_case hierarchy" width="520" />

`vhdl_top_case`:

<img src="plots/vhdl_top_case.png" alt="vhdl_top_case hierarchy" width="520" />

Use Dockerized `pyslang` instead:

```bash
.venv/bin/python scripts/run_plot_test.py --case all --sv-backend docker
```

## API

```python
from rtl_hier import analyze
result = analyze(["a.sv", "b.vhdl"], sv_backend="venv")
# Optional: pick a specific top (case-insensitive)
result_from_top = analyze(["a.sv", "b.vhdl"], sv_backend="venv", top="TopName")
```

`result` is a `types.SimpleNamespace` containing:

- `definitions_by_file`
- `views_by_file`
- `instantiations_by_file`
- `graph`
- `duplicates`
- `undefined_references`
- `metadata`

Notes:
- Duplicate module/entity names are checked globally (case-insensitive) across SV and VHDL and raise `DuplicateDefinitionError`.
- If `top` is provided, duplicate errors are raised only for duplicates in the reachable hierarchy from that top.
- Undefined instantiations are allowed and returned in `undefined_references`.

## License

`rtl_hier` is licensed under `GPL-3.0-or-later`. See `LICENSE`.
