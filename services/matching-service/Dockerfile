FROM python:3.12-slim AS deps
ARG NEURAL=true
COPY requirements*.txt /tmp/
ENV PYTHONPATH=/install/lib/python3.12/site-packages
RUN pip install --prefix=/install --no-cache-dir -r /tmp/requirements.txt && if [ "$NEURAL" = true ]; then pip install --prefix=/install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 && pip install --prefix=/install --no-cache-dir transformers==4.51.3 sentence-transformers==4.1.0 huggingface-hub==0.30.2 tokenizers==0.21.1 safetensors==0.5.3; fi
FROM python:3.12-slim
COPY --from=deps /install /usr/local
WORKDIR /app
COPY *.py ./
ENV HF_HOME=/models
CMD ["uvicorn","app:app","--host","0.0.0.0","--port","8000"]
