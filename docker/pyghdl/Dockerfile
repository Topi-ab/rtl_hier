FROM ghdl/ghdl:6.0.0-dev-gcc-ubuntu-24.04

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1
ENV VENV_PATH=/opt/pyghdl-venv
ENV PATH="/opt/pyghdl-venv/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 python3-pip python3-venv git \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv "${VENV_PATH}" \
    && "${VENV_PATH}/bin/python" -m pip install --no-cache-dir --upgrade pip \
    && "${VENV_PATH}/bin/python" -m pip install --no-cache-dir "git+https://github.com/ghdl/ghdl.git@bababe6b1"

WORKDIR /workspace

CMD ["python3", "/workspace/rtl_hier/container_scripts/pyghdl_runner.py"]
