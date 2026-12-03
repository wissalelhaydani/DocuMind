FROM python:3.12-slim AS dependencies
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH" PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_DEFAULT_TIMEOUT=90 PIP_RETRIES=6
COPY requirements.txt requirements-ml.txt /tmp/
COPY docker/wheelhouse /tmp/wheels
RUN --mount=type=cache,target=/root/.cache/pip \
    if [ -f /tmp/wheels/torch-2.8.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl ] && [ "$(uname -m)" = x86_64 ]; then \
        echo 'cb9a8ba8137ab24e36bf1742cb79a1294bd374db570f09fc15a5e1318160db4e  /tmp/wheels/torch-2.8.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl' | sha256sum -c - && \
        (pip install --no-index --find-links=/tmp/wheels /tmp/wheels/torch-2.8.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl -r /tmp/requirements-ml.txt || \
         pip install --find-links=/tmp/wheels /tmp/wheels/torch-2.8.0+cpu-cp312-cp312-manylinux_2_28_x86_64.whl -r /tmp/requirements-ml.txt); \
    else \
        pip install --index-url https://download.pytorch.org/whl/cpu torch==2.8.0 && \
        pip install --find-links=/tmp/wheels -r /tmp/requirements-ml.txt; \
    fi

FROM python:3.12-slim
ARG APP_VERSION=0.1.0
ARG APP_BUILD=local
ARG APP_COMMIT=
LABEL org.opencontainers.image.title="DocuMind AI" org.opencontainers.image.version="$APP_VERSION" org.opencontainers.image.revision="$APP_COMMIT" io.documind.application="true"
ENV PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DATA_DIR=/var/lib/documind HF_HOME=/var/lib/documind/model-cache APP_VERSION=$APP_VERSION APP_BUILD=$APP_BUILD APP_COMMIT=$APP_COMMIT APP_REQUEST_LOGS=1
RUN groupadd -g 10001 documind && useradd -u 10001 -g documind -M documind && mkdir -p /var/lib/documind && chown documind:documind /var/lib/documind
WORKDIR /opt/documind
COPY --from=dependencies /opt/venv /opt/venv
COPY app ./app
COPY wsgi.py .
USER documind
EXPOSE 5000
HEALTHCHECK --interval=20s --timeout=5s --start-period=20s CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/ready', timeout=4).close()"]
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "1", "--threads", "4", "--timeout", "180", "--error-logfile", "-", "wsgi:app"]
