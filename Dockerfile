###########
# BUILDER #
###########

FROM ghcr.io/astral-sh/uv:python3.14-alpine AS builder

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy

# Install system dependencies
RUN apk add --no-cache g++ binutils proj-dev geos
RUN apk --no-cache add gdal~3.13.3-r6 gdal-dev~3.13.3-r6 --repository=http://dl-cdn.alpinelinux.org/alpine/edge/community

# Install project dependencies
WORKDIR /app
COPY uv.lock pyproject.toml /app/
RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-install-project --no-dev

# Install our app
COPY src/ /app/
RUN --mount=type=cache,target=/root/.cache/uv \
  uv sync --frozen --no-dev

#########
# FINAL #
#########

FROM alpine:latest

ENV PATH="/app/.venv/bin:$PATH"
ENV PYTHONPATH="/app/.venv/lib/python3.14/site-packages/"

# Create the necessary directories
WORKDIR /app/
RUN mkdir /app/writable /app/staticfiles

# Install dependencies
RUN apk --no-cache add binutils proj geos
RUN apk --no-cache add python3~3.14 --repository=http://dl-cdn.alpinelinux.org/alpine/edge/main
RUN apk --no-cache add gdal~3.13.3-r6 --repository=http://dl-cdn.alpinelinux.org/alpine/edge/community

# Make libraries findable for GeoDjango
RUN ln -s $(ls -1 /usr/lib/libgeos.so.* | head -1) /usr/lib/libgeos.so \
    && ln -s $(ls -1 /usr/lib/libgeos_c.so.* | head -1) /usr/lib/libgeos_c.so \
    && ln -s $(ls -1 /usr/lib/libgdal.so.* | head -1) /usr/lib/libgdal.so \
    && ln -s $(ls -1 /usr/lib/libproj.so.* | head -1) /usr/lib/libproj.so

# Prepare 'entrypoint.sh'
COPY ./entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create the 'app' user
RUN addgroup app && adduser -S -G app app && chown -R app:app /app

# Copy the compiled Python packages from 'builder'
COPY --from=builder /app /app
RUN ln -sf /usr/bin/python .venv/bin/python


# RUN IT!
USER app
ENTRYPOINT ["/entrypoint.sh"]
