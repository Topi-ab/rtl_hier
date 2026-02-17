FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1

RUN python3 -m pip install --no-cache-dir --upgrade pip \
    && python3 -m pip install --no-cache-dir pyslang

WORKDIR /workspace

CMD ["python3", "/workspace/rtl_hier/container_scripts/pyslang_runner.py"]
