FROM syna-exo-recon:mathes
RUN apt-get update && apt-get install -y --no-install-recommends python3.11-venv xvfb libvulkan1 libxkbcommon-x11-0 libxcb-cursor0 && rm -rf /var/lib/apt/lists/*
RUN /usr/bin/python3.11 -m venv /opt/aha-env
ENV PATH="/opt/aha-env/bin:${PATH}" NVIDIA_DRIVER_CAPABILITIES=compute,graphics,utility,display
COPY . /opt/aha
WORKDIR /opt/aha
RUN pip install --index-url https://pypi.org/simple -e '.[pipeline]' && pip check && aha3d --help
CMD ["aha3d","--help"]

# Keep AHA on 3.11. Reuse the CUDA 12.8 torch wheels from the image's 3.10 base.
COPY --from=pi3src /pi3 /opt/pi3x/pi3
COPY --from=pi3src /LICENSE /README.md /example_mm.py /pyproject.toml /opt/pi3x/
RUN /usr/local/bin/python -m venv --system-site-packages /opt/pi3x-env \
 && /opt/pi3x-env/bin/python -m pip install --no-deps plyfile==1.1.3 -e /opt/pi3x \
 && /opt/pi3x-env/bin/python -m pip check \
 && /opt/pi3x-env/bin/python -c 'from pi3.models.pi3x import Pi3X; import torch; print(torch.__version__)'
ENV PI3X_PYTHON=/opt/pi3x-env/bin/python PI3X_REPO=/opt/pi3x PI3X_CHECKPOINT=/models/pi3x/model.safetensors

# SAM3 image inference shares the CUDA stack but needs NumPy 1.x.
COPY --from=sam3src /sam3 /opt/sam3/sam3
COPY --from=sam3src /LICENSE /README.md /MANIFEST.in /pyproject.toml /opt/sam3/
RUN /usr/local/bin/python -m venv --system-site-packages /opt/sam3-env \
 && /opt/sam3-env/bin/python -m pip install --index-url https://pypi.org/simple \
    numpy==1.26.4 opencv-python-headless==4.11.0.86 timm==1.0.22 pycocotools==2.0.10 decord==0.6.0 -e /opt/sam3
RUN /opt/sam3-env/bin/python -m pip check \
 && /opt/sam3-env/bin/python -I -c 'from sam3.model.sam3_image_processor import Sam3Processor; from sam3.model_builder import build_sam3_image_model'
ENV SAM3_PYTHON=/opt/sam3-env/bin/python SAM3_CHECKPOINT=/models/sam3/sam3.pt
