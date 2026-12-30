FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /workspace/backend

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app

# 2 worker khớp đúng 2 vCore và an toàn cho 2 GB RAM trên VPS VN3
# --proxy-headers giúp Uvicorn nhận đúng IP/giao thức (http/https) từ Nginx
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2", "--proxy-headers"]
