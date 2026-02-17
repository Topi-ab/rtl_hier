# rtl_hier

Python library to analyze SystemVerilog and VHDL files, extract definitions and instantiations, and build a bidirectional hierarchy graph.

- SystemVerilog backend: `pyslang` in local `venv` or Docker.
- VHDL backend: `pyGHDL` in Docker.
- VHDL mapping mode: VHDL-2019 view-aware mapping is applied for VHDL->VHDL edges only.

## Quick setup

```bash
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
3 passed
```

## Plot generation

Generate hierarchy plots from the included test cases:

```bash
.venv/bin/python scripts/run_plot_test.py --case all --sv-backend venv
```

Generated images:
- `plots/sv_top_case.png`
- `plots/vhdl_top_case.png`

Use Dockerized `pyslang` instead:

```bash
.venv/bin/python scripts/run_plot_test.py --case all --sv-backend docker
```

## API

```python
from rtl_hier import analyze
result = analyze(["a.sv", "b.vhdl"], sv_backend="venv")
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
- Undefined instantiations are allowed and returned in `undefined_references`.
