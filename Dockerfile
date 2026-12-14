FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Europe/Stockholm
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends tzdata ca-certificates && rm -rf /var/lib/apt/lists/* && mkdir -p /data && chown 10001:10001 /data
WORKDIR /app
COPY el.py app.html suppliers.json grid.py towns.json ./
USER 10001:10001
EXPOSE 8764
CMD ["python", "el.py"]
