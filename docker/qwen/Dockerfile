FROM syna-exo-recon:mathes
WORKDIR /opt/qwen
RUN --mount=type=cache,target=/root/.cache/pip python -m pip install --timeout 120 \
    diffusers==0.36.0 transformers==4.57.3 accelerate==1.12.0 \
    huggingface-hub==0.36.0 tokenizers==0.22.1 && python -m pip check
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HOME=/tmp/hf HOME=/tmp
CMD ["python","/opt/qwen/server.py"]
