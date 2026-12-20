FROM python:3.12-slim AS deps
COPY requirements.txt /tmp/
RUN pip install --prefix=/install --no-cache-dir -r /tmp/requirements.txt
FROM python:3.12-slim
COPY --from=deps /install /usr/local
COPY worker.py /app/worker.py
WORKDIR /app
CMD ["python","-u","worker.py"]
