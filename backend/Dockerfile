# 显式锁定 Python 3.12（避开宿主机 Python 3.14 生态缺包问题，且官方支持 amd64/arm64 双架构）
FROM python:3.12-slim

# 禁止生成 .pyc 缓存文件，并关闭输出缓冲让日志实时打印到 docker compose logs
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# 先单独拷贝依赖清单并安装：后续只改业务代码时可命中 Docker 缓存，实现秒级重建
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 再拷贝应用源码
COPY . .

# 必须监听 0.0.0.0（而非 127.0.0.1），否则容器外部（如 Nginx / tools）无法访问
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
