FROM python:3.10-slim-bookworm
RUN sed -i 's|http://deb.debian.org|https://deb.debian.org|g' /etc/apt/sources.list.d/debian.sources \
 && apt-get -o Acquire::Retries=4 update && apt-get -o Acquire::Retries=4 install -y --no-install-recommends \
    ca-certificates git curl build-essential libosmesa6-dev xvfb xauth libx11-6 libxi6 libxrender1 libxrandr2 libxfixes3 libxkbcommon0 libsm6 libglu1-mesa \
    libxxf86vm1 libxcb1 libxcb-xinerama0 libfontconfig1 libxshmfence1 libwayland-client0 libwayland-cursor0 libwayland-egl1 libpulse0 libsndfile1 libglib2.0-0 libgl1 libgomp1 \
 && rm -rf /var/lib/apt/lists/*
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
