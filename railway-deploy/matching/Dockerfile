FROM python:3.12-slim AS deps
ARG NEURAL=true
COPY requirements*.txt /tmp/
ENV PYTHONPATH=/install/lib/python3.12/site-packages
RUN pip install --prefix=/install --no-cache-dir -r /tmp/requirements.txt && if [ "$NEURAL" = true ]; then pip install --prefix=/install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 && pip install --prefix=/install --no-cache-dir transformers==4.51.3 sentence-transformers==4.1.0 huggingface-hub==0.30.2 tokenizers==0.21.1 safetensors==0.5.3; fi
FROM python:3.12-slim
ARG NEURAL=true
COPY --from=deps /install /usr/local
WORKDIR /app
COPY *.py ./
ENV HF_HOME=/models OMP_NUM_THREADS=2 MKL_NUM_THREADS=2 TOKENIZERS_PARALLELISM=false MALLOC_ARENA_MAX=2
# Pre-fetch pinned original models to support trial isolation at runtime.
RUN if [ "$NEURAL" = true ]; then ENCODER_MODE=neural python -c "from engine import models; models()"; fi
CMD ["python","start.py"]
