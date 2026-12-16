FROM pgvector/pgvector:pg17

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PGDATA=/var/lib/rag_postgres \
    PATH="/opt/venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip python3-venv git libgl1 libglib2.0-0 libgomp1 curl gosu espeak-ng \
    && rm -rf /var/lib/apt/lists/*

RUN python3 -m venv /opt/venv \
    && pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY . /app

RUN mkdir -p /root/.cache/clip /app/services/yolo_world/weights/clip /var/lib/rag_postgres /var/run/postgresql \
    && ln -sf /app/weights/clip/ViT-B-32.pt /root/.cache/clip/ViT-B-32.pt \
    && ln -sf /app/weights/clip/ViT-B-32.pt /app/services/yolo_world/weights/clip/ViT-B-32.pt \
    && sed -i 's/\r$//' /app/entrypoint.sh \
    && chmod +x /app/entrypoint.sh \
    && chown -R postgres:postgres /var/lib/rag_postgres /var/run/postgresql

ENTRYPOINT ["/app/entrypoint.sh"]
