FROM docker.io/library/python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 MPLBACKEND=Agg MPLCONFIGDIR=/tmp/matplotlib
COPY academic.lock /opt/academic.lock
RUN python -m pip install --only-binary=:all: --no-cache-dir -r /opt/academic.lock && python -m pip check
USER 65534:65534
