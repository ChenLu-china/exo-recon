FROM python:3.10-slim-bookworm
ARG DEBIAN_MIRROR=https://deb.debian.org
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_DISABLE_PIP_VERSION_CHECK=1
RUN sed -i "s|http://deb.debian.org|$DEBIAN_MIRROR|g" /etc/apt/sources.list.d/debian.sources \
 && apt-get update && apt-get install -y --no-install-recommends git ca-certificates libgl1 libegl1 libglib2.0-0 libgomp1 libxi6 libxrender1 libxfixes3 libxkbcommon0 libsm6 libxxf86vm1 libxinerama1 libxcursor1 libxrandr2 libdbus-1-3 xz-utils \
 && rm -rf /var/lib/apt/lists/*
RUN --mount=type=cache,target=/root/.cache/pip python -m pip install --timeout 150 torch==2.8.0 torchvision==0.23.0
ADD mathes.tar.gz /opt/mathes/
ADD utils3d.tar.gz /opt/utils3d/
WORKDIR /opt/mathes
RUN --mount=type=cache,target=/root/.cache/pip python -m pip install -e . /opt/utils3d psutil tqdm opencv-python-headless einops huggingface-hub safetensors matplotlib trimesh hydra-core iopath && python -m pip check
RUN --mount=type=bind,source=blender.tar.xz,target=/tmp/blender.tar.xz mkdir /opt/blender && tar xJf /tmp/blender.tar.xz --strip-components=1 -C /opt/blender && /opt/blender/blender --version
ENV PATH="/opt/blender:${PATH}"
CMD ["mathes","doctor","--json"]
