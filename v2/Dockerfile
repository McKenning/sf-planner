FROM python:3.12-slim
# OS security fixes even when the base image lags (wiki 238; image_patch rebuilds without cache)
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt
COPY app/ /app/app/
COPY core/ /app/core/
COPY static/ /app/static/
COPY templates/ /app/templates/
COPY migrations/ /app/migrations/
COPY tools/ /app/tools/
# run as a fixed unprivileged user; the host's data volume must be writable by this uid/gid
RUN groupadd --system --gid 10001 sfp && useradd --system --uid 10001 --gid sfp --no-create-home sfp \
    && mkdir -p /app/data && chown sfp:sfp /app/data
USER 10001:10001
# build identity: scripts/calver.sh computes APP_VERSION where the image is built; APP_REF is the full commit.
# Without them (a plain `docker build`) the version is "dev". Declared last so a new version reuses the cached layers.
ARG APP_VERSION=dev
ARG APP_REF=
LABEL org.opencontainers.image.version=$APP_VERSION \
      org.opencontainers.image.revision=$APP_REF
ENV APP_VERSION=$APP_VERSION \
    APP_REF=$APP_REF
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
